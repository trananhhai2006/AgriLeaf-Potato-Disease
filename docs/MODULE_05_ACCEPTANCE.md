# Nghiệm thu M5 · Xử lý thích ứng miền tần số và khử nhiễu tuần hoàn

Ngày 22/12/2026 · CSE456 · [Đề cương](https://drive.google.com/file/d/1syymwY2lAI--56JtrBDTkfwoUuhKSQj5/view) · [Notebook thực hành](../notebooks/05_frequency.ipynb)

| Phạm vi | Kết luận | Căn cứ |
|---|---|---|
| Kỹ thuật | **PASS** | 335 kiểm thử đạt gồm 287 cũ và 48 mới, kiểm tra phụ thuộc đạt, 14 ô mã chạy từ nhân mới. Đọc lại 8.608 tệp, đủ 2.152 mã ảnh bàn giao. |
| Nghiên cứu | **PARTIAL** | Đạt chỉ tiêu phát hiện và phục hồi sóng giả lập. Khoảng cách 4,243 dB tới giới hạn lý tưởng vượt mục tiêu 0,5 dB. Một lần chấp nhận sai. |
| Ảnh thật | **SCREENED (1 người) · PENDING EXPERT REVIEW** | Đã rà soát đủ 1.019/1.019 ảnh hàng đợi (0 nhiễu tuần hoàn, 15 ca gắn cờ). Ca đỉnh phổ được chấm `preserve`. Chưa có đối chứng chuyên gia đa người chấm. |

## Phạm vi và kiểm chứng số

Mốc M1 `5864c38`, M2 `515b938`, M3 `ca46e7f`, M4 `2033c13240efd0f089a924979755bcbadabda322`. Bản trước M5 có thẻ `m04-complete-before-m05`. Không sửa mô-đun trước, không triển khai M6 hoặc M7.

- [Nền tảng](m05/THEORY.md) và [Fourier](m05/FOURIER_TRANSFORM.md) có tính tay, DFT trực tiếp và tách, FFT cơ số 2, FFT2, dịch tâm thuận/ngược, biên độ, pha, hoán đổi, công suất, Parseval và ảnh chữ nhật chẵn lẻ. Kiểm chứng ma trận 2×2, 4×4, 8×8, 5×7, 6×9. Trên phép đo đến 32², DFT trực tiếp sai số tương đối tối đa 1,77×10⁻¹⁵. Tái tạo từ FFT SciPy đến 1024² lệch tối đa 2,56×10⁻¹³.
- [Sáu bước và sáu bộ lọc](m05/FREQUENCY_FILTERS.md) kiểm tra đáp ứng thông thấp và cao bù nhau, giữ đầu ra cao tần có dấu. Đối chứng Gauss miền không gian, chặn dải, định hướng và nhấn nhẹ chỉ dùng nghiên cứu.
- [Gợn và đệm](m05/RINGING_ANALYSIS.md) đo 378 tổ hợp. Ở ngưỡng 0,12 trên bậc dọc, biên độ Ideal 23,020, Butterworth bậc 2 là 8,704, Gauss 0,00045 mức xám.
- [Phát hiện](m05/PERIODIC_NOISE.md), [chặn đỉnh](m05/NOTCH_FILTERING.md), [điều phối](m05/ADAPTIVE_POLICY.md) và [an toàn](m05/SAFETY_POLICY.md) dùng đỉnh lặp đồng pha, chặn Gauss theo cặp, bảo vệ màu, biên và cấu trúc. Khi không đủ căn cứ, giữ nguyên.

## Thực nghiệm giữ riêng

150 nguồn chia 70/40/40 trước khi tạo 3.750 cảnh. Chỉ chạy đủ 18 nhánh đánh giá trên 1.000 cảnh cuối. Không dùng ảnh tham chiếu phục hồi hay nhãn lớp trong quyết định. [Thiết kế, kết quả từng nhánh và lệnh tái lập](m05/EXPERIMENTS.md).

| Trên cùng 560 ca có sóng | PSNR dB | SSIM | MAE xám |
|---|---:|---:|---:|
| Giữ nguyên | 27,870 | 0,78720 | 10,603 |
| M4 chạy lại | 27,908 | 0,78761 | 10,554 |
| M5 chính thức | **34,372** | **0,88821** | **6,485** |
| Chọn hồi cứu theo PSNR | 38,615 | — | — |

- Độ chính xác dương 99,81%, độ nhạy 92,14%, F1 0,9582, tỷ lệ dương giả 0,227%, âm giả 7,86%. Sai lệch vị trí trung bình 0,268 ô trên ca phát hiện được. Không dùng các số này để mô tả bệnh.
- 472 cải thiện, 88 giữ nguyên, 0 suy giảm theo MSE trên nhóm có sóng. Trung vị PSNR 36,981 dB, P5–P95 là 17,607–51,619. Khoảng 95% theo nguồn của mức tăng PSNR so với giữ nguyên là 6,257–6,731 dB.
- Trên 472 ca được xử lý đúng nhóm, trung bình năng lượng đỉnh giảm 96,09%. Sai số năng lượng ngoài vùng đích 0,0488%. Tỷ lệ biên mạnh 0,925, kết cấu 0,933, ΔE76 2,654 và Δab 0,232 so với đầu vào suy giảm. MAE lá và vùng ứng viên trên toàn nhóm lần lượt 5,972 và 6,680.
- Giữ nguyên 40/40 đối chứng và 120/120 ca âm khó. Một ảnh thêm Gauss σ=25 bị lọc bất lợi. Bỏ lỡ 47/519 cơ hội theo mọi nhánh, gồm 40 ca có mờ, 4 ca vướng kiểm tra an toàn và 3 ca không phát hiện. [Phân tích các thất bại và điểm chưa đạt](m05/LIMITATIONS.md).

## Lô thực tế và bàn giao M6

| Nhóm | Ảnh giữ nguyên | Có đỉnh thô | Đủ bằng chứng phổ | Cờ M1 trước → sau | Cần xem |
|---|---:|---:|---:|---:|---:|
| Đốm vòng | 1.000 | 359 | 0 | 150 → 150 | 166 |
| Mốc sương | 1.000 | 179 | 0 | 236 → 236 | 269 |
| Lá khỏe | 152 | 55 | 1 | 13 → 13 | 85 |
| Tổng | **2.152** | **593** | **1** | **399 → 399** | **520** |

Không áp bộ lọc cho ảnh thật, các trường tham số lọc không áp dụng. Mọi RGB và ảnh xám khớp đầu vào. ΔE, Δab và gợn phát sinh bằng 0, tỷ lệ biên và kết cấu bằng 1, không có điểm ứng viên ngoài lá hoặc cờ M1 mới. Giữ nguyên 518 ca kế thừa và hai mâu thuẫn lịch sử. Trong 520 ca có 94 ảnh có đỉnh thô, 328 ảnh có cờ M1, mã `3fd5eead8732883e` cần kiểm tra thêm về tần số. Trong 1.632 ảnh còn lại có 499 ca phổ chưa chắc chắn. Không kết luận mọi ảnh đều sạch.

Tổng 392,003 giây, 5,49 ảnh/giây, API P50/P95/P99 là 84,52/159,88/230,68 ms, đỉnh bộ nhớ 127,93 MiB. [Phạm vi đo](m05/PERFORMANCE.md).

## Bảo toàn và khôi phục

Đã lưu mã nguồn, dữ liệu và kết quả được bảo vệ vào `source.zip` và `protected.zip` ngoài dự án trong thư mục `2033c13-before-m05`. Kiểm SHA-256 từng mục và đối chiếu lại 41.063 tệp. Có thể dùng `git worktree add --detach ../AgriLeaf-before-M5 m04-complete-before-m05` để mở mã trước thay đổi. Giải nén bản dữ liệu vào cây riêng khi cần, tránh ghi đè dự án đang dùng.

| Dấu kiểm tra | SHA-256 |
|---|---|
| Bản kê tệp bảo vệ | `88321265c3c574ac4bee337ef6c8d83e9a66bf0b07da43ffce51d3599ff0d9b3` |
| Tham số M5 chuẩn hóa | `de281156f8bf202af6a70cc7e557b619cdf309dad3451a6fb5bb3ca856f6c855` |
| Bản kê 8.608 tệp đầu ra | `1ea81cd3e017fce1eeb4a01166548ea611a14a69f433f67383be2f0cda9932f9` |
| CSV bàn giao | `5cb10693edb7f0d4d9a3e4e8105cf697037f2a382e458095028439cc9b3cee0d` |

[API và hợp đồng M6](m05/INTEGRATION_GUIDE.md) · [100 câu vấn đáp](m05/VAN_DAP.md). `outputs/m05/verification.json` tổng hợp bằng chứng cục bộ. Không đưa ảnh, đầu ra hoặc bản sao lưu vào Git.

## Rà soát trực quan ảnh thật

Lần chạy trên ZIP có 2.152 ảnh, tạo hàng đợi 1.019 ảnh: 520 ca
`review_required` và 593 ca `spectral_uncertainty` (94 ca thuộc cả hai nhóm).
Máy phát hiện một ca có tín hiệu chu kỳ nhưng không áp bộ lọc cho ảnh nào.
Đây là cờ để ưu tiên xem, không phải kết luận của người đánh giá; trạng thái
ảnh thật vẫn **PENDING HUMAN REVIEW**.

Tạo hàng đợi rà soát từ ZIP PlantVillage cục bộ, không giải nén hoặc ghi vào
ảnh nguồn:

```powershell
python -m experiments.m05.real_review
```

Mặc định công cụ đọc `..\archive.zip` và tạo
`outputs/research/m05/real_review/review_gallery.html`,
`review_queue.csv` cùng ảnh đối chiếu M4/M5, phổ và mặt nạ. Mở HTML trong
trình duyệt, xem các trường hợp `review_required` và `spectral_uncertainty`,
ghi kết quả/ghi chú rồi tải CSV để giữ lại quyết định. Nhãn lớp trong ảnh chỉ
là nhãn PlantVillage; đây không phải chẩn đoán. Hàng đợi và ảnh là đầu ra cục
bộ bị Git ignore. Trạng thái chỉ được đổi sau khi người đánh giá thực sự xem
xét và bàn giao CSV; việc sinh gallery không tự hoàn thành kiểm chứng ảnh thật.

### Kết quả rà soát trực quan M5 (2026-12-29)

Một người rà soát đã hoàn tất hàng đợi `1.019/1.019` ảnh bằng `review_fast.html`
(không trùng lặp, không bỏ trống; file CSV gốc lưu cục bộ tại
`outputs/research/m05/real_review/m05_real_image_review_completed.csv`, bị Git
ignore, SHA-256 `1ac3c0c02c4529668da0b1f1af7cfd4b70aeff9d96170a84e2ad5b58ae3c7221`):

| Kết quả (`manual_outcome`) | Số lượng | Tỷ lệ | Ghi chú |
|---|---:|---:|---|
| `preserve` (không thấy nhiễu tuần hoàn) | **1.004** | 98,53% | `13` chấm riêng + `991` xác nhận theo lưới |
| `visible_damage` (hỏng chi tiết/sáng/mờ) | **8** | 0,79% | `25f3b225f4fdefc5`, `a89ffb71cce1b2a9`, `0b06c79812620cde`, `175048b111484d69`, `382cc82f297dd4ed`, `4188b2b7cfbd3c0e`, `54bac3fa7c11c976`, `c3cc977860c65d4d` |
| `uncertain` (không xác định) | **5** | 0,49% | `1127c702c60cb46c`, `0d3d41acdda8c9a2`, `869004ec6f6957d3`, `9881c923014d6e30`, `9b10e8e466cd4440` |
| `expert_review` (cần chuyên gia) | **2** | 0,20% | `d149c36e466df242`, `4efb3b0773a6270c` |
| `suspected_periodic` (nghi nhiễu tuần hoàn) | **0** | 0,00% | Không ghi nhận sọc/nhiễu tuần hoàn nhân tạo |

- Ca duy nhất bị máy gắn cờ `periodic_noise_detected=True` trong gói ZIP
  (`9544b26c08cb0ef8`, `Potato___healthy`, cùng đỉnh phổ
  `[0.01563, -0.06341]` với `3fd5eead8732883e`) được người rà soát chấm
  **`preserve`**, phù hợp với quyết định giữ nguyên `identity` của M5.
- **Phạm vi và giới hạn:** Kết quả này hoàn tất bước sàng lọc trực quan nhiễu
  tuần hoàn của 1 người (theo lưới ở phần lớn ảnh). Nó **không** thay thế
  đánh giá chuyên gia độc lập nhiều người chấm cho `2` ca `expert_review`,
  `5` ca `uncertain`, hoặc nhãn tổn thương/chất lượng của M1–M4 và M6.
