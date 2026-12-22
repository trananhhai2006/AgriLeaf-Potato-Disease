# Chính sách xử lý thích ứng

Bản phát hành có một điểm vào `process_frequency`. Các ứng viên thông thấp, thông cao, chặn dải và nhấn cao tần chỉ phục vụ so sánh. [Chi tiết thực nghiệm](EXPERIMENTS.md).

## Luồng quyết định

1. Ghép hồ sơ theo mã ảnh. M4 để trống trường nhiễu tuần hoàn. `insufficient_evidence` cho phép đo tiếp, `review` ngăn thay đổi.
2. Tính một phổ phức từ ảnh xám M1 và một phổ phân tích có cửa sổ. Đặt cờ bất định khi có đỉnh thô nhưng không đủ bằng chứng, hoặc có bằng chứng mà không thể xử lý.
3. Dùng M1 thích ứng để kiểm tra đầu vào. Nếu có cặp đỉnh hoặc chọn chế độ nghiên cứu, dùng M1 nghiên cứu. Ảnh bị cảnh báo mờ, mặt nạ không đủ tin cậy hoặc có hậu kiểm được giữ nguyên.
4. Tạo một mặt nạ chặn Gauss cho tất cả cặp đủ điều kiện. Tính ảnh đích một lần. Thử trộn cơ sở 1 rồi 0,5 khi cần. Nếu ngay mức mạnh đã không giảm đỉnh đủ, dừng sớm.
5. Đo kết quả RGB sau làm tròn. Chỉ ứng viên qua kiểm tra định lượng mới gọi M1 lần nữa. Dừng ở ứng viên hợp lệ đầu tiên. Khi không có ứng viên được chọn, sao chép RGB đầu vào, ánh xạ xám bằng M1.

## Bảo vệ vùng quan sát

Không nhân mặt nạ lá nhị phân trước FFT. Khoảng cách đến ứng viên điều chỉnh hệ số từ 0,8 lên 1 trong 6 điểm. Khoảng cách tới ranh giới lá điều chỉnh thêm từ 0,85 đến 1. Kênh sáng nhất V cho hệ số clip((V−20)/50, 0,3, 1). Nhân ba hệ số với mức trộn cơ sở. Dịch sáng làm tròn gần nhất, giới hạn trong [−min RGB, 255−max RGB] rồi cộng chung. Điểm tối vẫn có thể thay đổi. Mặt nạ và tỷ lệ ước lượng M2 không bị sửa.

Đối chứng D₀ = clip(r95 + 0,08 − min(σ/180, 0,1), 0,08, 0,35) dùng bán kính chứa 95% năng lượng ngoài DC và σ vùng phẳng M4. Trên nhóm tuần hoàn, thông thấp thích ứng tăng MSE 78,39% số ca. Không dùng để quyết định chỉ vì nền cao tần lớn.

## Bảo toàn màu

Thử bổ sung trên 10 nguồn hiệu chuẩn, dùng tần số cài đã biết để tách riêng ảnh hưởng không gian màu. Với sóng chung, MAE RGB so với nguồn lần lượt là 0,620 khi dịch chung, 0,626 khi lọc riêng RGB, 0,627 với YCrCb, 1,043 với Lab và 1,195 khi bảo vệ vùng. Sai khác sắc độ Δab so với ảnh có sọc giảm từ 0,443 xuống 0,364 khi bảo vệ vùng. Chuyển đi và về không lọc gây MAE 0,406 với Lab và 0,012 với YCrCb. Bản giữ nguyên tránh chuyển đổi. Với sọc chỉ kênh đỏ, lọc riêng RGB cho 0,520 so với 4,894 ở nhánh bảo vệ. Đây là thí nghiệm thăm dò sau khóa, không dùng thay chính sách.
