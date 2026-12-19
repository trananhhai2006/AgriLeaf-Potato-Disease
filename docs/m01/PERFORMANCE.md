# Chi phí chạy M1

## Đo trước và sau hợp nhất, ngày 19/12/2026

Chạy `python -m experiments.m01.benchmark` trên máy i3-10100F. Mỗi phiên bản dùng một tiến trình riêng, một luồng OpenCV, cùng 12 ảnh, mặt nạ, cấu hình và thứ tự xáo trộn với hạt giống 231. Làm nóng mỗi chế độ rồi lặp 4 lần, 48 phép đo mỗi chế độ. Mã trước hợp nhất được giải nén từ tag vào thư mục tạm. Tất cả 36 cặp báo cáo khớp sau khi loại thời gian. Kết quả ở `outputs/m01/assessment/benchmark.json`.

| Chế độ | Trung vị tính trước → sau (ms) | P95 tính trước → sau (ms) | Đọc / ghi sau (ms) | Trung vị cả đọc ghi trước → sau (ms) | Thông lượng cả đọc ghi trước → sau (ảnh/s) |
|---|---:|---:|---:|---:|---:|
| Nhanh | 4,319 → 4,323 | 6,114 → 5,753 | 1,266 / 0,551 | 6,286 → 6,305 | 124,00 → 150,99 |
| Thích ứng | 12,912 → 12,981 | 15,515 → 15,843 | 1,240 / 0,682 | 15,222 → 15,058 | 54,62 → 63,56 |
| Nghiên cứu | 54,049 → 53,488 | 60,804 → 60,539 | 1,248 / 0,906 | 56,927 → 55,689 | 16,58 → 17,79 |

Chênh lệch trung vị tính thuần nằm trong khoảng −1,1% đến +0,6%. Chế độ thích ứng tăng 0,069 ms. Đỉnh bộ nhớ cư trú của cả tiến trình đo ba chế độ giảm từ 147,17 xuống 93,08 MiB. Luồng chính không nạp mã hiệu chuẩn SciPy. Lần chạy sau có thể hưởng bộ nhớ đệm đĩa. Không suy ra mức tăng tốc tính toán từ thông lượng đọc ghi.

Chạy lô hai luồng trên 2.152 ảnh hết 42,487 giây, 50,65 ảnh/s. Trung vị tính trong lô 30,354 ms, P95 57,156 ms. Đọc cộng theo luồng 11,427 giây, ghi báo cáo và bảng 1,467 giây, đỉnh bộ nhớ lấy mẫu 128,24 MiB mỗi 50 ms. Không cộng thời gian đọc chồng lặp. Lô chính thức xuất ít bảng nghiên cứu hơn, nên không dùng chênh lệch với 46,254 giây lịch sử để tuyên bố tăng tốc.

## Mốc nghiên cứu trước hợp nhất

Đo trên Intel Core i3-10100F, 4 nhân và 8 luồng logic. RAM nhận diện 7,87 GiB, còn khoảng 0,89 GiB ở bước kiểm tra đầu. Ổ D còn khoảng 49,1 GB. Không dùng GPU. Dùng Python 3.11.18 trong môi trường agrileaf, một luồng OpenCV, đặt số luồng OpenBLAS và OpenMP bằng 1.

## So sánh có đối chứng

Chương trình đo gốc tại `e4ec202:modules/m01_v21_performance.py` dùng cùng 12 mã hiệu chuẩn đầu theo thứ tự mã băm, lưu trong `machine.json`. Làm nóng mỗi tác vụ, đảo thứ tự tác vụ theo hạt giống 45621 và lặp ba lượt. Có 36 quan sát riêng mỗi tác vụ. Tính thuần dùng cùng ảnh đã nạp, đo có vào ra đọc lại RGB và mặt nạ rồi ghi báo cáo JSON trong thư mục tạm. Không tính mở trình thông dịch, tải cấu hình hay chạy nghiên cứu giả lập vào độ trễ API. Các chế độ thực hiện số phép đo khác nhau.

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
