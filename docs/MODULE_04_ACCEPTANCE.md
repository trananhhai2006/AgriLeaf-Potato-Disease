# Nghiệm thu Module 4 · Lọc không gian thích ứng và khớp mẫu

Ngày 22/12/2026 · Phiên bản 2.0 · Mốc đối chứng `87c25e9`, thẻ `m04-v1-before-optimization`.

| Phạm vi | Kết luận | Căn cứ |
|---|---|---|
| Kỹ thuật | PASS | 287/287 kiểm thử, nhân mới chạy 21 ô mã trong 17,308 giây, 6.456 tệp chính đọc lại đủ |
| Nghiên cứu | PARTIAL | Nhận diện nhẹ và định vị xoay tiến bộ. Tổn thất phục hồi và khớp nhầm chưa đạt yêu cầu triển khai mặc định |
| Ảnh thật | PENDING HUMAN REVIEW | 520 hồ sơ, chưa có nhãn chất lượng hoặc tổn thương độc lập |

## Quyết định phát hành

Một API `modules.m04_spatial_filter.process_spatial`, một sổ `notebooks/04_spatial_filter.ipynb`, một khóa `configs/m04_spatial_filter.json`. Giữ bộ chọn cũ cùng kiểm tra xung và quyền phủ quyết của M1. Đầu dò nhẹ mới là tín hiệu chẩn đoán. Giữ khớp đa tỷ lệ cho chế độ thích ứng và cho phép xoay trong chế độ nghiên cứu. Không điều chỉnh ngưỡng theo kết quả giữ riêng. Các quy trình hiệu chuẩn, phân tích, khớp mẫu và xác thực cũ đã chuyển về lịch sử Git. Bộ chấm dùng chung được giữ trong `experiments/m04/evaluate.py`.

Đã kiểm thử lại tương quan, tích chập, bốn cách xử lý biên, bộ lọc trung bình, nhị thức, Gaussian, trung vị, lọc tách, SVD và Cosine. Giữ ví dụ tính tay và đối chứng thư viện. Xem [lý thuyết](m04/THEORY.md), [thuật toán](m04/ALGORITHMS.md), [lọc tách](m04/SEPARABLE_FILTERING.md), [132 câu vấn đáp](m04/VAN_DAP.md). Giữ 263 kiểm thử cũ, thêm 24 ca. `python -m pip check` không báo xung đột.

## Thực nghiệm và giới hạn

| Trên cùng 750 suy giảm | PSNR dB | SSIM | MAE | Kém hơn giữ nguyên |
|---|---:|---:|---:|---:|
| Giữ nguyên | 26,197 | 0,74219 | 10,263 | 0 |
| Bộ chọn V1 | 28,899 | 0,81021 | 8,566 | 7 |
| Nhánh thử nghiệm khóa trước | 28,837 | 0,80208 | 9,302 | 56 |
| Bản phát hành, chạy lại sau lựa chọn | 26,702 | 0,75668 | 9,447 | 4 |

Có 120 nguồn khác bộ M4 cũ, chia 60/30/30. Cả ba nhánh giữ nguyên 30/30 đối chứng giữ riêng. Nhánh thử nghiệm không thay được V1. Phương án phát hành đạt 0,53% ca xấu khi kiểm tra lại, nhưng bỏ lỡ 366/750 cơ hội theo PSNR, cách giới hạn lý tưởng 3,112 dB so với mục tiêu 0,5. Bốn ca xấu cùng một nguồn. Kết quả chạy lại không có tính độc lập để chứng minh ưu thế của phương án dự phòng.

[Phân tích nhiễu](m04/NOISE_ANALYSIS.md) ghi 150/150 trường hợp Gaussian nhẹ được phát hiện ở nhánh mới, với hạn chế nặng ở σ cao. [Khớp mẫu](m04/TEMPLATE_MATCHING.md) định vị đúng 720/720 cảnh cài mẫu trên lưới đã biết, gồm 30/30 ca thuần xoay 90°, nhưng nhận nhầm 4/30 nền tự nhiên không cài. [Đối chứng chi tiết](m04/EXPERIMENTS.md) gồm hồi quy 600 ca cũ, kiểm tra thành phần, khoảng tin cậy, ca xấu và lệnh tái lập.

## Lô chính thức

| Nhóm | Số ảnh giữ nguyên | Kế thừa | Cần xem trước M5 | Có cờ M1 trước / sau | Khớp |
|---|---:|---:|---:|---:|---:|
| Đốm vòng | 1.000 | 166 | 166 | 150 / 150 | 1 |
| Mốc sương | 1.000 | 269 | 269 | 236 / 236 | 0 |
| Khỏe | 152 | 83 | 85 | 13 / 13 | 0 |
| Tổng | 2.152 | 518 | 520 | 399 / 399 | 1 |

Toàn bộ dùng cạnh 1, α=0, không có σ lọc. 2.150 ảnh thiếu bằng chứng, hai ảnh từng bị nhận dạng xung ngẫu nhiên đã chặn do mâu thuẫn. ΔE76 và Δab bằng 0, tỷ số biên và kết cấu bằng 1 trong sai số số thực. Không phát sinh cờ mới. 2.151 ảnh không khớp, ảnh khớp duy nhất là nguồn mẫu. [Hai ca thật](m04/REAL_IMAGE_FAILURE_ANALYSIS.md), [chính sách an toàn](m04/SAFETY_POLICY.md), [kết cấu](m04/TEXTURE_PRESERVATION.md) và [hạn chế](m04/LIMITATIONS.md) giải thích quyết định.

Lô chạy 179,351 giây, 12,00 ảnh/giây, đỉnh 115,53 MiB. P50/P95 API 91,46/152,86 ms. So sánh xen kẽ trên cùng 34 ảnh cho trung vị V1 62,51 ms và phát hành 62,73 ms. Xem [phạm vi đo](m04/PERFORMANCE.md).

## Kiểm chứng và bàn giao

- Đã kiểm tra 34.561 tệp bảo vệ gồm dữ liệu, mẫu và thành phần M1–M3. Mã băm danh mục `f2e83710acd1be4a060475bd669a307477fe1790e6b706902dff1d957ec9b9f4`.
- Bản sao nguồn và 6.717 tệp M4 cũ được kiểm tra trước thay đổi. Kết quả đối chứng ở `outputs/research/m04/v1`.
- Khóa tham số `6f84cb5f09fa2ea9f5d7b58c6450272f4a151b470ff6fb8a5c3998f042ae8573`. Danh mục kết quả `outputs/research/m04/study/output_sha.csv` có SHA-256 `1f9efe79eea478739db03e9072e2fad6af6d8f3e545d8e46b2e8c7904bd1dedc`.
- `tests/verify_m04.py` đọc PNG bằng Pillow, nạp NPY không cho phép đối tượng tuần tự hóa, đối chiếu ảnh xám, JSON, liên kết nguồn và trạng thái. Sai số Cosine lớn nhất 1,20×10⁻⁷. Không thiếu tệp, không có điểm ứng viên ngoài lá.
- [Hợp đồng M5](m04/INTEGRATION_GUIDE.md) dùng `outputs/m04/m05_handoff.csv` đủ 2.152 mã duy nhất. Giữ 520 ca cần xem xét, các ca còn lại chưa có bằng chứng cần lọc tần số. M5 chưa triển khai.
