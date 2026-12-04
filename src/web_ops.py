"""Các thao tác cho giao diện web, dùng chung thuật toán với CLI."""
import base64
import json
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image
from PIL.PngImagePlugin import PngInfo

from benchmark import compare
from image_io import SOBEL_THRESHOLD_KEY, load_png, read_png, png_io
from lsb import embed, extract
from metrics import capacity_utilization, image_psnr, score
from sobel import AUTO_THRESHOLDS, DEFAULT_THRESHOLD, gradient, plan


def png_bytes(img, threshold=None):
    buf = BytesIO()
    metadata = PngInfo()
    if threshold is not None:
        metadata.add_text(SOBEL_THRESHOLD_KEY, str(threshold))
    Image.fromarray(img).save(buf, format="PNG", pnginfo=metadata)
    return buf.getvalue()


def b64(data):
    return base64.b64encode(data).decode("ascii")


def read_upload(file, resize=False):
    if file is None or not file.filename:
        return None, "Hãy chọn một ảnh PNG."
    with Image.open(file.stream) as img:
        if img.format != "PNG":
            return None, "Tệp được chọn phải là ảnh PNG."
        w, h = img.size
        limit = 30_000_000 if resize else 4_000_000
        if w * h > limit:
            return None, "Ảnh vượt giới hạn kích thước của demo (30 MP đầu vào, 4 MP khi giải mã)."
        if min(w, h) < 7:
            return None, "Ảnh cần có mỗi chiều ít nhất 7 pixel."
    file.stream.seek(0)
    img = load_png(file.stream, 768) if resize else read_png(file.stream)
    if min(img.shape[:2]) < 7:
        return None, "Ảnh quá hẹp sau khi thu nhỏ; hãy chọn ảnh khác."
    return img, None


def measure(img, decoded, cover=None, expected=None, *, threshold=DEFAULT_THRESHOLD):
    p = plan(img, "adaptive", threshold)
    base = plan(img, 1, 0)["bytes"]
    result = dict(threshold=threshold, payload=len(decoded), capacity=p["bytes"],
                  relative_capacity=p["bytes"] / base,
                  utilization=capacity_utilization(len(decoded), p["bytes"]),
                  bpp=8 * len(decoded) / (img.shape[0] * img.shape[1]))
    if cover is not None:
        values = score(cover, img, expected or b"", decoded)
        result.update(psnr=float(values["PSNR"]) if np.isfinite(values["PSNR"]) else "∞",
                      ssim=float(values["SSIM"]))
        if expected is not None:
            result["ber"] = float(values["BER"])
    elif expected is not None:
        before = np.unpackbits(np.frombuffer(expected, dtype=np.uint8))
        after = np.unpackbits(np.frombuffer(decoded, dtype=np.uint8))
        n = min(len(before), len(after))
        errors = np.count_nonzero(before[:n] != after[:n]) + abs(len(before) - len(after))
        result["ber"] = float(errors / max(len(before), len(after), 1))
    return result


def choose_threshold(cover, text, size):
    grad = gradient(cover)
    best_rank, best = None, None
    capacity = 0
    for threshold in AUTO_THRESHOLDS:
        layout = plan(cover, "adaptive", threshold, grad=grad)
        capacity = max(capacity, layout["bytes"])
        if size > layout["bytes"]:
            continue
        stego = embed(cover, text, "adaptive", threshold, layout)
        rank = (image_psnr(cover, stego), -abs(threshold - DEFAULT_THRESHOLD))
        if best_rank is None or rank > best_rank:
            best_rank, best = rank, (threshold, layout, stego)
    return best, capacity


def encode(cover, text, threshold=DEFAULT_THRESHOLD):
    payload = text.encode("utf-8")
    auto = threshold is None
    if auto:
        selected, capacity = choose_threshold(cover, text, len(payload))
        if selected is None:
            return None, f"Thông điệp vượt dung lượng tối đa trong các ngưỡng đã thử ({capacity:,} byte)."
        threshold, p, stego = selected
    else:
        p = plan(cover, "adaptive", threshold)
        stego = embed(cover, text, "adaptive", threshold, p)
        if stego is None:
            return None, f"Thông điệp vượt dung lượng của ảnh ({p['bytes']:,} byte)."

    stego = png_io(stego)
    decoded = extract(stego, "adaptive", threshold, raw=True)
    metrics = measure(stego, decoded, cover, payload, threshold=threshold)
    metrics["threshold_mode"] = "auto" if auto else "manual"
    img_data, cover_data = png_bytes(stego, threshold), png_bytes(cover)
    meta = dict(cover="stego__cover.png", message=text, method="adaptive", threshold=threshold)
    bundle = BytesIO()
    with ZipFile(bundle, "w", ZIP_DEFLATED) as z:
        z.writestr("stego.png", img_data)
        z.writestr("stego__cover.png", cover_data)
        z.writestr("stego.json", json.dumps(meta, ensure_ascii=False, indent=2))
    return dict(message=decoded.decode("utf-8", errors="replace"),
                metrics=metrics, comparison=compare(cover, payload, threshold,
                                                    adaptive_plan=p, adaptive_metrics=metrics),
                image="data:image/png;base64," + b64(img_data),
                cover="data:image/png;base64," + b64(cover_data),
                downloads=dict(image=b64(img_data), bundle=b64(bundle.getvalue())),
                width=stego.shape[1], height=stego.shape[0]), None


def decode(img, cover=None, expected=None, *, threshold=DEFAULT_THRESHOLD):
    if cover is not None and cover.shape != img.shape:
        return None, "Ảnh đối chiếu cần cùng kích thước với ảnh đã giấu tin."
    data = extract(img, "adaptive", threshold, raw=True)
    if data is None:
        return None, f"Không trích xuất được dữ liệu với ngưỡng T = {threshold}."
    return dict(message=data.decode("utf-8", errors="replace"),
                metrics=measure(img, data, cover, expected, threshold=threshold),
                image="data:image/png;base64," + b64(png_bytes(img)),
                width=img.shape[1], height=img.shape[0]), None
