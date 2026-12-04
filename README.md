# Development of a Sobel Edge-Based LSB Steganography Model for RGB Color Images


**Thành viên thực hiện**:

- Cao Thông Thái ([CongTaiGao](https://github.com/CongTaiGao))
- Nguyễn Bá Vượng ([sinap-vug](https://github.com/sinap-vug))

**Giảng viên hướng dẫn**: TS. Bùi Quy Anh (Email: buiquyanh@tdtu.edu.vn)

---


### Cấu trúc thư mục:
```bash
Project/
│
├── data/                   #Chứa các tập dữ liệu
│
├── docs/                   #Chứa các tài liệu, log báo cáo dự án
│
├── notebooks/              #Chứa notebook
│
├── src/                    #Chứa mã nguồn python
│   ├── app.py              #App chạy demo GUI flask
│   ├── benchmark.py
│   ├── demo.py             
│   ├── emd.py
│   ├── image_io.py
│   ├── lsb.py
│   ├── main.py
│   ├── metrics.py
│   ├── README.md
│   ├── sobel.py
│   ├── static/             #Chứa mã nguồn trang tĩnh demo css/js
│   │   ├── app.css
│   │   ├── app.js
│   │   └── fonts/
│   │       ├── LICENSE.txt
│   │       └── UbuntuSans.ttf
│   ├── templates/         #Chứa template hiển thị trang demo GUI
│   │   └── index.html
│   └── web_ops.py
│
└── README.md   
```

---

## Dữ liệu
DISI, University of Trento - RAISE - Raw Images Dataset

Nguồn: https://loki.disi.unitn.it/RAISE/download.html

## Môi trường 

- Python 3.12
- Hệ điều hành: Ubuntu 24.04 LTS

## Yêu cầu

- Tệp tin input: .png
- Thư viện numpy,
pandas,
Pillow,
scipy,
scikit-image,
matplotlib,
ipython,
flask

## Cài đặt

### Clone về máy

```bash
git clone https://github.com/CongTaiGao/lsb-steganography
cd lsb-steganography
```

Các lệnh bên dưới được chạy từ thư mục gốc `lsb-steganography`.

### Tạo và kích hoạt môi trường ảo `.env`

Tạo môi trường ảo trước khi cài đặt các thư viện cần thiết.

**Linux / Ubuntu (zsh):**

```bash
python3 -m venv .env
source .env/bin/activate
```

**Windows (PowerShell):**

```powershell
py -m venv .env
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.env\Scripts\Activate.ps1
```

### Cài đặt các thư viện cần thiết

Sau khi kích hoạt môi trường ảo, cài thư viện từ tệp `requirements.txt` ở thư mục gốc:

```bash
python -m pip install -r requirements.txt
```

### Chạy giao diện web

Giữ môi trường ảo `.env` đang được kích hoạt và chạy:

```bash
python src/app.py
```

Mở **http://127.0.0.1:5000** trong trình duyệt để sử dụng giao diện giấu tin và giải mã. Nhấn `Ctrl+C` trong terminal để dừng ứng dụng.

## Demo giao diện

### Các chức năng của giao diện

- **Giấu tin:** Chọn ảnh PNG, nhập thông điệp và chọn ngưỡng Sobel tự động hoặc thủ công để nhúng thông điệp vào ảnh.
- **Giải mã:** Trích xuất thông điệp từ ảnh đã giấu tin; có thể cung cấp dữ liệu gốc để đối chiếu kết quả.
- **So sánh:** So sánh phương pháp LSB Sobel với DCT-QIM, PVD và EMD trên cùng ảnh.

![Giao diện chọn ảnh và nhập thông điệp](docs/images/giao-dien-giau-tin.png)

Sau khi giấu tin, giao diện hiển thị ảnh đầu vào, ảnh kết quả, thông điệp đọc lại và các chỉ số đánh giá như PSNR, SSIM và BER. Có thể tải ảnh PNG hoặc bộ đối chiếu ZIP để lưu và kiểm tra kết quả.

![Kết quả giấu tin và các chỉ số đánh giá](docs/images/ket-qua-giau-tin.png)


## Giao diện CLI

### Chạy chương trình
- Nhúng dữ liệu vào hình ảnh

```bash
# Đối với linux
./> python3 src/main.py encode <path hình ảnh> <Nội dung muốn nhúng> <path lưu hình ảnh nhúng>

# Đối với Windows

./> py src/main.py encode <path hình ảnh> <Nội dung muốn nhúng> <path lưu hình ảnh nhúng>
```
- Giải mã
```bash
# Đối với linux
./> python3 src/main.py decode <path hình ảnh bị nhúng>

# Đối với Windows

./> py src/main.py decode <path hình ảnh bị nhúng> 
```

- Ví dụ đoạn chạy thử

```bash
./> py src/main.py encode data/r1c1fef8ft.png "Hello World" ./results

<<< Ảnh đã mã hóa: results\r1c1fef8ft__sobel_t64.png
Văn bản kiểm tra: Hello World

./> py src/main.py decode results\r1c1fef8ft__sobel_t64.png

<<< Kết quả giải mã: 
Hello World
PSNR: 87.247705 dB
SSIM: 0.999999
BER: 0.000000
Payload: 11 byte
Dung lượng tối đa: 182825 byte
Relative capacity: 1.244757
Capacity utilization
```

## Tài nguyên

- [Hướng dẫn sử dụng](src/README.md)

- [Báo cáo dự án](docs/report.pdf)

- [Thông tin đề tài](docs/info.md)

- [Tài liệu tham khảo](docs/references.md)

--- 

*Cập nhật: 5/12/2026*


