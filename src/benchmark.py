"""Đối sánh LSB, PVD, DCT-QIM và EMD theo cấu hình trong notebook2.ipynb."""

import numpy as np
from scipy.fft import dctn, idctn

from emd import emd_capacity, emd_embed, emd_extract
from image_io import png_io
from lsb import embed as lsb_embed, extract as lsb_extract
from metrics import capacity_utilization, score
from sobel import plan


HEADER_BYTES = 4
QIM_STEP = 16


def frame_bits(payload):
    frame = len(payload).to_bytes(HEADER_BYTES, "big") + payload
    return np.unpackbits(np.frombuffer(frame, dtype=np.uint8))


def read_frame(bits):
    data = np.packbits(bits[:len(bits) // 8 * 8]).tobytes()
    if len(data) < HEADER_BYTES:
        return None
    size = int.from_bytes(data[:HEADER_BYTES], "big")
    if size <= len(data) - HEADER_BYTES:
        return data[HEADER_BYTES:HEADER_BYTES + size]
    return None


def pvd_plan(img):
    height, width, _ = img.shape
    pairs = img[:, :2 * (width // 2)].reshape(height, width // 2, 2, 3)
    pairs = pairs.transpose(0, 1, 3, 2).reshape(-1, 2).astype(np.int16)
    diff = pairs[:, 1] - pairs[:, 0]
    ranges = np.array([0, 8, 16, 32, 64, 128, 256], dtype=np.int16)
    group = np.searchsorted(ranges[1:], np.abs(diff), side="right")
    widths = np.array([3, 3, 4, 5, 6, 7], dtype=np.int16)[group]
    return pairs, diff, ranges[group], widths, np.cumsum(widths)


def pvd_embed(img, payload, layout):
    pairs, diff, lower, widths, ends = layout
    bits = frame_bits(payload)
    if not ends.size or len(bits) > ends[-1]:
        return None
    count = np.searchsorted(ends, len(bits)) + 1
    positions = np.arange(7, dtype=np.int16)
    widths = widths[:count, None]
    offsets = ends[:count, None] - widths
    chunks = np.pad(bits, (0, 6))[offsets + positions]
    shifts = np.maximum(widths - positions - 1, 0)
    values = np.sum((chunks << shifts) * (positions < widths), axis=1)
    magnitude = lower[:count] + values
    target = np.where(diff[:count] < 0, -magnitude, magnitude)
    first = (pairs[:count, 0] + pairs[:count, 1] - target) // 2
    first = np.clip(first, np.maximum(0, -target), np.minimum(255, 255 - target))

    updated = pairs.copy()
    updated[:count, 0], updated[:count, 1] = first, first + target
    height, width, _ = img.shape
    columns = width // 2
    out = img.copy()
    out[:, :2 * columns] = updated.reshape(height, columns, 3, 2).transpose(
        0, 1, 3, 2
    ).reshape(height, 2 * columns, 3)
    return out


def pvd_extract(img):
    _, diff, lower, widths, _ = pvd_plan(img)
    positions = np.arange(7, dtype=np.int16)
    widths = widths[:, None]
    values = (np.abs(diff) - lower)[:, None]
    shifts = np.maximum(widths - positions - 1, 0)
    bits = ((values >> shifts) & 1)[positions < widths]
    return read_frame(bits.astype(np.uint8))


def dct_blocks(img):
    rows, columns = img.shape[0] // 8, img.shape[1] // 8
    blocks = img[:8 * rows, :8 * columns].reshape(rows, 8, columns, 8, 3)
    return blocks.transpose(0, 2, 4, 1, 3).reshape(-1, 8, 8), rows, columns


def qim_embed(img, payload):
    blocks, rows, columns = dct_blocks(img)
    bits = frame_bits(payload)
    count = len(bits)
    if count > len(blocks):
        return None
    margin = (QIM_STEP + 3) // 4
    selected = np.clip(blocks[:count], margin, 255 - margin).astype(np.float32)
    coefficients = dctn(selected, axes=(-2, -1), norm="ortho")
    indices = 2 * np.rint((coefficients[:, 2, 3] / QIM_STEP - bits) / 2) + bits
    coefficients[:, 2, 3] = QIM_STEP * indices
    pixels = np.rint(idctn(coefficients, axes=(-2, -1), norm="ortho"))

    updated = blocks.copy()
    updated[:count] = np.clip(pixels, 0, 255).astype(np.uint8)
    out = img.copy()
    out[:8 * rows, :8 * columns] = updated.reshape(rows, columns, 3, 8, 8).transpose(
        0, 3, 1, 4, 2
    ).reshape(8 * rows, 8 * columns, 3)
    return out


def qim_extract(img):
    blocks, _, _ = dct_blocks(img)
    coefficients = dctn(blocks.astype(np.float32), axes=(-2, -1), norm="ortho")
    bits = np.rint(coefficients[:, 2, 3] / QIM_STEP).astype(np.int16) & 1
    return read_frame(bits.astype(np.uint8))


def sample_payload(payload, size):
    source = payload or b" "
    data = (source * ((size + len(source) - 1) // len(source)))[:size]
    # Đệm khoảng trắng nếu điểm cắt nằm giữa một ký tự UTF-8.
    return data.decode("utf-8", errors="ignore").encode("utf-8").ljust(size, b" ")


def compare(cover, payload, threshold, *, adaptive_plan=None, adaptive_metrics=None,
            selected_size=None):
    if adaptive_plan is None:
        adaptive_plan = plan(cover, "adaptive", threshold)
    height, width = cover.shape[:2]
    pixels = height * width
    pvd = pvd_plan(cover)
    pvd_bits = int(pvd[-1][-1]) if pvd[-1].size else 0
    qim_bits = 3 * (height // 8) * (width // 8)
    methods = (
        ("lsb", adaptive_plan["bytes"],
         lambda data: lsb_embed(cover, data.decode("utf-8"), "adaptive", threshold, adaptive_plan),
         lambda img: lsb_extract(img, "adaptive", threshold, raw=True)),
        ("dct-qim", max(0, qim_bits // 8 - HEADER_BYTES),
         lambda data: qim_embed(cover, data), qim_extract),
        ("pvd", max(0, pvd_bits // 8 - HEADER_BYTES),
         lambda data: pvd_embed(cover, data, pvd), pvd_extract),
        ("emd", emd_capacity(cover), lambda data: emd_embed(cover, data), emd_extract),
    )

    def measure_case(size, data, original=False):
        rows = []
        for method, capacity, write, read in methods:
            row = dict(method=method, capacity=capacity, max_bpp=8 * capacity / pixels)
            if size <= capacity:
                row.update(payload=size, bpp=8 * size / pixels,
                           utilization=capacity_utilization(size, capacity))
                if original and method == "lsb" and adaptive_metrics is not None:
                    row.update(psnr=adaptive_metrics["psnr"], ssim=adaptive_metrics["ssim"],
                               ber=adaptive_metrics["ber"])
                else:
                    stego = png_io(write(data))
                    values = score(cover, stego, data, read(stego))
                    row.update(psnr=float(values["PSNR"]) if np.isfinite(values["PSNR"]) else "∞",
                               ssim=float(values["SSIM"]), ber=float(values["BER"]))
            rows.append(row)
        return rows

    capacities = {capacity for _, capacity, _, _ in methods}
    max_capacity = max(capacities)
    original_size = len(payload)
    sizes = {size for size in (10, 100, 1_000, 10_000, 100_000) if size <= max_capacity}
    sizes.add(original_size)
    if selected_size is not None:
        sizes.add(selected_size)
    # Thử ngay tại sức chứa và vượt sức chứa đúng một byte của mỗi phương pháp.
    for capacity in capacities:
        if capacity:
            sizes.update((capacity, capacity + 1))

    cases = []
    for size in sorted(sizes):
        original = size == original_size
        data = None
        if size <= max_capacity:
            data = payload if original else sample_payload(payload, size)
        cases.append(dict(payload=size, methods=measure_case(size, data, original)))
    # Cùng thang PSNR cho mọi T trên một ảnh. Cận trên ứng với sai lệch một đơn vị ở một kênh.
    psnr_scale = float(10 * np.log10(255**2 * cover.size))
    return dict(threshold=threshold, original_payload=original_size, cases=cases,
                psnr_scale=psnr_scale)
