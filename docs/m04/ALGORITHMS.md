# Bộ điều phối lọc không gian M4

## Quyết định 2.0

Bộ chọn dưới đây giữ ngưỡng V1. Bản phát hành bổ sung [quyền phủ quyết](SAFETY_POLICY.md) và [kiểm tra kết cấu](TEXTURE_PRESERVATION.md). Tín hiệu DCT vùng phẳng là phép đo bổ sung, không tự ra lệnh lọc. Đối chứng dẫn hướng nhẹ và song phương mạnh trong `safety.route` không được gọi trong API. Phần định vị xoay chỉ hoạt động khi chọn `research`. Các mô tả và số liệu bên dưới giải thích nền tảng V1.

Một điểm vào `process_spatial`. Ảnh RGB 8 bit và hai mặt nạ bool cùng kích thước đi cùng báo cáo M3 đã khóa. M1 đánh giá ảnh đang xét. Nếu có tín hiệu nhiễu, gọi chế độ nghiên cứu. Khóa xử lý nếu có hậu kiểm, mặt nạ không tin cậy hoặc M1 báo mờ. Khi thiếu bằng chứng, sao chép nguyên ảnh và dùng lại kết quả chất lượng. Tối đa hai ứng viên, dừng khi ứng viên đầu tiên đạt mọi kiểm tra.

## Nhánh xử lý

- Xung cực trị dùng trung vị chuyển mạch từng kênh tại điểm đã phát hiện. Cạnh 5 khi tỷ lệ cực trị vượt 7%, còn lại 3. Nếu ứng viên đầu không đạt, thử cạnh 3 và trộn 75%. Xung ngẫu nhiên xét thêm điểm cô lập. Với hỗn hợp, thay điểm cực trị trước khi xử lý thành phần liên tục.
- Nghi Gaussian dùng cạnh 3, 5, 7 theo hai mốc độ lệch 14 và 29. Bộ lọc song phương kết hợp khoảng cách không gian d và chênh lệch mức xám t theo trọng số exp(−½[(d/s)²+(t/c)²]) trên đĩa, chia cho tổng trọng số. s=2 và c=max(12,2σ). Thử lọc dẫn hướng khi không đạt.
- Lọc dẫn hướng xấp xỉ đầu ra bằng aG+b với ảnh dẫn G, ảnh đầu vào P. a=cov(G,P)/(var(G)+ε), b=mean(P)−a·mean(G). Trung bình các hệ số trước khi tái tạo, ε=max(25,σ²). Tự dẫn có thể giữ nhiễu trên vùng giàu kết cấu.
- Trộn theo độ sáng với α tối đa 0,5 khi σ dưới 12, còn lại 1. Dịch đồng thời ba kênh với giới hạn theo cực trị RGB. Giảm α theo độ lớn Sobel, khoảng cách tới ứng viên và viền lá trong khoảng 5 điểm. Mức lớn nhất của RGB từ 50 về thấp hơn cho α=0 trên nhánh này. Quy tắc không áp dụng cho bước thay xung.

## Kiểm tra an toàn

Yêu cầu giảm ít nhất 8% chỉ báo tương ứng. Nhánh hỗn hợp còn phải giảm tỷ lệ cực trị. Tỷ số biên mạnh trong [0,70, 1,20], biên lá và biên ứng viên từ 0,70, kết cấu từ 0,56, biên màu từ 0,65. Δab trung bình vùng lá tối đa 2, mức tăng tỷ lệ kênh bão hòa tối đa 0,004, sai lệch viền lá trung bình tối đa 14. Không cho đổi điểm ứng viên tối ngoài vị trí nghi xung. Không có vùng đo thì ghi null. Các ngưỡng kỹ thuật được đặt trước khi mở tập giữ riêng, chưa được chuyên gia xác nhận.

Các điểm bị thay xung được đồng nhất trước khi đánh giá kết cấu để tránh phạt xung lớn. Việc này có thể che mất chi tiết bị thay nhầm. Bảng `changed_pixels.csv` tính lại không loại bất kỳ điểm nào. Bảng `inspection_queue.csv` bổ sung trường hợp M1 mâu thuẫn sau lọc và trường hợp đã thay khi loại nhiễu chưa chắc chắn. Không thay cấu hình hay quyết định gốc.

## Nhánh nghiên cứu

Trung vị thích ứng mở cửa sổ khi trung vị chưa nằm giữa hai cực trị. Trung vị có trọng số thêm hai phiếu cho tâm. Wiener cục bộ co sai lệch quanh trung bình theo max(0, 1−σ²/v), với v là phương sai cục bộ. Trung bình phi cục bộ (NLM) dùng độ gần nhau của mảng 3×3 trong vùng tìm kiếm 11×11. Các bộ lọc này được giữ để đo, tránh chi phí hoặc làm phẳng chi tiết khi dùng đại trà. Xem [kết quả từng nhánh](EXPERIMENTS.md).
