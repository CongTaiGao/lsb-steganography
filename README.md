# Development of a Sobel Edge-Based LSB Steganography Model for RGB Color Images

---


**Thành viên thực hiện**:

- Cao Thông Thái (https://github.com/CongTaiGao)
- Nguyễn Bá Vượng 

**Giảng viên hướng dẫn**: TS. Bùi Quy Anh (Email: buiquyanh@tdtu.edu.vn)

---


### Cấu trúc thư mục:
```bash
Project/
│
├── data/        #Chứa các tập dữ liệu
│
├── docs/        #Chứa các tài liệu, log báo cáo dự án
│
├── src/         #Chứa mã nguồn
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
ipython

## Cài đặt

### Clone về máy

```bash
./> git clone https://github.com/CongTaiGao/lsb-steganography
```

### Cài đặt các thư viện cần thiết



```bash
./> pip install -r src/requirements.txt
```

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


