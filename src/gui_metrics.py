import numpy as np
import streamlit as st

from metrics import score, capacity_utilization
from sobel import plan


def show_metrics(img, decoded, cover=None, expected=None):
    p = plan(img, "adaptive", 64.0)
    base = plan(img, 1, 0)["bytes"]
    used = capacity_utilization(len(decoded), p["bytes"])
    vals = {"Payload (byte)": len(decoded), "Capacity (byte)": p["bytes"],
            "Relative capacity": p["bytes"] / base if base else 0,
            "Tỷ lệ sử dụng dung lượng (%)": used,
            "BPP": 8 * len(decoded) / (img.shape[0] * img.shape[1])}
    if cover is not None:
        if cover.shape != img.shape or min(img.shape[:2]) < 7:
            st.warning("Cover phải cùng kích thước ảnh stego, mỗi chiều ít nhất 7 pixel.")
        else:
            result = score(cover, img, expected or b"", decoded)
            vals.update({"PSNR (dB)": result["PSNR"], "SSIM": result["SSIM"]})
    if expected is not None:
        a = np.unpackbits(np.frombuffer(expected, dtype=np.uint8))
        b = np.unpackbits(np.frombuffer(decoded, dtype=np.uint8))
        n = min(len(a), len(b))
        vals["BER"] = (np.count_nonzero(a[:n] != b[:n]) + abs(len(a)-len(b))) / max(len(a), len(b), 1)
    cols = st.columns(3)
    for i, (label, value) in enumerate(vals.items()):
        cols[i % 3].metric(label, f"{value:.6f}" if isinstance(value, (float, np.floating)) else f"{value:,}")
    st.markdown(f"**Tỷ lệ sử dụng dung lượng: {used:.6f}%**")
    st.caption(f"Đã dùng {len(decoded):,} / {p['bytes']:,} byte")
    st.progress(min(1.0, max(0.0, used / 100)))
    if 0 < used < 1:
        st.caption("Lượng tin chiếm dưới 1% dung lượng nên phần tô màu trên thanh rất nhỏ.")
