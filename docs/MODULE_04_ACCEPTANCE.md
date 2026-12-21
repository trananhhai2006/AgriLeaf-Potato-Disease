# Nghiệm thu M4 · Lọc không gian thích ứng và định vị mẫu

**Ngày 21/12/2026 · Thuật toán 1.0 · Mốc trước triển khai `ca46e7f`**

| Phạm vi | Trạng thái | Bằng chứng |
|---|---|---|
| Nghiệm thu kỹ thuật theo các hạng mục chức năng M4 | **PASS** | 263/263 kiểm thử, 16 ô mã, đọc lại 2.152 bộ đầu ra, 2.152 dòng bàn giao |
| Phục hồi giả lập và định vị | **PARTIAL** | Vượt giữ nguyên theo trung bình, có 11 ca kém hơn, trượt khi xoay và còn sai lệch kết cấu |
| Chất lượng thực tế | **PENDING HUMAN REVIEW** | Chưa có ảnh sạch và nhãn tổn thương độc lập. Hai ảnh thay đổi cần kiểm tra thêm |

Đã đọc [đề cương môn học](https://drive.google.com/file/d/1syymwY2lAI--56JtrBDTkfwoUuhKSQj5/view). Phần M4 yêu cầu bảng PSNR Gaussian và muối tiêu cho bốn bộ lọc, tỷ số chi phí phân tách và tọa độ Cosine. Xem [bảng bắt buộc](m04/EXPERIMENTS.md), [phân tách](m04/SEPARABLE_FILTERING.md) và [định vị](m04/TEMPLATE_MATCHING.md). Đã kiểm tra bằng ma trận 3, 4, 5, 8 tự dựng. Chưa có bản giáo trình để xác minh trùng từng ma trận in trong sách.

## Đầu vào và tính toàn vẹn

- M1 2.1 tại `5864c38`, M2 2.0 tại `515b938`, M3 2.0 tại `ca46e7f`. Trước nâng cấp, 233 kiểm thử đạt. Sau bổ sung 30 kiểm thử M4, toàn bộ 263 đạt. `pip check` không báo xung đột. Không thêm thư viện.
- M3 giữ 1.533 ảnh, hiệu chỉnh 619 ảnh, chuyển 518 ca hậu kiểm. Còn 243 cảnh báo theo tiêu chí cũ. Tỷ số tần số cao 1,066 ở nhóm đã hiệu chỉnh chưa chứng minh nhiễu.
- Điểm khôi phục `m03-complete-before-m04`, kho sao lưu cục bộ `D:/AgriLeaf-Backups/ca46e7f-before-m04` chứa mã, tệp đầu vào và đầu ra chính thức. 34.560 tệp được kiểm tra SHA-256, gồm 6.456 ảnh thô. Mã băm bản kê `c30b6f05cd0627bf85cabc37a559cd8f442f4d67d095d03e5779d5d9803ca836`. Tệp nghiên cứu cũ ngoài phạm vi bản sao đầu ra chính thức.
- `tests/verify_m04.py` đọc lại 6.456 tệp bắt buộc. Không thiếu dòng hay tệp, 0 điểm ứng viên ngoài lá. Sai lệch Cosine khi tính lại hộp đã lưu là 1,1921×10⁻⁷. Đối chiếu thêm 12 dự đoán API với các nhánh đã chấm. [Notebook](../notebooks/04_spatial_filter.ipynb) chạy đủ 16 ô mã trong nhân agrileaf mới. Bản lưu Git không có kết quả nhúng.

## Kết quả chính

100 nguồn cho 2.400 ảnh suy giảm và 100 đối chứng. Ở 600 ảnh suy giảm từ 25 nguồn giữ riêng, PSNR tăng từ 24,168 lên 29,975 dB, SSIM từ 0,69736 lên 0,82479, MAE giảm từ 9,001 xuống 6,462. Cả 100 đối chứng không thêm nhiễu giữ nguyên. Định vị đa tỷ lệ khớp đúng 247/275 cảnh ghép và 0/25 cảnh âm trả hộp. Không có bằng chứng về độ chính xác nhận diện bệnh.

| Nhóm | Ảnh | Giữ nguyên | Trung vị chọn lọc | Hậu kiểm | Có cờ M1 trước → sau | Khớp mẫu |
|---|---:|---:|---:|---:|---:|---:|
| Đốm vòng | 1.000 | 1.000 | 0 | 166 | 150 → 150 | 1 |
| Mốc sương | 1.000 | 1.000 | 0 | 269 | 236 → 236 | 0 |
| Khỏe | 152 | 150 | 2 | 83 | 13 → 15 | 0 |
| Tổng | 2.152 | 2.150 | 2 | 518 | 399 → 401 | 1 |

Số có cờ là số ảnh có ít nhất một cờ điều phối M1 hiện tại. Tiêu chí này khác bộ cảnh báo cũ của M3. Tất cả ảnh hậu kiểm được giữ nguyên. 2.150 ảnh thiếu bằng chứng phân loại nhiễu, 2 ảnh nghi xung ngẫu nhiên dùng cạnh 3 và α=1 tại điểm bị chọn. Không có ảnh thật áp dụng Gaussian, song phương hay dẫn hướng. Chỉ báo nhiễu và độ ổn định được tổng hợp theo lớp tại `outputs/research/m04/real_label.csv`. Khớp duy nhất là ảnh nguồn của mẫu. Trong 2.151 ca không trả hộp, 95 mặt nạ không đáng tin cậy không chạy định vị.

Bộ chọn đã giữ 518 trạng thái hậu kiểm, không phát sinh cờ rà soát mới theo quy tắc khóa. Hậu kiểm số liệu nhận thấy hai ảnh đã lọc có thêm cờ nhiễu M1. [Bảng phân tích riêng](m04/LIMITATIONS.md) bổ sung hai mã ảnh này vào danh sách 520 ảnh cần xem trước M5. Không có điểm ứng viên M2 nào bị thay trên hai ảnh.

## Bàn giao

Thời gian lô 363,243 giây, 5,924 ảnh/giây, bộ nhớ đỉnh 104,59 MiB. Xem [hiệu năng](m04/PERFORMANCE.md), [lý thuyết](m04/THEORY.md), [thuật toán](m04/ALGORITHMS.md), [ước lượng nhiễu](m04/NOISE_ANALYSIS.md), [100 câu vấn đáp](m04/VAN_DAP.md) và [hợp đồng M5](m04/INTEGRATION_GUIDE.md). Một API `modules.m04_spatial_filter.process_spatial`. Dữ liệu M5 đã sẵn sàng để đọc, chưa triển khai bất kỳ phép lọc tần số nào.
