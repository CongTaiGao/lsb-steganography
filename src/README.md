# Sobel LSB Stego

## Giao diện web

Chạy từ thư mục gốc của dự án:

```bash
python -m pip install -r requirements.txt
python src/app.py
```

Mở **http://127.0.0.1:5000**. Trên Windows có thể thay `python` bằng `py`.

- **Giấu tin:** chọn hoặc kéo thả PNG, nhập thông điệp rồi nhấn Giấu tin. Xem ảnh trước/sau, thông điệp trích xuất kiểm tra và chỉ số. Tải stego PNG hoặc ZIP gồm stego, cover sau tiền xử lý và JSON đối chiếu.
- **Giải mã:** tải stego PNG để trích xuất thông điệp và xem dung lượng, tỷ lệ sử dụng, relative capacity, BPP. Phần đối chiếu tùy chọn nhận cover PNG và JSON/thông điệp gốc để tính thêm PSNR, SSIM, BER. Không suy đoán các chỉ số thiếu dữ liệu tham chiếu.
- Chọn nền sáng/tối ở góc trên. Lựa chọn giao diện được lưu trong trình duyệt.

Ảnh nhúng được xử lý giống CLI: chuyển RGB, giữ tỷ lệ, cạnh dài tối đa 768 px. Ảnh giải mã giữ nguyên kích thước và pixel. Thuật toán dùng lại `lsb.py`, `sobel.py`, `image_io.py`, `metrics.py`, với adaptive và ngưỡng 64.

ZIP có cấu trúc tương thích CLI. JSON chứa thông điệp gốc phục vụ đối chiếu BER. Giấu tin không phải mã hóa: định dạng hiện tại chỉ có header độ dài, không xác thực thông điệp hay chứng minh ảnh có tin giấu.

Ứng dụng chạy cục bộ; ảnh và thông điệp được xử lý trong bộ nhớ, không lưu tệp tải lên. Giới hạn tổng yêu cầu 40 MB, ảnh trước tiền xử lý tối đa 30 triệu pixel, ảnh giải mã/đối chiếu tối đa 4 triệu pixel.

## Các tệp giao diện

- `app.py`: trang web và API Flask.
- `web_ops.py`: đọc ảnh, gọi thuật toán, tổng hợp chỉ số, tạo bộ tải về.
- `templates/index.html`: bố cục giao diện.
- `static/app.css`: giao diện sáng/tối và bố cục trên điện thoại.
- `static/app.js`: kéo thả, xem trước, gọi API và tải kết quả.

Bản Streamlit trước đó vẫn có thể chạy bằng `streamlit run src/gui.py`.

## CLI

```bash
python src/main.py encode image.png "Xin chào" ./results/
python src/main.py decode ./results/image__sobel_t64.png
```
