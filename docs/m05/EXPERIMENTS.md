# Tái lập nghiên cứu M5

## Phân nhóm trước khi sinh nhiễu

Danh sách `outputs/research/m05/sources.csv` cố định 150 mã ảnh và 150 SHA-256 khác nhau cho cả RGB gốc và RGB M4. Kế thừa phân nhóm M2 theo nguồn, bỏ hai đầu mỗi cặp gần trùng đã ghi nhận, các nguồn giả lập M1, M3, hai đợt M4 và các ảnh hiệu chuẩn, tham chiếu M3 đã biết. Không lấy ảnh hậu kiểm. Bản xám, bản phân đoạn không được lấy mẫu độc lập. 110 nguồn từng tham gia hiệu chuẩn M1 và 70 nguồn từng tham gia M2. Đây là đánh giá nội bộ trên PlantVillage.

| Tập | Đốm vòng | Mốc sương | Khỏe | Biến thể |
|---|---:|---:|---:|---:|
| Hiệu chuẩn | 31 | 31 | 8 | 1.750 |
| Xác thực | 20 | 20 | 0 | 1.000 |
| Giữ riêng | 19 | 18 | 3 | 1.000 |

Mỗi nguồn có 25 cảnh. Hạt giống là 16 ký tự đầu SHA-256 của chuỗi `45605/mã_ảnh/chỉ_số_cảnh` đọc theo hệ 16. [Danh mục và thứ tự](../../experiments/m05/scenes.py) quy định biên độ 2–18, pha ngẫu nhiên, dấu hướng, tần số theo ô trên 256², sóng đơn, kép, lệch lưới, trôi và năm phối hợp. Với ca phối hợp, thêm sóng trước rồi thêm nhiễu Gauss, xung, nén JPEG, làm mờ hoặc thay chiếu sáng. Ca âm gồm ảnh giữ nguyên, Gauss σ 2/10/25, xung 3% hai loại, nén, mờ, lát nền lặp, biên mạnh và tăng tương phản gân. Ảnh trước khi biến đổi là mốc phục hồi, có thể còn khuyết tật.

Trong 42 phương án dò ở hiệu chuẩn, xét 10 phương án đứng đầu theo F1 và số dương giả, chọn bằng tập xác thực. Bộ được chọn có TP/FP/FN/TN lần lượt 898/1/82/769 và 511/0/49/440. Precision = TP/(TP+FP), recall = TP/(TP+FN), F1 là trung bình điều hòa. FPR = FP/(FP+TN), FNR = FN/(FN+TP). Nhãn dương là có cài sóng, không dùng nhãn bệnh.

Thử bảy D₀ trên 160 ca xác thực, so ba họ chặn đỉnh trên 120 ca có sóng với α thuộc {0, 0,1, 0,25, 0,5, 0,75, 1}. Xếp hạng trung bình MAE, MSE, −SSIM, tỷ lệ có hại và thời gian xây ứng viên với trọng số tương ứng 1/1/1/2/0,1. Ưu tiên tránh làm hại, tốc độ chỉ ảnh hưởng nhỏ. Gauss 2,5 ô trộn 1 đạt MAE 5,594 và SSIM 0,90865 trước cổng an toàn. Khóa cấu hình, nguồn và ngưỡng trước khi mở tập giữ riêng. Không điều chỉnh sau đó. Sửa lỗi số học ở đúng bán kính Ideal đã được kiểm tra riêng trên 1.360 cấu hình ảnh và bán kính, không ô liên quan nào cách ngưỡng dưới 10⁻¹⁰ ô.

## So sánh và tách đóng góp

Cùng 560 biến thể giữ riêng có sóng. MAE là trung bình trị tuyệt đối chênh xám, MSE là trung bình bình phương, RMSE là căn MSE. PSNR = 10 log₁₀(255²/MSE), bằng +∞ nếu MSE bằng 0. SSIM đo độ sáng, tương phản và cấu trúc theo cùng hàm M3. Chấm trên toàn ảnh, có thêm MAE lá và ứng viên. Tách riêng ảnh đối chứng khi tổng hợp PSNR.

| Nhánh | PSNR dB | SSIM | MAE | % tăng MSE |
|---|---:|---:|---:|---:|
| Giữ nguyên | 27,870 | 0,78720 | 10,603 | 0 |
| M4 chạy lại | 27,908 | 0,78761 | 10,554 | 0,54 |
| Thông thấp Ideal, 0,18 | 22,140 | 0,49743 | 15,546 | 90,54 |
| Thông thấp Gaussian, 0,18 | 23,346 | 0,60712 | 13,510 | 85,89 |
| Thông thấp Butterworth 2, 0,18 | 23,016 | 0,57601 | 13,902 | 87,32 |
| Thông thấp thích ứng | 25,380 | 0,73755 | 11,609 | 78,39 |
| Chặn đỉnh thô đầu tiên | 36,288 | 0,89729 | 5,934 | 2,68 |
| Chặn cả dải | 30,999 | 0,88285 | 7,120 | 12,68 |
| Chặn Ideal 1,5 ô | 37,179 | 0,90452 | 5,612 | 0 |
| Chặn Gauss 1,5 ô | 37,697 | 0,90776 | 5,435 | 0 |
| Chặn Butterworth 2, 1,5 ô | 37,795 | 0,90643 | 5,481 | 0 |
| Chặn Gauss đã chọn, đầu ra xám | 37,036 | 0,91121 | 5,377 | 0 |
| Thêm bảo vệ vùng | 34,882 | 0,90398 | 5,682 | 0 |
| Thêm giới hạn màu và trộn | 34,883 | 0,90399 | 5,680 | 0 |
| Kiểm tra gợn khi đã tạo ứng viên | 34,623 | 0,89362 | 6,488 | 0 |
| Chỉ thử mức đầu với đủ cổng | 34,175 | 0,87944 | 6,951 | 0 |
| M5 phát hành | 34,372 | 0,88821 | 6,485 | 0 |

Nhánh màu và trộn trùng khi α=1. Nhánh gợn riêng chỉ loại ứng viên có kết quả đo gợn xấu, chưa áp dụng mọi điều kiện chặn trước. Các nhánh xám không phải ứng viên RGB đã nghiệm thu. Không kết luận mỗi tầng đều có lợi. Nhánh bảo vệ đánh đổi PSNR, thử mức nhẹ phục hồi 0,197 dB so với chỉ thử mức đầu.

Tính trung bình theo từng nguồn rồi lấy mẫu lại 2.000 lần trên 40 nguồn. Chênh lệch M5 so với giữ nguyên có khoảng 95% là +6,257 đến +6,731 dB, +0,0927 đến +0,1100 SSIM và −4,201 đến −4,018 MAE. Trung vị PSNR đạt 36,981 dB, độ lệch chuẩn 10,361, phân vị 5 và 95 là 17,607 và 51,619. Trên 960 cảnh có biến đổi kể cả không tuần hoàn, M5 đạt 29,963 dB / 0,83274 / 8,642 so với 26,170 / 0,77382 / 11,045 khi giữ nguyên. Xem [những trường hợp bất lợi](LIMITATIONS.md).

## Chạy lại bằng Python 3.11

Cần ảnh gốc, đầu ra và hồ sơ nghiên cứu M1–M4 đã nghiệm thu. Chạy từ thư mục gốc trong môi trường agrileaf trên cây đầu ra M5 mới, giữ nguyên mọi bản nghiệm thu có sẵn. Thư mục sao lưu phải mới, ngoài dự án. Đặt biến PowerShell `$B` thành đường dẫn đó trước khi chạy.

```powershell
python -m experiments.m05.protect $B
python -m experiments.m05.data
python -m experiments.m05.bench
python -m experiments.m05.detect
python -m experiments.m05.select
python -m experiments.m05.gates
python -m experiments.m05.select lock
python -m experiments.m05.evaluate
python -m experiments.m05.results
python -m experiments.m05.run
python tests/verify_m05.py
python -m experiments.m05.extras
python tests/run_notebooks.py m05
python -m pytest -q
python -m pip check
python -m experiments.m05.protect $B --check
python -m experiments.m05.finish $B
```

Lệnh khóa dừng khi tham số khác bản phát hành. Lệnh chạy lô từ chối ghi lên cây `processing` đã tồn tại. `outputs/m05` chứa kết quả, `outputs/research/m05` chứa nguồn, điểm từng nhánh, khoảng tin cậy, dấu băm và sổ đã chạy. Xem `by_case.csv`, `by_label.csv`, `held_source_evaluation.csv` theo loại, nhãn và nguồn. Thời gian đo có thể khác trên máy khác.
