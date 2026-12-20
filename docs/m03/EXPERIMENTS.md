# Thiết kế và kết quả thực nghiệm

## Tái lập

Dùng cây làm việc có dữ liệu gốc, M1, M2 và bảng nhóm ảnh tại `outputs/research/m02`. Chạy lệnh từ gốc, trên cây kết quả M3 mới nếu muốn giữ các lần đo thời gian trước. Bản đã nghiệm thu có thể kiểm tra trực tiếp bằng ba lệnh cuối. Khi chỉ cần gọi API, không cần tạo lại ngân hàng tham chiếu.

```powershell
conda activate agrileaf
$env:OPENBLAS_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
python -m experiments.m03.data
python -m experiments.m03.calibrate
python -m experiments.m03.run
python -m experiments.m03.experiments
python -m experiments.m03.report
python -m experiments.m03.colors
python tests/verify_m03.py
python tests/run_m03_notebook.py
python -m pytest -q
```

Bước đầu kiểm 7 tệp mỗi ảnh, tái tạo RGB theo Gamma đã ghi, xác minh NPY, màu, mặt nạ, mã ảnh, giao thức, khóa M2 và các tổng bàn giao. Ảnh chồng lớp chỉ được đọc để kiểm tra kiểu và hình học. Kế thừa mã nguồn M2 cho cả ba dạng ảnh, kiểm tra băm RGB và ba cặp gần trùng đã biết không vượt ranh giới tập. Mỗi biến thể kế thừa mã trước khi gây suy giảm. Không dùng nhãn lớp để chọn tham số.

| Tập M2 | Tổng | Hậu kiểm | Giữ | Khớp | CLAHE toàn khung | CLAHE lá | Cảnh báo cũ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hiệu chuẩn |1373|327|1035|332|4|2|196 → 165|
| Xác thực |347|68|244|101|1|1|53 → 38|
| Giữ riêng |432|88|332|99|1|0|58 → 47|

Các nguồn đã được dùng ở M1 hoặc M2. Tập giữ riêng đánh giá cấu hình M3 sau khóa, chưa có tập ảnh hiện trường độc lập. Đọc bảng cũ để đối chiếu hợp đồng trước khi chọn cấu hình. Không tính kết quả M3 giữ riêng khi hiệu chuẩn.

## Khóa tham số

Hạt giống 45603. Sau [chọn tham chiếu](REFERENCE_SELECTION.md), lấy 32 ảnh hiệu chuẩn khác bằng hạt giống cố định. Trên 12 ảnh đầu × năm suy giảm vừa, so 5 cách khớp và tích 6 giới hạn (0,5 đến 4) với 4 lưới (2, 4, 8, 16). Thử cửa sổ 3, 5, 7, 15, 31 trên 4 ảnh đầu × năm. Mỗi họ chọn hạng trung bình tốt nhất của sai số tuyệt đối và bình phương vùng lá. Khớp ảnh đơn đạt 22,14 và 755,32. CLAHE 2×2 giới hạn 4 đạt 22,35 và 807,19. Cửa sổ 31 đạt 23,51 và 869,69 trên mẫu nhỏ hơn. Cửa sổ chỉ giữ cho đối chứng. Tỷ lệ trộn 25% và vành 6 điểm đặt trước nhằm giới hạn mức can thiệp, chưa xác nhận là tối ưu.

Lấy phân vị 10, 50, 90 của 999 ảnh đủ điều kiện cho độ sáng, tương phản và của 32 mẫu cho chênh sáng theo ô. Kích hoạt khi sáng ngoài [94,56, 136,62], độ lệch chuẩn dưới 29,00 hoặc chênh sáng trên 68,42 mức, cùng các điều kiện [điều phối](ALGORITHMS.md). Tâm tương ứng 113,97, 37,12 và 46,84. Đây là chuẩn nội bộ theo phân bố lá. Không thay ngưỡng M1.

Trong 64 lượt khớp và CLAHE nhẹ, dùng phân vị 95 cho sai lệch và phân vị 5 cho giữ biên, có trần bảo toàn đặt trước để một số mẫu xấu không đẩy ngưỡng quá rộng. Khóa Δab ≤ 0,3293, tăng tỷ lệ chạm biên kênh ≤ 0,005, hai tỷ số nhiễu ≤ 1,32, sai lệch Sobel vành ≤ 25, tỷ số biên mạnh ≥ 0,9070 và biên ứng viên ≥ 0,9041 khi có phép đo. Xem `search.csv`, `guard_fit.csv` trong `outputs/research/m03`. Cấu hình đóng gói từ đó được kiểm mã băm trước khi áp dụng.

## Đối chứng cùng 24 ảnh

Lấy 12 nguồn không hậu kiểm mỗi tập xác thực và giữ riêng. Mỗi nguồn chạy 26 phương án. Trích trung bình 12 ảnh giữ riêng từ `outputs/m03/ablation_results.csv`. Chỉ báo nhiễu đo tần số cao trên cùng điểm trơn, 1 là bằng trước. Độ lệch chuẩn tính trên lá ở thang 255.

| Phép biến đổi | Độ lệch chuẩn | Tỷ số nhiễu | Δab |
|---|---:|---:|---:|
| Giữ nguyên |38,47|1,000|0|
| Cân bằng toàn ảnh |57,43|1,726|0,799|
| Khớp ảnh đơn |36,45|1,023|0,598|
| Khớp trung bình ngân hàng |34,77|0,977|0,523|
| Cục bộ 31 |66,58|2,676|1,223|
| Cân bằng thích ứng 8×8 |66,49|2,413|1,148|
| CLAHE mặc định OpenCV |66,46|2,412|1,147|
| CLAHE 8×8 giới hạn 2 |57,33|1,843|0,820|
| CLAHE 2×2 giới hạn 4 |59,78|1,799|0,860|
| CLAHE riêng lá, chuyển mềm |67,91|2,074|1,045|
| CLAHE 25%, giảm giới hạn khi cần |43,44|1,192|0,247|
| Thêm điều kiện nhiễu |43,44|1,192|0,247|
| Chính sách đầy đủ |38,25|1,002|0,067|

Các phép riêng đầu bảng dùng toàn cường độ để thấy rủi ro. Hai hàng CLAHE nhẹ trùng kết quả trên mẫu này, chưa chứng minh ích lợi riêng của bước giảm giới hạn. Xử lý cục bộ và AHE bị loại khỏi danh sách tự động do tăng tần số cao. Cân bằng toàn ảnh vẫn là ứng viên khi tương phản thấp nhưng không được chọn trong lô. Có 2/12 ảnh qua chính sách giảm tỷ số tương phản ứng viên. Trên cùng phép CLAHE 25%, Δab của ảnh xám, tách kênh RGB, Y, L*, V và dịch chung có chặn lần lượt 26,565, 4,222, 0,327, 0,538, 1,563 và 0,247. Dịch chung được giữ vì bảo toàn hiệu kênh. Bảng `method_comparison.csv` lưu cả các phương án áp bảng riêng lá, toàn ảnh, vùng ngoài ứng viên và chuyển biên mềm.

## Phục hồi giả lập

Mười nguồn sau M2, năm xác thực và năm giữ riêng. Mỗi nguồn có ba mức của thiếu sáng, thừa sáng, tương phản thấp, chiếu sáng không đều, bóng, đốm sáng, Gamma và chiếu sáng kết hợp lần lượt nhiễu Gaussian, muối tiêu, nén JPEG hoặc mờ. Cố định mặt nạ M2. `synthetic_evaluation.csv` có 330 biến thể × 5 phương án. Tham chiếu là ảnh xám trước gây suy giảm. Bảng dưới lấy trung bình từng ảnh trên 165 biến thể giữ riêng. Sai lệch chênh sáng so sánh biên độ sáng theo ô với ảnh nguồn.

| Phương án | Sai số tuyệt đối | PSNR (dB) | SSIM | Sai lệch chênh sáng |
|---|---:|---:|---:|---:|
| Giữ nguyên |26,766|19,285|0,8303|18,553|
| Khớp 25% |23,991|20,097|0,8593|15,255|
| CLAHE 25% |24,366|19,627|0,8444|17,424|
| CLAHE lá 25% |26,073|19,163|0,8413|18,976|
| Tự động |26,886|19,227|0,8297|18,286|

Tự động chọn giữ 140, khớp 20, CLAHE 3, cân bằng 1 và CLAHE lá 1. Thiếu sáng tăng từ 14,835 lên 15,391 dB. Bóng cục bộ giảm từ 25,533 xuống 24,944 dB, chiếu sáng không đều giảm từ 19,263 xuống 19,150 dB. Trên xác thực, giữ nguyên đạt 19,113 dB và 0,82495, tự động đạt 19,173 dB và 0,82487. Lợi ích phục hồi trung bình của bộ tự động chưa được chứng minh. Khớp cố định tốt hơn trung bình trên giả lập nhưng không kiểm soát từng ca rủi ro. Không đổi lựa chọn sau khi xem kết quả.

## Đối chiếu ảnh thật

[Biên bản](../MODULE_03_ACCEPTANCE.md) ghi đầy đủ số ảnh. Trên 541 ảnh thay đổi, khoảng cách phân bố lá tới tham chiếu giảm 21,107 → 15,918 mức, độ lệch chuẩn lá 36,745 → 36,689, biên độ sáng theo ô 49,880 → 49,389. Đây là dịch chuyển phân bố, chưa phải bằng chứng cải thiện quan sát. Chạy lại M2 riêng trên 32 ảnh đầu thay đổi và 4 ảnh giữ nguyên trong bảng để đo độ nhạy. Trên 32 ca thay đổi, giao trên hợp trung bình của lá 0,9953, ứng viên 0,9221 và đường biên lá 0,8442. Tỷ lệ diện tích ước tính đổi trung bình +0,033 điểm phần trăm khi có đủ hai phép đo. Mẫu thuận tiện, không đại diện toàn bộ. Không dùng mặt nạ tính lại để ghi đè M2.
