# Hiệu năng M3

Đo trên Intel Core i3-10100F, RAM hệ điều hành thấy 7,87 GiB, Python 3.11.18, NumPy 2.4.6, OpenCV 5.1.0 và scikit-image 0.26.0. Hai luồng xử lý ảnh, OpenCV một luồng, không dùng GPU. Chỉ giữ ảnh của lượt đang xử lý, gộp các dòng thống kê sau lô. Bảng tra cứu và phân bố khóa dùng lại trong tiến trình. Không tạo kho ảnh giả lập. Chỉ tạo biểu đồ minh họa cho 11 ca.

## Chạy 2.152 ảnh trong chế độ nghiên cứu

| Phạm vi | Trung vị ms | Phân vị 95 ms |
|---|---:|---:|
| Đọc đầu vào M2 |47,67|174,91|
| API gồm M1 |214,79|645,54|
| Xét ứng viên bên trong API |0,14|339,00|
| Ghi bộ ba tệp |20,24|98,36|
| Một lượt gồm thống kê |304,71|831,79|

`outputs/m03/run.json` và `benchmark.csv` ghi 408,662 giây theo đồng hồ thực, 5,266 ảnh/giây, đỉnh bộ nhớ thường trú tiến trình 132,72 MiB. Lô có hai lượt đồng thời. Không cộng các phân vị hay nhân trung vị với số ảnh để suy ra thời gian thực. Phần xét thường ngắn vì đa số không cần thử hoặc đang chờ rà soát. Phân vị 95 gồm các lần đo M1 bổ sung. Không tính thời gian sao lưu, hiệu chuẩn, kiểm chứng và sổ thực hành vào thời gian lô. Tài nguyên dùng chung với tiến trình khác, không coi đây là cam kết độ trễ.

## Đối chứng cùng phạm vi

Biểu đồ kèm xác suất và tích lũy mất trung vị 0,274 ms trên 24 ảnh, mỗi ảnh lấy trung bình 20 lượt. Trên cùng 12 ảnh giữ riêng, trung vị của phép dựng ảnh gồm chuyển đổi màu lần lượt là 9,15 ms cân bằng, 10,09 ms khớp ảnh đơn, 143,40 ms cửa sổ 31, 9,20 ms cân bằng thích ứng và 8,68 ms CLAHE lưới 2. Xem `ablation_results.csv`. Các phép đơn không gọi lại M1 như chính sách đầy đủ. Cửa sổ trượt tốn nhiều phép so sánh và tăng chỉ báo nhiễu, nên dùng cho minh họa. Không so thời gian của API với riêng một phép biến đổi để công bố hệ số tăng tốc.
