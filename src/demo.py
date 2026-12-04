import json
from pathlib import Path

from image_io import load_png, png_io, read_png, read_png_threshold
from lsb import embed, extract
from metrics import capacity_utilization, score
from sobel import DEFAULT_THRESHOLD, parse_threshold, plan


def paths(src, target):
    target = Path(target)
    if target.suffix.lower() == ".png":
        stego = target
        stego.parent.mkdir(parents=True, exist_ok=True)
    else:
        target.mkdir(parents=True, exist_ok=True)
        stego = target / f"{Path(src).stem}__sobel_t{DEFAULT_THRESHOLD}.png"
    cover = stego.with_name(f"{stego.stem}__cover.png")
    meta = stego.with_suffix(".json")
    return stego, cover, meta


def encode_file(src, text, target="./results/"):
    src = Path(src)
    if not src.is_file() or src.suffix.lower() != ".png":
        print("Ảnh đầu vào phải là tệp PNG tồn tại.")
        return 1

    cover = load_png(src, 768)
    p = plan(cover, "adaptive", DEFAULT_THRESHOLD)
    stego = embed(cover, text, "adaptive", DEFAULT_THRESHOLD, p)
    if stego is None:
        print(f"Văn bản vượt quá dung lượng tối đa {p['bytes']} byte.")
        return 1

    stego_path, cover_path, meta_path = paths(src, target)
    cover = png_io(cover, cover_path)
    stego = png_io(stego, stego_path)
    meta_path.write_text(
        json.dumps(
            {
                "cover": cover_path.name,
                "message": text,
                "method": "adaptive",
                "threshold": DEFAULT_THRESHOLD,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    decoded = extract(stego, "adaptive", DEFAULT_THRESHOLD)
    print(f"Ảnh đã mã hóa: {stego_path}")
    print(f"Văn bản kiểm tra: {decoded}")
    return 0


def decode_file(src):
    src = Path(src)
    if not src.is_file() or src.suffix.lower() != ".png":
        print("Ảnh cần giải mã phải là tệp PNG tồn tại.")
        return 1

    stego = read_png(src)
    meta_path = src.with_suffix(".json")
    method, t = "adaptive", parse_threshold(read_png_threshold(src)) or DEFAULT_THRESHOLD
    meta = None
    if meta_path.is_file():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        method = meta.get("method", method)
        t = float(meta.get("threshold", t))

    decoded = extract(stego, method, t, raw=True)
    if decoded is None:
        print("Ảnh không chứa dữ liệu hợp lệ của LSB Sobel adaptive.")
        return 1

    print("Kết quả giải mã:", decoded.decode("utf-8", errors="replace"))
    if meta is None:
        print("Cần tệp JSON đối chiếu và ảnh gốc để tính PSNR, SSIM, BER.")
        return 0

    cover_path = src.parent / meta["cover"]
    if not cover_path.is_file():
        print("Không tìm thấy ảnh cover để tính PSNR, SSIM, BER.")
        return 0

    cover = read_png(cover_path)
    expected = meta.get("message", "").encode("utf-8")
    values = score(cover, stego, expected, decoded)
    p = plan(cover, method, t)
    base = plan(cover, 1, 0)["bytes"]
    bpp = 8 * len(decoded) / (cover.shape[0] * cover.shape[1])
    print(f"PSNR: {values['PSNR']:.6f} dB")
    print(f"SSIM: {values['SSIM']:.6f}")
    print(f"BER: {values['BER']:.6f}")
    print(f"Payload: {len(decoded)} byte")
    print(f"Dung lượng tối đa: {p['bytes']} byte")
    print(f"Relative capacity: {p['bytes'] / base:.6f}")
    used = capacity_utilization(len(decoded), p["bytes"])
    print(f"Capacity utilization: {used:.6f}%")
    print(f"BPP: {bpp:.6f}")
    return 0
