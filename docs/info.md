# Xây dựng mô hình giấu tin dựa theo kỹ thuật LSB và đặc trưng biên Sobel cho ảnh màu RGB


**Thành viên thực hiện**:

- Cao Thông Thái (https://github.com/CongTaiGao)
- Nguyễn Bá Vượng 

**Giảng viên hướng dẫn**: TS. Bùi Quy Anh (Email: buiquyanh@tdtu.edu.vn)


## Nội dung:

Nghiên cứu kỹ thuật giấu tin LSB trong ảnh và hạn chế của phương pháp truyền thống khi sử dụng cố định số bit nhúng trên toàn bộ ảnh. Đề tài xây dựng và thử nghiệm mô hình LSB thích nghi dựa trên toán tử Sobel, phân loại điểm ảnh thành vùng phẳng và vùng biên để điều chỉnh số bit nhúng, từ đó khảo sát sự cân bằng giữa dung lượng giấu tin và chất lượng ảnh sau nhúng.

## Phương pháp nghiên cứu:

Tìm hiểu cơ sở lý thuyết về giấu tin trong ảnh, kỹ thuật LSB và toán tử Sobel. Xây dựng các mô hình LSB truyền thống với mức nhúng cố định 1-bit, 2-bit và 4-bit trên ba kênh R, G, B làm cơ sở đối chứng.

Với mô hình LSB thích nghi, hai bit LSB của mỗi kênh màu được loại khỏi dữ liệu dùng để tính Sobel nhằm duy trì tính nhất quán của bản đồ phân loại giữa quá trình nhúng và trích xuất. Ảnh được chuyển sang grayscale, tính gradient Sobel và phân loại thành vùng phẳng hoặc vùng biên theo ngưỡng cố định. Vùng phẳng sử dụng 1 bit/kênh, vùng biên sử dụng 2 bit/kênh và cùng một bản đồ phân loại được áp dụng cho ba kênh R, G, B.

Văn bản được mã hóa UTF-8 và chuyển thành chuỗi bit. Một vùng cố định 32 bit ở đầu ảnh được sử dụng làm header lưu độ dài payload và được loại khỏi vùng nhúng dữ liệu. Payload được ưu tiên nhúng vào vùng biên theo thứ tự quét từ trái sang phải, trên xuống dưới; phần dữ liệu còn lại được tiếp tục nhúng vào vùng phẳng.

Thực nghiệm được thực hiện với nhiều mức payload trên các phương pháp LSB truyền thống và LSB thích nghi. Các phương pháp được so sánh tại cùng lượng dữ liệu nhúng bằng PSNR và SSIM; BER được sử dụng để kiểm tra tính toàn vẹn của dữ liệu sau khi trích xuất. Đồng thời, dung lượng cực đại được khảo sát để phân tích mối quan hệ giữa dung lượng giấu tin và chất lượng ảnh.

## Phạm vi nghiên cứu:
Tập trung vào ảnh màu RGB định dạng PNG và dữ liệu văn bản UTF-8. Mô hình thích nghi sử dụng Sobel với ngưỡng gradient cố định, 1 bit LSB cho vùng phẳng và 2 bit LSB cho vùng biên trên cả ba kênh màu. Đánh giá tập trung vào dung lượng giấu tin, chất lượng ảnh và tính toàn vẹn của dữ liệu sau khi trích xuất thông qua BER. Không khảo sát khả năng chống nén JPEG, thay đổi kích thước, nhiễu, steganalysis hoặc các cơ chế mã hóa bảo mật.