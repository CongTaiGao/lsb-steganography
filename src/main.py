import argparse

from demo import decode_file, encode_file


def parser():
    p = argparse.ArgumentParser(description="Demo giấu tin LSB Sobel adaptive")
    cmd = p.add_subparsers(dest="command", required=True)

    enc = cmd.add_parser("encode", help="Nhúng văn bản vào ảnh PNG")
    enc.add_argument("image", help="Đường dẫn ảnh PNG")
    enc.add_argument("text", nargs="?", help="Văn bản cần nhúng")
    enc.add_argument("output", nargs="?", default="./results/", help="Tệp hoặc thư mục kết quả")

    dec = cmd.add_parser("decode", help="Giải mã văn bản từ ảnh PNG")
    dec.add_argument("image", help="Đường dẫn ảnh PNG đã mã hóa")
    return p


def main():
    args = parser().parse_args()
    if args.command == "encode":
        text = args.text if args.text is not None else input("Nhập văn bản cần encode: ")
        return encode_file(args.image, text, args.output)
    return decode_file(args.image)


if __name__ == "__main__":
    raise SystemExit(main())
