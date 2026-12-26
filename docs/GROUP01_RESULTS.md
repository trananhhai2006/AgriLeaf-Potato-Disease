# Kết quả thực nghiệm · CSE456 nhóm 01

## Đánh đổi giữa chi tiết và lọc nhiễu

[Thí nghiệm ban đầu](DETAIL_PRESERVATION.md) dùng 30 ảnh để khảo sát A–F. Bảng dưới dùng lô khác gồm 10 Early, 10 Late và 10 Healthy. Chọn theo lớp bằng pandas với random_state 45608 từ manifest evaluation, ngoài tập tính ngưỡng, loại mẫu đã dùng và cặp gần trùng đã biết. Kiểm SHA-256 không giao 30 ảnh trước hoặc 1.373 ảnh hiệu chuẩn. Không có mã lá để bảo đảm độc lập theo cây.

| Nhánh | G | Giữ điểm biên M3 | PSNR dB | SSIM |
|---|---:|---:|---:|---:|
| A · M3 | 0,17870 | 100% | 24,631 | 0,8439 |
| E · mặc định | 0,03536 | 26,09% | 19,576 | 0,4917 |
| F · đối chứng | 0,05575 | 53,97% | 20,885 | 0,6449 |

Nguồn là bảng means.csv, vùng all, của lượt 20261226_155442 trên máy nhóm. [Mã đo](../experiments/detail.py) tính trung bình theo ảnh. Tỷ lệ giữ biên là số điểm Canny còn trùng chia số điểm Canny trên M3. PSNR và SSIM lấy M3 sạch làm chuẩn, mỗi ảnh dùng chung nhiễu Gaussian σ 15 giữa các nhánh. F giữ nhiều biên hơn E, kể cả chi tiết nền có thể là nhiễu. Có 19 mặt nạ nghi tổn thương không rỗng, chưa được chuyên gia xác nhận. Script mặc định trỏ đến lô ban đầu và ghi đầu ra, chỉ chạy trên bản sao có dữ liệu.

[Định vị mẫu](TEMPLATE_MATCHING_ANALYSIS.md) tìm được hộp 24×24 tại (150,192) trên ảnh hiệu chuẩn. Hai lô 30 ảnh đều không có khớp vượt ngưỡng. Thiếu nhãn hiện diện mẫu nên chưa ước lượng được độ nhạy.

## Phạm vi kiểm chứng

Lượt có dữ liệu đạt 402 test, bỏ qua sáu ca vì thiếu hồ sơ M4 study, hai xung đột V1, bàn giao M4, phân tập M4 và khóa nguồn M5. Kiểm tra nhanh dùng dữ liệu tổng hợp. Bộ nén có thể nở với dữ liệu ngẫu nhiên. Xem [phép kiểm toán học](WHITEBOX_VALIDATION.md) và [ảnh hưởng tham số](TUNING_RESULTS.md).

## SHA-256 của tài sản trong gói riêng

Dùng `Get-FileHash -Algorithm SHA256` trên Windows hoặc `sha256sum` trên Linux. Không đưa các tệp này vào Git.

| Đường dẫn | git check-ignore -v | SHA-256 |
|---|---|---|
| data/golden_ref.png | /data/* | d4519ad70efc78a92a76c3cbfba5e0286df7e0d3afb34665611f450b2df7d205 |
| data/template.png | /data/* | 62266f0efef7a4e6613b270b65cb1abc5fcb0b08cbf472c4e2d739d813561579 |
| validation/historical.npy | *.npy | 11491d728ef454a799e2c947f4917c415b7677507b8614141761ab5bb573a2dc |
| validation/Early_lzw.bin | *.bin, chỉ có trong gói và cây kết quả | d56c81e8610e483eddb4c9d713478839eec1ed4f988546a1bd4f8df6a2d17785 |
