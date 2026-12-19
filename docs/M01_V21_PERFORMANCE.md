# M1 V2.1 · Hiệu năng và bộ nhớ

Đo trên Intel Core i3-10100F, 4 nhân và 8 luồng logic. RAM nhận diện 7,87 GiB, còn khoảng 0,89 GiB ở bước kiểm tra đầu. Ổ D còn khoảng 49,1 GB. Không dùng GPU. Dùng Python 3.11.18 trong môi trường agrileaf, một luồng OpenCV, đặt số luồng OpenBLAS và OpenMP bằng 1.

## So sánh có đối chứng

[Chương trình đo](../modules/m01_v21_performance.py) dùng cùng 12 mã hiệu chuẩn đầu theo thứ tự mã băm, lưu trong `machine.json`. Làm nóng mỗi tác vụ, đảo thứ tự tác vụ theo hạt giống 45621 và lặp ba lượt. Có 36 quan sát riêng mỗi tác vụ. Tính thuần dùng cùng ảnh đã nạp, đo có vào ra đọc lại RGB và mặt nạ rồi ghi báo cáo JSON trong thư mục tạm. Không tính mở trình thông dịch, tải cấu hình hay chạy nghiên cứu giả lập vào độ trễ API. Các chế độ thực hiện số phép đo khác nhau.

| Tác vụ | Trung vị ms | P95 ms | Khoảng tứ phân vị ms | Ảnh/giây | Đỉnh RSS MiB |
|---|---:|---:|---:|---:|---:|
| V1, gồm chuyển xám | 2,148 | 4,572 | 1,570 | 410,88 | 143,95 |
| V2, trích đặc trưng | 86,456 | 165,273 | 52,335 | 10,83 | 152,36 |
| V2, API đầy đủ | 89,065 | 134,617 | 11,672 | 10,68 | 152,28 |
| V2.1 nhanh | 6,418 | 11,863 | 2,439 | 140,91 | 148,67 |
| V2.1 thích ứng | 19,366 | 53,455 | 16,436 | 38,61 | 149,69 |
| V2.1 nghiên cứu | 76,219 | 96,239 | 13,161 | 13,16 | 152,67 |
| Nhanh kèm vào ra | 10,595 | 23,452 | 5,451 | 80,71 | 149,16 |
| Thích ứng kèm vào ra | 22,566 | 31,013 | 4,373 | 42,20 | 149,71 |
| Nghiên cứu kèm vào ra | 77,324 | 183,281 | 24,043 | 10,79 | 152,83 |

Ba mục tiêu trung vị tính thuần 10 / 40 / 80 ms đều đạt trong lượt đo này. Mức 10 ms không đạt khi nhanh kèm đọc và ghi. So với API V2 trong cùng lượt, trung vị thích ứng giảm 78,26%, nhanh khoảng 4,60 lần. So với trích đặc trưng V2, mức giảm là 77,60%. Mốc lịch sử 3,825 và 95,490 ms lấy từ 12 ảnh × 5 lượt với cách tổng hợp trước đó, không dùng trực tiếp để tính hệ số tăng tốc.

RSS là bộ nhớ thường trú của tiến trình, lấy mẫu mỗi 50 ms, cùng tiến trình có giữ ảnh dùng chung. Không trừ hai đỉnh làm chi phí cấp phát. Các đợt cấp phát ngắn có thể lọt giữa hai lần lấy mẫu. Thông lượng bằng số ảnh chia tổng thời gian, không phải nghịch đảo trung vị. Dao động hệ thống khiến thông lượng có vào ra đôi lúc cao hơn tính thuần. Không suy ra thao tác ghi giúp xử lý nhanh hơn.

## Chi phí theo nhóm

Từ `profiling_results.csv`, thời gian trung vị tính bằng ms mỗi ảnh.

| Nhóm | Phép đo và thời gian |
|---|---|
| Đầu vào và chuyển đổi | Đọc cặp 1,938 · chuyển xám 0,713 · HSV 0,085 · Lab 0,319 |
| Đạo hàm | Sai phân 0,385 · Sobel một hướng 0,031 · Laplacian 0,055 |
| Thống kê | Biểu đồ 0,132 · Haar 0,487 · dải cosin 0,443 · lượng tin cục bộ 1,534 |
| Cửa sổ | Trung vị OpenCV 0,024 · cả trung vị và MAD NumPy toàn khung 29,263 · Gaussian 0,092 |
| Phân vùng | Hỗ trợ mặt nạ 0,078 · trường sáng 0,456 · xu thế vùng 1,722 · sáu bản đồ 14,258 |
| Đầu ra | JSON 0,701 · ghi một hàng CSV riêng 0,291 |

Hai tác vụ trung vị khác khối lượng công việc nên không lấy tỷ số của chúng làm tăng tốc. Từ hồ sơ V2, phép tạo bản đồ 32 × 32 và chuyển đổi màu là các bước tốn thời gian. V2.1 tái sử dụng ảnh xám, biểu đồ, Sobel, Laplacian và hỗ trợ mặt nạ trong một ảnh. Dải cosin chỉ tính các hàng cần thiết. Trích cửa sổ MAD tại cực trị. Bỏ chuyển HSV và Lab khi không cần. Phần nghiên cứu giữ các phép đối chứng và bản đồ. Cường độ chuẩn hóa của V1 cùng đạo hàm đối chứng dùng số thực 64 bit. Các trường sáng và nhân dải dùng 32 bit. Kiểm thử so sánh bộ lọc, cơ sở cosin và sai số biên.

## Toàn bộ 2.152 ảnh

Thích ứng hai luồng xử lý 2.152 ảnh trong 46,254 giây, 46,53 ảnh/giây, đỉnh 180,88 MiB. Trung vị theo tác vụ khi có cạnh tranh tài nguyên là 32,892 ms, P95 là 68,337 ms. Tổng thời gian đọc cộng theo hai luồng 10,643 giây có giao nhau. Ghi báo cáo và hai bảng chính khoảng 1,434 giây. Thời gian lô kết thúc sau ghi bảng chính, chưa bao gồm xuất ví dụ nghiên cứu và kiểm tra lại.

Đo bổ sung cùng 12 ảnh gồm vào ra cho trung vị 54,59 ảnh/giây với một luồng và 32,02 với hai luồng. Lượt chạy chính dùng hai luồng để giới hạn RAM. **Khuyến nghị khởi đầu với một luồng** trên máy này khi xử lý tương tác. Thử lại thông lượng ở quy mô vận hành trước khi tăng số luồng. Không dùng nhiều tiến trình.

Thu đặc trưng 3.312 biến thể mới mất 82,04 giây ở hiệu chuẩn và 89,12 giây ở tập giữ riêng. Tái tạo hai phần V2 mất 51,69 và 75,09 giây. Các số liệu này chưa tính lượt phân tích vùng bổ sung, khớp ngưỡng hoặc lập bảng đánh giá. Đỉnh cao nhất ghi nhận trong các lượt thu là 189,88 MiB. Chương trình xác minh mất 137,04 giây.
