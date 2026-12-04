"""EMD với n=2 theo Zhang và Wang, DOI: 10.1109/LCOMM.2006.060863."""

import numpy as np


# Gộp hai byte thành bảy chữ số cơ số 5 (5**7 >= 2**16).
# Header bốn byte lưu độ dài payload theo byte, như các phương pháp đối sánh.
EMD_POWERS = 5 ** np.arange(6, -1, -1, dtype=np.int32)
EMD_HEADER_BYTES = 4


def emd_pairs(img):
    height, width, _ = img.shape
    columns = width // 2
    # Ghép các điểm ảnh kề ngang theo từng kênh. Bỏ qua cột cuối nếu lẻ.
    return img[:, :2 * columns].reshape(height, columns, 2, 3).transpose(
        0, 1, 3, 2
    ).reshape(-1, 2)


def emd_capacity(img):
    height, width = img.shape[:2]
    groups = 3 * height * (width // 2)
    return max(0, 2 * (groups // len(EMD_POWERS)) - EMD_HEADER_BYTES)


def emd_digits(pairs):
    values = pairs.astype(np.int16, copy=False)
    return (values[:, 0] + 2 * values[:, 1]) % 5


def emd_embed(img, payload):
    if len(payload) > emd_capacity(img):
        return None
    frame = len(payload).to_bytes(EMD_HEADER_BYTES, "big") + payload
    if len(frame) % 2:
        frame += b"\0"
    words = np.frombuffer(frame, dtype=">u2").astype(np.int32)
    digits = ((words[:, None] // EMD_POWERS) % 5).ravel()
    pairs = emd_pairs(img).copy()
    if len(digits) > len(pairs):
        return None

    active = np.arange(len(digits))
    while active.size:
        delta = (digits[active] - emd_digits(pairs[active])) % 5
        changed = delta != 0
        active, delta = active[changed], delta[changed]
        increase = delta <= 2
        columns = np.where(increase, delta, 5 - delta) - 1
        stego = pairs[active, columns].astype(np.int16) + np.where(increase, 1, -1)
        blocked = (stego < 0) | (stego > 255)
        # Theo bài báo: đưa giá trị bão hòa vào trong khoảng rồi thử lại.
        pairs[active, columns] = np.where(blocked, np.where(increase, 254, 1), stego)
        active = active[blocked]

    height, width, _ = img.shape
    columns = width // 2
    out = img.copy()
    out[:, :2 * columns] = pairs.reshape(height, columns, 3, 2).transpose(
        0, 1, 3, 2
    ).reshape(height, 2 * columns, 3)
    return out


def emd_read(pairs, words):
    digits = emd_digits(pairs[:words * len(EMD_POWERS)])
    values = digits.reshape(-1, len(EMD_POWERS)) @ EMD_POWERS
    if np.any(values > 65535):
        return None
    return values.astype(">u2").tobytes()


def emd_extract(img):
    pairs = emd_pairs(img)
    header_words = EMD_HEADER_BYTES // 2
    if len(pairs) < header_words * len(EMD_POWERS):
        return None
    header = emd_read(pairs, header_words)
    if header is None:
        return None
    size = int.from_bytes(header, "big")
    if size > emd_capacity(img):
        return None
    frame = emd_read(pairs, (EMD_HEADER_BYTES + size + 1) // 2)
    if frame is None:
        return None
    return frame[EMD_HEADER_BYTES:EMD_HEADER_BYTES + size]
