import json
from io import BytesIO
from zipfile import ZipFile

import streamlit as st
from PIL import Image

from image_io import load_png, read_png, png_io
from lsb import embed, extract
from sobel import plan
from gui_metrics import show_metrics


def png_bytes(img):
    buf = BytesIO()
    Image.fromarray(img).save(buf, format="PNG")
    return buf.getvalue()


def encode_tab():
    src = st.file_uploader("Chọn hoặc kéo thả ảnh PNG", type=["png"], key="cover")
    text = st.text_area("Nội dung cần giấu")
    if st.button("Giấu tin", type="primary"):
        st.session_state.pop("encoded", None)
        if src is None or not text:
            st.warning("Hãy chọn ảnh và nhập nội dung.")
        else:
            cover = load_png(src, 768)
            if min(cover.shape[:2]) < 7:
                st.warning("Ảnh cần có chiều rộng và chiều cao ít nhất 7 pixel.")
                return
            p = plan(cover, "adaptive", 64.0)
            stego = embed(cover, text, "adaptive", 64.0, p)
            if stego is None:
                st.warning(f"Văn bản vượt dung lượng {p['bytes']:,} byte.")
            else:
                stego = png_io(stego)
                st.session_state.encoded = (cover, stego, text)
    if "encoded" not in st.session_state:
        return
    cover, stego, text = st.session_state.encoded
    st.caption("Kết quả của lần giấu tin gần nhất")
    a, b = st.columns(2)
    a.image(cover, caption="Cover sau tiền xử lý")
    b.image(stego, caption="Ảnh đã giấu tin")
    decoded = extract(stego, "adaptive", 64.0, raw=True)
    st.write("Thông điệp trước khi nhúng:", text)
    st.write("Thông điệp trích xuất:", decoded.decode("utf-8", errors="replace"))
    show_metrics(stego, decoded, cover, text.encode("utf-8"))
    data = png_bytes(stego)
    meta = json.dumps(dict(cover="stego__cover.png", message=text,
                           method="adaptive", threshold=64.0), ensure_ascii=False)
    bundle = BytesIO()
    with ZipFile(bundle, "w") as z:
        z.writestr("stego.png", data)
        z.writestr("stego__cover.png", png_bytes(cover))
        z.writestr("stego.json", meta)
    st.download_button("Tải ảnh đã giấu tin", data, "stego.png", "image/png")
    st.download_button("Tải bộ đánh giá (PNG, cover, JSON)", bundle.getvalue(),
                       "demo.zip", "application/zip")
    st.caption("JSON chứa thông điệp gốc để đối chiếu BER.")


def decode_tab():
    src = st.file_uploader("Chọn hoặc kéo thả ảnh đã giấu tin", type=["png"], key="stego")
    with st.expander("Dữ liệu đối chiếu để tính PSNR, SSIM và BER"):
        ref = st.file_uploader("Cover PNG sau tiền xử lý", type=["png"], key="ref")
        meta = st.file_uploader("Metadata JSON từ CLI hoặc bộ đánh giá", type=["json"])
        has_text = st.checkbox("Nhập thông điệp gốc để đối chiếu BER")
        expected = st.text_area("Thông điệp gốc", disabled=not has_text)
    if not st.button("Giải mã", type="primary"):
        return
    if src is None:
        st.warning("Hãy chọn ảnh đã giấu tin.")
        return
    info = json.load(meta) if meta else {}
    method, t = info.get("method", "adaptive"), float(info.get("threshold", 64))
    if method != "adaptive" or t != 64:
        st.error("Demo sử dụng LSB Sobel adaptive với T = 64, tương tự CLI mặc định.")
        return
    img = read_png(src)
    if img.size < 32:
        st.error("Ảnh quá nhỏ để chứa header.")
        return
    decoded = extract(img, method, t, raw=True)
    if decoded is None:
        st.error("Không trích xuất được dữ liệu hợp lệ với cấu hình hiện tại.")
        return
    st.image(img, caption="Ảnh đầu vào")
    st.write("Kết quả giải mã:")
    st.code(decoded.decode("utf-8", errors="replace"), language=None)
    st.caption("Header chỉ lưu độ dài; trích xuất được dữ liệu không xác thực nguồn gốc thông điệp.")
    cover = read_png(ref) if ref else None
    message = expected if has_text else info.get("message")
    show_metrics(img, decoded, cover, message.encode("utf-8") if isinstance(message, str) else None)


st.set_page_config(page_title="Sobel LSB Stego", layout="wide")
dark = st.toggle("Nền tối", key="dark_mode")
if dark:
    st.markdown("""
    <style>
    .stApp, [data-testid="stAppViewContainer"],
    [data-testid="stHeader"] {background-color: #0e1117; color: #f1f5f9;}
    [data-testid="stAppViewContainer"] {
        --text-color: #f1f5f9;
        --background-color: #0e1117;
        --secondary-background-color: #1e293b;
    }
    .stApp label, .stApp p, .stApp h1, .stApp h2, .stApp h3,
    .stApp [data-testid="stMetricValue"], .stApp [data-testid="stCaptionContainer"],
    .stApp [role="tab"], .stApp summary {color: #f1f5f9;}
    .stApp textarea, .stApp input,
    .stApp [data-testid="stFileUploaderDropzone"],
    .stApp [data-testid="stCode"], .stApp pre {
        background-color: #1e293b; color: #f1f5f9;
    }
    .stApp button[kind="secondary"], .stApp button[kind="secondaryFormSubmit"] {
        background-color: #1e293b; color: #f1f5f9; border-color: #64748b;
    }
    .stApp button[kind="primary"] {background-color: #2563eb; color: white;}
    </style>
    """, unsafe_allow_html=True)
st.title("Sobel LSB Stego")
a, b = st.tabs(["Giấu tin", "Giải mã"])
for tab, render in [(a, encode_tab), (b, decode_tab)]:
    with tab:
        try:
            render()
        except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
            st.error(f"Không xử lý được dữ liệu đầu vào: {exc}")
