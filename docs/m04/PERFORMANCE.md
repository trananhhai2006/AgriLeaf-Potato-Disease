# Hiệu năng M4

## Đợt chạy 22/12/2026

CPU i3-10100F, RAM 7,87 GiB, hai luồng xử lý ảnh, OpenCV một luồng mỗi phép, không dùng GPU. Lô chính thức mất 179,351 giây cho 2.152 ảnh, 12,00 ảnh/giây. Đỉnh bộ nhớ tiến trình 115,53 MiB. P50/P95/P99 API là 91,46 / 152,86 / 204,16 ms. Trung vị đọc 35,11 ms, ghi 17,37 ms, ước lượng nhiễu 12,19 ms, chất lượng 27,77 ms, khớp mẫu 18,36 ms. Hai mốc lọc và chấm ứng viên bằng 0 cho lô chính thức vì không có ảnh đủ điều kiện. Tổng các phân vị không nhất thiết bằng phân vị của tổng.

So công bằng qua `benchmark.py` trên 34 ảnh chung gồm hai ca mâu thuẫn, hai lượt đảo thứ tự sau làm nóng, không tính đọc ảnh. Mỗi API có 68 lượt đo. V1 đạt P50/P95 62,51/149,88 ms. Bản phát hành 62,73/107,26 ms. Trung vị tăng 0,22 ms. Các phân vị cao nhạy với số lần đo ít. Không quy mức giảm thời gian lô so với 363,243 giây cũ cho riêng mã nguồn. Tải máy và trạng thái bộ nhớ đệm khác nhau.

Nhánh thử nghiệm chạy lô khi đang kiểm tra SHA và chấm ảnh trong nền, mất 615,97 giây, đỉnh 104,50 MiB. Trong phép đo xen kẽ riêng cùng điều kiện tải, trung vị khớp xoay 80,95 ms so với 44,39 ms cho cách cũ. Lưu tối đa 128 biến thể mẫu, giảm nửa độ phân giải và chỉ tinh chỉnh 12 đỉnh. Vẫn chưa đủ bằng chứng để bật mặc định.

## Lịch sử V1

Máy Intel Core i3-10100F, RAM khả dụng cho hệ điều hành khoảng 7,87 GiB, Python 3.11.18 trong Conda agrileaf. Không dùng GPU. Hai luồng xử lý lô, mỗi phép OpenCV dùng một luồng. Đọc 2.152 bộ đầu vào, xử lý và ghi kết quả cùng bảng tổng hợp mất 363,243 giây, 5,924 ảnh/giây. Đỉnh bộ nhớ làm việc của tiến trình 104,59 MiB. Đo riêng với kiểm chứng, mô phỏng và vẽ hình minh họa. Máy có tải đồng thời, nên dùng số đo làm mốc cho lần chạy này.

| Thành phần | Trung vị ms | Phân vị 95 ms |
|---|---:|---:|
| Đọc | 93,20 | 299,92 |
| Kiểm tra và đo nhiễu | 15,12 | 30,91 |
| Chất lượng M1 và điều phối liên quan | 46,27 | 90,43 |
| Dựng bộ lọc | 0 | 0 |
| Đánh giá ứng viên | 0 | 0 |
| Định vị | 26,93 | 49,07 |
| API | 142,75 | 255,46 |
| Ghi | 40,16 | 192,01 |
| Toàn lượt mỗi ảnh | 293,25 | 660,88 |

Chỉ hai ảnh sinh ứng viên, nên phân vị 95 của thời gian lọc bằng 0. Các phân vị không cộng được. Thời gian API còn gồm đo cấu trúc khi giữ nguyên và chuẩn bị báo cáo. Thời gian trung bình mỗi nhánh giả lập trong `ablation_results.csv` chỉ đo phần tạo đầu ra sau khi đã phân tích chung, không gồm chấm với ảnh tham chiếu. Cột rss là bộ nhớ tiến trình lấy mẫu khi chấm, không phải bộ nhớ riêng mỗi bộ lọc.

Bộ nhớ đệm giữ hệ số một chiều, mẫu và cấu hình. Đọc tuần tự từng nguồn khi tạo biến thể, giữ bảng điểm thay vì giữ tất cả ảnh. Dừng sớm sau ứng viên an toàn đầu tiên. [So sánh 180 cặp lọc tách](SEPARABLE_FILTERING.md) đo ba triển khai độc lập.
