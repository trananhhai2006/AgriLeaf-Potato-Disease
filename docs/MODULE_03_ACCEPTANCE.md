# Nghiệm thu Module 3 · Xử lý biểu đồ và chuẩn hóa thích ứng

Ngày 21/12/2026. Thuật toán 1.0, một [giao diện](../modules/m03_histogram.py), một [cấu hình](../configs/m03_histogram.json), một [sổ thực hành](../notebooks/03_histogram.ipynb). Đầu vào từ M1 2.1 tại `5864c38` và M2 2.0 tại `515b938`.

| Hạng mục | Kết luận |
|---|---|
| Nghiệm thu kỹ thuật | **PASS**. 219 kiểm thử đạt, đủ 2.152 bộ kết quả và 12 ô mã chạy thành công |
| Kiểm chứng phục hồi giả lập | Đã đo 330 biến thể. Chính sách tự động thấp hơn giữ nguyên về PSNR và SSIM trung bình trên phần giữ riêng |
| Mục tiêu nghiên cứu | Đạt một phần. Giảm số ảnh có cờ cũ và sai lệch phân bố lá. Chưa chứng minh tăng tương phản chung hoặc giảm nhiễu |
| Kiểm chứng thực tế | **PENDING HUMAN REVIEW**. Chưa có nhãn độc lập về chất lượng hoặc tổn thương |
| Bàn giao M4 | Đủ dữ liệu, đường dẫn, cảnh báo và khuyến nghị. Chưa triển khai M4 |

## Bảo toàn và kiểm thử

- Đối chiếu kho ban đầu với `origin/main`, gắn thẻ `m02-before-m03` tại `515b9387a017ed95633cff3b67fee99c82d4d1b4`. Sao lưu mã và đầu ra bên ngoài kho. Đã đọc lại kho nén và xác minh bản kê trước, sau cho **50.387 tệp** gồm dữ liệu gốc, đầu ra chính thức, đối chứng, mã lõi và cấu hình M1–M2. SHA-256 bản kê `73760b9bca585dbe6b02b1309bc2c0df63e2acebdf5f3f97b799bec583ad227f`.
- Xác nhận 6.456 ảnh gốc thuộc ba dạng. 2.152 bộ M2 có 83 ảnh đổi Gamma và 2.069 giữ nguyên. Có 9/152 ảnh khỏe có ứng viên, diện tích ước tính trung bình 0,00965% theo bảng M2. Trong hai lớp bệnh có 1.948/2.000 ảnh có ứng viên. Các số đếm không đo độ chính xác phân vùng.
- Trước khi triển khai, 182 kiểm thử đạt. Sau khi bổ sung 37 kiểm thử, `python -m pytest -q` đạt 219/219 trong 12,66 giây. `pip check` không phát hiện xung đột. Nhân mới `agrileaf` chạy đủ 12 ô mã trong 161,698 giây, gồm điều khiển tương tác. Bản có đầu ra chỉ lưu cục bộ.
- Hai ma trận 3 bit 4×4 và 8×8 khớp tính tay cho cả hai quy ước tích lũy. Đã kiểm thêm bài ra 4 mức. Trên 24 ảnh, sai lệch tối đa bằng 0 khi so cân bằng trừ mức đầu với OpenCV, trực tiếp với scikit-image sau quy đổi, CLAHE 8×8 giới hạn 2 với OpenCV và khớp nội suy với scikit-image. Nghịch đảo trái lệch tối đa 4 mức so với nội suy. Xem [công thức](m03/THEORY.md).
- `tests/verify_m03.py` đọc lại 6.456 tệp bắt buộc trong 263,23 giây. Xác nhận đúng mã, đúng khóa, ảnh PNG và NPY nhất quán, dựng lại được mọi ảnh đã đổi. Sai số lớn nhất của bốn số đo M1 bằng 0. Không thiếu ảnh hay có điểm ứng viên ngoài lá. Mã SHA-256 tham số M3 `696720ea3ecc5f1bdf4bb486309a2b7a05883890dc8c17fbf17011f028f7113d`.

## Kết quả chính thức trên ảnh sau M2

Chọn tham chiếu `e026e107e041cfa5` từ hiệu chuẩn. Khớp phân bố tính trên lá, áp bảng tra toàn ảnh. Đối với tương phản và chênh sáng, so thêm cân bằng và CLAHE lưới 2×2 giới hạn 4. Trộn 25% trên độ sáng, dịch chung kênh có chặn. M1 đo trước và sau trên cùng vùng. Xem [phương pháp](m03/ALGORITHMS.md) và [lựa chọn ảnh chuẩn](m03/REFERENCE_SELECTION.md).

| Lớp | Tổng | Giữ | Khớp | CLAHE toàn ảnh / lá | Có ứng viên bị bác | Rà soát | Ảnh có cờ cũ trước → sau |
|---|---:|---:|---:|---:|---:|---:|---:|
| Đốm vòng |1000|728|266|3 / 3|118|166|96 → 67|
| Mốc sương |1000|743|254|3 / 0|251|269|203 → 176|
| Khỏe |152|140|12|0 / 0|10|83|8 → 7|
| **Tổng** |**2152**|**1611**|**532**|**6 / 3**|**379**|**518**|**307 → 250**|

Cân bằng toàn khung và cửa sổ trượt mỗi cách có 0 đầu ra được chọn ở cả ba lớp. CLAHE là nhánh cục bộ được chọn trên 9 ảnh. Trong số giữ nguyên, 996 ảnh không có nhu cầu, 518 ảnh phải kiểm tra gồm đủ 483 ca từ M2, 97 ảnh không có ứng viên đạt. Một ảnh có thể bị bác một ứng viên nhưng nhận ứng viên khác. Cờ điều phối M1 hiện tại tính riêng cho 462 → 406 ảnh. Không có ảnh chuyển từ không có cờ cũ sang có cờ cũ.

| Trung bình toàn khung | Sáng | Phương sai | Lượng tin (bit) | Độ dốc |
|---|---:|---:|---:|---:|
| Đốm vòng |0,53695 → 0,53339|0,03544 → 0,03474|7,3283 → 7,3116|0,11320 → 0,11292|
| Mốc sương |0,46804 → 0,47429|0,02418 → 0,02467|7,0903 → 7,0820|0,08172 → 0,08274|
| Khỏe |0,50185 → 0,50327|0,02628 → 0,02640|7,2249 → 7,2216|0,11738 → 0,11770|
| Chung |0,50245 → 0,50380|0,02956 → 0,02947|7,2104 → 7,1985|0,09887 → 0,09923|

| Lớp | Chạm biên kênh trong lá (%) | Nhiễu DCT M1 | Δab | Tỷ số biên | API trung vị / P95 (ms) |
|---|---:|---:|---:|---:|---:|
| Đốm vòng |0,680 → 0,515|0,356 → 0,431|0,053|0,992|238,11 / 736,99|
| Mốc sương |0,352 → 0,280|0,339 → 0,403|0,055|1,013|201,14 / 598,84|
| Khỏe |0,342 → 0,332|0,353 → 0,379|0,014|1,004|190,36 / 420,27|

Trên 541 ảnh thay đổi, ΔE76 trung bình 2,105, Δab 0,203, sai góc sắc trên điểm đủ bão hòa 0°, đổi bão hòa tuyệt đối 5,21 trên thang 255. Chạm biên kênh 0,538% → 0,095%. Tỷ số biên mạnh 1,011, tỷ số biên ứng viên 1,010 trên 532 ảnh có phép đo. Sai màu vùng tối và tăng nhiễu DCT cần kiểm tra riêng. Xem [giới hạn](m03/LIMITATIONS.md).

## Nghiên cứu và bàn giao

- Trên 432 ảnh giữ riêng, 100 ảnh đổi và 58 → 47 ảnh có cờ cũ. Tập đã dùng ở M2. Trên 165 biến thể của 5 nguồn giữ riêng, giữ nguyên đạt 19,285 dB và SSIM 0,8303, chính sách đạt 19,227 dB và 0,8297. Khớp cố định đạt 20,097 dB và 0,8593. Giữ cấu hình đã khóa. Xem [đối chứng 26 phương án và tái lập](m03/EXPERIMENTS.md).
- Lô chạy 408,662 giây, 5,266 ảnh/giây, đỉnh RAM tiến trình 132,72 MiB dùng chung các lớp. API trung vị 214,79 ms và phân vị 95 là 645,54 ms. Xem [hiệu năng](m03/PERFORMANCE.md).
- `outputs/m03/processing/<lớp>/<mã>/` có `03_norm_local.npy`, `03_rgb.png` và `03_metrics.json`. 11 ca có thêm biểu đồ, đường tích lũy và ảnh so sánh. Xem `m04_handoff.csv`, `review_queue.csv`, `failure_cases.csv`, `group_statistics.csv` và `verification.json` tại `outputs/m03`. [Tích hợp M4](m03/INTEGRATION_GUIDE.md) · [78 câu vấn đáp](m03/VAN_DAP.md).
