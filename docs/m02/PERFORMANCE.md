# Hiệu năng thực đo

Máy Windows có khoảng 7,87 GiB RAM khả dụng cho hệ điều hành theo tổng bộ nhớ vật lý nhận diện. Môi trường agrileaf, Python 3.11.18, OpenCV 5.1.0, NumPy 2.4.6. Lượt chính dùng hai luồng xử lý ảnh, một luồng nội bộ OpenCV, giới hạn luồng OpenBLAS và OpenMP ở 1. Dữ liệu là 2.152 ảnh 256×256, không dùng GPU.

| Thời gian (ms/ảnh) | Trung vị | Phân vị 95 |
|---|---:|---:|
| Đọc ảnh | 5,88 | 57,40 |
| Sàng lọc M1 | 54,88 | 189,92 |
| Lá và độ tin cậy | 48,33 | 173,63 |
| Gamma, kiểm tra thêm và ROI | 2,42 | 605,62 |
| Ứng viên, thống kê và chồng lớp | 20,64 | 79,59 |
| Tính toán API | 155,14 | 893,59 |
| Ghi bảy tệp | 61,32 | 293,30 |
| Đọc, tính và ghi | 257,60 | 1.071,16 |

Tổng 481,462 giây, 4,47 ảnh/giây kể cả đối chiếu V1 và tổng hợp. Đỉnh bộ nhớ thường trú của tiến trình trên Windows 113,96 MiB. Phân vị tổng lấy từ từng dòng, không cộng các phân vị thành phần. Thời gian theo ảnh có chờ tài nguyên, không gồm đọc đối chứng và lập bảng. Nhiều ảnh không cần kiểm tra nghiên cứu, làm chênh lệch giữa trung vị và đuôi phân bố lớn. Máy còn có tác vụ khác. Không dùng lượt này để kết luận tăng tốc so với V1.

Bảng tra Gamma được tạo một lần, mỗi ảnh chỉ cần hai biểu đồ để sàng lọc mười mức. Lưu tệp theo ảnh, không giữ toàn bộ RGB và biến thể trong RAM. Phân cụm và cắt đồ thị chỉ chạy trong nghiên cứu. Đối chứng bảng tra V1 lưu tại `outputs/research/m02/v1/lut_benchmark.csv`, 64 ảnh, 9 lượt. Gamma tính trực tiếp 1.625,64 µs, tạo bảng 24,49 µs, áp dụng OpenCV 44,77 µs, đo chung 76,27 µs. Âm bản đo chung chỉ đạt hệ số 0,92 so với trừ trực tiếp. Đây là phép đo cũ được bảo toàn.
