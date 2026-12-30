# Nghiệm thu M3 · Xử lý biểu đồ và chuẩn hóa ảnh thích ứng

Ngày 21/12/2026. Chọn **thuật toán 2.0** cho [API chính thức](../modules/m03_histogram.py). Một [cấu hình](../configs/m03_histogram.json) và một [notebook](../notebooks/03_histogram.ipynb). Mốc đối chứng [1da590a](https://github.com/trananhhai2006/AgriLeaf-Potato-Disease/tree/1da590a) được giữ tại thẻ `m03-v1-before-optimization`. M1 2.1 và M2 2.0 không đổi.

| Hạng mục | Kết luận | Bằng chứng |
|---|---|---|
| Nghiệm thu kỹ thuật | **PASS** | 233 kiểm thử, 2.152/2.152 bộ đầu ra hợp lệ, 18 ô mã chạy từ nhân mới |
| Phục hồi giả lập | **Đạt ba mục tiêu trung bình** | Trên 825 biến thể cùng nguồn, V2 vượt giữ nguyên và V1 về MAE, PSNR, SSIM |
| Mục tiêu nghiên cứu | **PARTIAL** | Bóng đổ còn bất lợi, cải thiện ánh sáng không đều rất nhỏ, một số chỉ báo nhiễu và độ trễ tăng |
| Kiểm chứng thực tế | **PENDING HUMAN REVIEW** | 518 ảnh giữ nguyên và chờ người đánh giá. Chưa xác nhận chất lượng ngoài hiện trường hoặc độ chính xác tổn thương |

## Quyết định và đối chứng

Giữ công thức đếm, xác suất, tích lũy, hai quy ước cân bằng, khớp phân bố, cửa sổ, cân bằng thích ứng có và không giới hạn, cắt và rải phần dư, nội suy song tuyến tính, bảng tra, mặt nạ và tính tay 4×4, 8×8. Giữ ảnh vàng `e026e107e041cfa5`. Bổ sung khớp mềm 19 mốc với trung vị 32 nguồn, điều chỉnh mức pha, dịch trung vị theo vùng, kiểm hệ số Haar và bảo vệ tối. Chỉ nhận khi thỏa lợi ích, điều kiện an toàn và đánh giá lại của M1. Không dùng tên lớp hoặc ảnh sạch khi ra quyết định. Không lọc nhiễu trong M3.

Dùng 100 ảnh từ PlantVillage, tách theo nguồn 50 hiệu chuẩn, 25 xác thực và 25 giữ riêng. Mỗi nguồn tạo 33 biến thể. Mã V1 lấy từ Git và chạy trên cùng dữ liệu. Tất cả 52.800 kết quả của 16 nhánh đều có khóa biến thể duy nhất. Xác nhận lại 825 quyết định xác thực của cấu hình đã chọn. Kiểm lại 18 trường hợp theo tập và phương pháp qua API công khai. Độ lệch SSIM tối đa so với thư viện là 1,39 × 10⁻⁷. Mười nguồn giả lập trước đây được loại khỏi 100 nguồn mới.

| 825 biến thể giữ riêng | MAE ↓ | PSNR (dB) ↑ | SSIM ↑ | PSNR tăng / giảm / ngang |
|---|---:|---:|---:|---:|
| Giữ nguyên |28,257|19,025|0,83104|0 / 0 / 825|
| V1 |28,275|19,086|0,83113|62 / 41 / 722|
| **V2** |**28,146**|**19,151**|**0,83193**|120 / 39 / 666|

Mức tăng trung bình so với V1 nhỏ nhưng cùng hướng trên ba chỉ số. Khoảng tin cậy 95% theo nguồn của chênh PSNR là +0,014 tới +0,121 dB. MAE so với giữ nguyên vẫn có khoảng chứa 0. Khớp cố định V1 đạt 19,981 dB nhưng làm giảm PSNR trên 204 ca. V2 được dùng để giới hạn rủi ro từng ảnh, vẫn còn ca giảm 5,164 dB. Xem [thiết kế, tái lập và kết quả từng nhánh](m03/EXPERIMENTS.md) và [các ca bất lợi](m03/LIMITATIONS.md).

## Chạy lô và hậu kiểm

| Nhóm | N | Giữ | Khớp | Theo vùng | CLAHE lá | CLAHE toàn ảnh | Cân bằng | Có ứng viên bị bác | Rà soát | Cờ M1 cũ trước → sau |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Đốm vòng |1.000|718|192|83|6|0|1|208|166|96 → 67|
| Mốc sương |1.000|676|178|37|102|1|6|146|269|203 → 169|
| Khỏe |152|139|7|0|6|0|0|9|83|8 → 7|
| **Tổng** |**2.152**|**1.533**|**377**|**120**|**114**|**1**|**7**|**363**|**518**|**307 → 243**|

- Tổng cộng 619 ảnh hiệu chỉnh. Hệ số danh nghĩa 0 / 0,15 / 0,35 / 0,50 / 0,65 lần lượt có 1.533 / 378 / 116 / 125 / 0 ảnh. Cả 377 lượt khớp dùng `median_32`. Trong 1.533 ảnh giữ nguyên, 996 không có nhu cầu, 518 chờ rà soát và 19 không có ứng viên đạt. Có thể bác một ứng viên rồi nhận ứng viên khác.
- V1 giữ 1.611, khớp 532, CLAHE toàn ảnh 6 và CLAHE lá 3. Cờ theo ngưỡng M1 cũ còn 250 ảnh ở V1 và 243 ở V2. Theo bộ điều phối M1 hiện hành, trước xử lý có 462 ảnh có cờ, sau V1 còn 406 và sau V2 còn 399. Trong 432 ảnh thật giữ riêng, V2 giữ 315, khớp 78, CLAHE lá 19, theo vùng 20, cờ cũ 58 → 45.
- Cả 483 mã kế thừa M2 và 35 mã phát sinh tại M3 đều giữ chính xác RGB M2. Trong nhóm kế thừa có 95 mặt nạ thiếu tin cậy, 14 bất đồng tham khảo và 119 ca mất toàn bộ ứng viên so với M2 cũ, gồm 39 ca thuộc hai lớp bệnh. Các nhóm giao nhau.
- Trên toàn lô, trung bình độ sáng 0,502451 → 0,503098, phương sai 0,029562 → 0,029636, lượng tin 7,210428 → 7,209687 bit và độ lớn đạo hàm 0,098871 → 0,099643. Chỉ số tăng hoặc giảm riêng lẻ không kết luận ảnh tốt hơn.
- Trên 619 ảnh đổi, ΔE76 trung bình 1,919, Δab 0,163, tỷ lệ cắt kênh trong lá 0,561% → 0,499%, tỷ số biên mạnh 1,045 và biên ứng viên 1,038. Tỷ số tần số cao 1,066, Haar 1,063 và độ lệch tuyệt đối trung vị 1,082. Ước lượng DCT tăng 0,338 → 0,534. Chỉ báo chiếu sáng M1 giảm 0,314 → 0,313. Tất cả 157.340 điểm ứng viên tối được đo đều giữ nguyên. [Phân tích trên cùng 538 ảnh thay đổi ở cả hai bản](m03/LIMITATIONS.md) cho thấy đánh đổi giữa giữ màu và tần số cao.
- Chạy lại M2 trên bản sao của 32 ảnh thay đổi và 4 đối chứng. Trên 32 ảnh, giao trên hợp trung bình của lá 0,9989, vùng ứng viên 0,9307, đường biên 0,9462, thay đổi diện tích nghi bệnh +0,0051 điểm phần trăm. Mẫu theo thứ tự mã, chỉ đánh giá độ ổn định. Không dùng làm nhãn bệnh.

## Kiểm tra kỹ thuật và lưu trữ

- Python 3.11.18 trong `agrileaf`. Kiểm thử ban đầu 219/219 và cuối 233/233. `pip check` không phát hiện xung đột. Chạy 18 ô mã bằng `tests/run_notebooks.py m03`, kiểm thứ tự và lỗi bên trong điều khiển. Bản lưu Git không nhúng dữ liệu đầu ra.
- [Bộ kiểm tra](../tests/verify_m03.py) đọc lại 6.456 tệp bắt buộc, kiểm từng mã, kiểu, mặt nạ, dựng lại ảnh và bốn chỉ số trước/sau. Không thiếu tệp, sai số lớn nhất của bốn chỉ số bằng 0, không có điểm ứng viên ngoài lá. Kết quả tổng tại `outputs/m03/verification.json`.
- SHA-256 tham số chuẩn hóa là `d8e11522c08ddabbdbb983040b9a2f437240b44736c30bd62f54e2b02a933bd8`. SHA-256 ảnh vàng là `d4519ad70efc78a92a76c3cbfba5e0286df7e0d3afb34665611f450b2df7d205`.
- Bản sao ngoài kho gồm mã nguồn, kết quả V1 và danh sách SHA-256. Đã đọc kiểm tra tệp nén, giữ V1 tại `outputs/research/m03/v1/` và đối chiếu khớp 56.905 tệp bảo vệ. Mã băm danh sách là `1a6f39dcba80cb5bc2a6e3eb643bc8506a991fc592e1765aa1e314a1382cde65`. Lượt đọc kiểm tra chạy song song với một phần thực nghiệm. Không đưa dữ liệu và kết quả lô vào Git.
- [Hiệu năng](m03/PERFORMANCE.md) của lô có tải đồng thời là 661,31 giây, 3,254 ảnh/giây, đỉnh 134,48 MiB. So ghép cặp 24 ảnh, trung vị API 175,80 → 186,89 ms, phân vị 95 là 349,84 → 414,16 ms.

## Bàn giao

[Hướng dẫn tích hợp](m03/INTEGRATION_GUIDE.md) mô tả `process_histogram`, hai chế độ, ba tệp từng ảnh và `outputs/m03/m04_handoff.csv` có 2.152 dòng. M4 cần đọc cả cờ rà soát và bất định trước khi thử lọc. Không triển khai M4–M7. Xem thêm [lý thuyết](m03/THEORY.md), [thuật toán](m03/ALGORITHMS.md), [chọn tham chiếu](m03/REFERENCE_SELECTION.md) và [110 câu vấn đáp](m03/VAN_DAP.md).
