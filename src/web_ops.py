"""Các thao tác cho giao diện web, dùng chung thuật toán với CLI."""
import base64
import json
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image

from image_io import load_png, read_png, png_io
from lsb import embed, extract
from metrics import capacity_utilization, score
from sobel import plan


def png_bytes(img):
    buf = BytesIO()
    Image.fromarray(img).save(buf, format="PNG")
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


def measure(img, decoded, cover=None, expected=None):
    p = plan(img, "adaptive", 64.0)
    base = plan(img, 1, 0)["bytes"]
    result = dict(payload=len(decoded), capacity=p["bytes"],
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


def encode(cover, text):
    p = plan(cover, "adaptive", 64.0)
    if len(text.encode("utf-8")) > p["bytes"]:
        return None, f"Thông điệp vượt dung lượng của ảnh ({p['bytes']:,} byte)."
    stego = png_io(embed(cover, text, "adaptive", 64.0, p))
    decoded = extract(stego, "adaptive", 64.0, raw=True)
    img_data, cover_data = png_bytes(stego), png_bytes(cover)
    meta = dict(cover="stego__cover.png", message=text, method="adaptive", threshold=64.0)
    bundle = BytesIO()
    with ZipFile(bundle, "w", ZIP_DEFLATED) as z:
        z.writestr("stego.png", img_data)
        z.writestr("stego__cover.png", cover_data)
        z.writestr("stego.json", json.dumps(meta, ensure_ascii=False, indent=2))
    return dict(message=decoded.decode("utf-8", errors="replace"),
                metrics=measure(stego, decoded, cover, text.encode("utf-8")),
                image="data:image/png;base64," + b64(img_data),
                cover="data:image/png;base64," + b64(cover_data),
                downloads=dict(image=b64(img_data), bundle=b64(bundle.getvalue())),
                width=stego.shape[1], height=stego.shape[0]), None


def decode(img, cover=None, expected=None):
    if cover is not None and cover.shape != img.shape:
        return None, "Ảnh đối chiếu cần cùng kích thước với ảnh đã giấu tin."
    data = extract(img, "adaptive", 64.0, raw=True)
    if data is None:
        return None, "Không tìm thấy payload hợp lệ với cấu hình Sobel LSB của demo."
    return dict(message=data.decode("utf-8", errors="replace"),
                metrics=measure(img, data, cover, expected),
                image="data:image/png;base64," + b64(png_bytes(img)),
                width=img.shape[1], height=img.shape[0]), None
