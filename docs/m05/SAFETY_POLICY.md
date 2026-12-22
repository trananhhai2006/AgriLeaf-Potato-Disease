# Kiểm tra an toàn hai chiều

| Bước | Điều kiện và xử trí |
|---|---|
| 1 · Hợp đồng | Ảnh RGB uint8, kích thước tối thiểu 8×8, hai mặt nạ bool đồng cỡ, ứng viên trong lá, khớp phiên bản và mã băm cấu hình M4. Lỗi dữ liệu dừng bằng ngoại lệ. Mặt nạ rỗng, phủ kín hoặc dưới 10% không dùng để lọc. |
| 2 · Bằng chứng | [Bộ dò](PERIODIC_NOISE.md) kiểm tra nền phổ, cặp liên hợp và sự lặp theo không gian. Không chấp nhận chỉ vì có năng lượng cao tần. |
| 3 · Tái tạo | Kiểm tra phần ảo, miền RGB, suy giảm năng lượng đỉnh ≥30% và sai số năng lượng ngoài mục tiêu ≤4%. |
| 4 · Cấu trúc | Tỷ lệ biên mạnh, yếu, đường lá và mép ứng viên ≥0,63 khi đo được. Tỷ lệ kết cấu lá và ứng viên ≥0,58. |
| 5 · Màu | ΔE76 ≤8, Δab ≤2,5, đổi sắc độ ≤4°, đổi bão hòa ≤17 mức, tỷ lệ kênh chạm biên tăng ≤0,004. |
| 6 · Gợn | Vượt và hụt so với cực trị lân cận 5×5 ≤28 mức. Phần dư cao tần của thay đổi tại biên mặt nạ ≤8 và ở dải mép ảnh rộng 5 điểm ≤9. |
| 7 · Nhất quán | Đối chiếu cờ M1 trước và sau trên cùng ảnh quy chiếu, mặt nạ, trạng thái tin cậy, phiên bản, cấu hình và chế độ. Từ chối khi thêm cờ hoặc thêm yêu cầu rà soát. |
| 8 · Kết luận | Ghi ứng viên, lý do và cảnh báo. Giữ nguyên nếu không qua. Không tự gỡ hậu kiểm. |

Ngưỡng là giới hạn vận hành được chọn giữa hai bộ trên 106 ca có đỉnh trong 120 ca xác thực. Trước đối chiếu M1, bộ hiện tại cho qua 96 ca, bộ chặt hơn 64. Chấm bằng dấu của cải thiện MSE cộng dấu cải thiện SSIM, trừ hai khi MSE tăng, nhân chỉ báo chấp nhận. Không diễn giải thành xác suất.

Đo độ lớn chênh sáng bằng đạo hàm cục bộ trên cùng vùng xác định trước. Biên mạnh từ phân vị 90, yếu từ 50 tới dưới 90. Tỷ lệ dùng (trung bình sau + 1)/(trung bình trước + 1). Kết cấu dùng độ lệch chuẩn cục bộ 5×5. Sắc độ tính trên vòng tròn khi cả hai độ bão hòa >20. ΔE76 là chuẩn Euclid trong Lab, Δab bỏ thành phần L. Đo thêm nâu, vàng, tối trên mặt nạ tham khảo. Các phép đo quầng là chỉ báo thay đổi cục bộ, khác phép đo bậc đã biết.

## Chấp nhận và từ chối

Trong 560 ca có sóng, 472/472 lần chấp nhận làm giảm MSE. So với nhánh trộn có lợi, chính sách bỏ 44/516 ca (8,53%). So với mọi ứng viên có lợi, bỏ 47/519 (9,06%). Trên toàn bộ 1.000 ca, 1/473 lần chấp nhận làm tăng MSE (0,21%), tương ứng 1/960 suy giảm có thêm biến đổi (0,104%). Cả 40 đối chứng nguyên trạng và 120 ca âm khó được giữ nguyên. Trường hợp bị chặn có thể có lợi theo MSE nhưng chưa được chứng minh an toàn cho cấu trúc thật.
