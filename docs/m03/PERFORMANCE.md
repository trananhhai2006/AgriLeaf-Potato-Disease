# Hiệu năng M3

## Đối chứng V1 lưu tại outputs/research/m03/v1

Đo trên Intel Core i3-10100F, RAM hệ điều hành thấy 7,87 GiB, Python 3.11.18, NumPy 2.4.6, OpenCV 5.1.0 và scikit-image 0.26.0. Hai luồng xử lý ảnh, OpenCV một luồng, không dùng GPU. Chỉ giữ ảnh của lượt đang xử lý, gộp các dòng thống kê sau lô. Bảng tra cứu và phân bố khóa dùng lại trong tiến trình. Không tạo kho ảnh giả lập. Chỉ tạo biểu đồ minh họa cho 11 ca.

## Chạy 2.152 ảnh trong chế độ nghiên cứu

| Phạm vi | Trung vị ms | Phân vị 95 ms |
|---|---:|---:|
| Đọc đầu vào M2 |47,67|174,91|
| API gồm M1 |214,79|645,54|
| Xét ứng viên bên trong API |0,14|339,00|
| Ghi bộ ba tệp |20,24|98,36|
| Một lượt gồm thống kê |304,71|831,79|

`outputs/research/m03/v1/run.json` và `benchmark.csv` ghi 408,662 giây theo đồng hồ thực, 5,266 ảnh/giây, đỉnh bộ nhớ thường trú tiến trình 132,72 MiB. Lô có hai lượt đồng thời. Không cộng các phân vị hay nhân trung vị với số ảnh để suy ra thời gian thực. Phần xét thường ngắn vì đa số không cần thử hoặc đang chờ rà soát. Phân vị 95 gồm các lần đo M1 bổ sung. Không tính thời gian sao lưu, hiệu chuẩn, kiểm chứng và sổ thực hành vào thời gian lô. Tài nguyên dùng chung với tiến trình khác, không coi đây là cam kết độ trễ.

## Đối chứng cùng phạm vi

Biểu đồ kèm xác suất và tích lũy mất trung vị 0,274 ms trên 24 ảnh, mỗi ảnh lấy trung bình 20 lượt. Trên cùng 12 ảnh giữ riêng, trung vị của phép dựng ảnh gồm chuyển đổi màu lần lượt là 9,15 ms cân bằng, 10,09 ms khớp ảnh đơn, 143,40 ms cửa sổ 31, 9,20 ms cân bằng thích ứng và 8,68 ms CLAHE lưới 2. Xem `ablation_results.csv`. Các phép đơn không gọi lại M1 như chính sách đầy đủ. Cửa sổ trượt tốn nhiều phép so sánh và tăng chỉ báo nhiễu, nên dùng cho minh họa. Không so thời gian của API với riêng một phép biến đổi để công bố hệ số tăng tốc.

## Thuật toán 2.0 trên cùng máy

Phép so ghép cặp dùng 12 mã từng giữ và 12 mã từng đổi ở V1, chọn trước bằng hạt giống 60317. Nạp RGB M2, hai mặt nạ và hồ sơ đúng một lần trước khi bấm giờ. Cả hai API ở chế độ nghiên cứu, gồm M1, một luồng OpenCV. Chạy V1 rồi V2 và đảo thứ tự ở lượt sau. Có 48 lượt mỗi bản. V1 chạy trực tiếp từ mã Git đã gắn thẻ. Không có đọc hoặc ghi ảnh trong phép đo này.

| Chỉ số API ghép cặp | V1 | V2 |
|---|---:|---:|
| Trung bình (ms) |188,89|191,72|
| Trung vị (ms) |175,80|186,89|
| Phân vị 95 (ms) |349,84|414,16|
| Lần lượt gọi API (ảnh/giây) |5,29|5,22|
| RAM thường trú cao nhất tại điểm lấy mẫu (MiB) |109,20|110,11|

Trung vị tăng 6,3%, phân vị 95 tăng 18,4%, trung bình tăng 1,5%. Cùng tiến trình nên hai cột RAM chỉ mô tả dung lượng quan sát sau lời gọi. Các phép dựng theo vùng, kiểm Haar và thử mức pha thứ hai làm tăng công việc ở một số ảnh. Kết quả chưa chứng minh tăng tốc. Dữ liệu gốc ở `outputs/research/m03/optimization/paired_time.csv`.

### Đo cả lô V2

| Công đoạn | Trung vị ms | Phân vị 95 ms |
|---|---:|---:|
| Đọc |107,50|239,63|
| API, gồm cả M1 |352,93|932,89|
| Xét ứng viên trong API |0,21|553,95|
| Ghi bộ ba tệp |47,73|104,37|
| Tổng một ảnh |536,29|1.114,72|

Hai luồng làm việc, một luồng OpenCV. Toàn lô mất 661,31 giây, đạt 3,254 ảnh/giây, đỉnh bộ nhớ tiến trình 134,48 MiB. Lô lịch sử mất 408,66 giây, 5,266 ảnh/giây, 132,72 MiB. Lần đo V2 trùng thời gian tạo và chấm biến thể, kiểm tra SHA-256 nên độ trễ đọc và ghi cũng tăng mạnh. Không gán toàn bộ chênh lệch cho mã mới. Kiểm tra độc lập lô V2 mất thêm 267,20 giây.

Chỉ xét các phương pháp có liên quan đến vấn đề. Dựng bảng theo lượng tử và lưu đệm ngân hàng. Bỏ qua phép đo sâu khi ứng viên không đủ lợi ích, dừng khi đã tìm được phương án an toàn có thứ hạng cao nhất. Dùng lại M1 khi giữ nguyên. Trong `ablation_results.csv`, `median_ms` là thời gian gia tăng của từng nhánh trong bộ thử, V1 lưu thời gian API còn V2 tận dụng chẩn đoán M1 sẵn có. `process_rss_max_mib` là bộ nhớ chung lấy mẫu khi chấm. Không chia hai số thời gian trong bảng này để suy ra tăng tốc API.

### Chạy lại notebook

Hai lần chạy đủ 18 ô mã từ nhân mới mất 167,747 và 163,087 giây. Ở lượt đầu, dấu thời gian của nhân cho thấy khoảng chờ gần 149 giây giữa ô tạo điều khiển tương tác và ô kế tiếp. Cả hai lần đều trả kết quả và vượt kiểm tra lỗi, nhưng thời gian chờ này còn cao. Không cộng thời gian chạy notebook vào phép đo API.
