# Chính sách an toàn M4 2.0

Quyết định phát hành dùng `guarded`, bộ chọn cũ có quyền phủ quyết bổ sung. Cấu hình và ngưỡng giữ nguyên sau khi mở tập giữ riêng. Bộ chọn thử nghiệm `route` chỉ phục vụ đối chứng. Điểm số học là chỉ báo, chưa hiệu chuẩn thành xác suất.

1. Xác minh kiểu RGB uint8, kích thước, mặt nạ bool, quan hệ bao chứa, mã M3 và khóa. Sai hợp đồng gây ngoại lệ. Mặt nạ yếu, hậu kiểm hoặc mờ chặn xử lý.
2. Dùng ngưỡng cũ chọn nhóm nhiễu. Đọc chéo DCT vùng phẳng, Haar và đồng thuận ba kênh. Bất đồng ghi `noise_uncertainty`. Cờ chẩn đoán mới không tự kích hoạt lọc.
3. Bộ chọn thử tối đa hai phương án. So chỉ báo trước và sau, yêu cầu giảm ít nhất 8% theo khóa cũ. Xung cần được xác nhận trên cùng điểm, kể cả kích thước cụm cực trị gốc. Nếu một điểm sửa không đủ bằng chứng thì từ chối cả ứng viên.
4. Kiểm tra biên mạnh, đường bao và kết cấu trên vùng đã bù xung. Ghi thêm kết quả toàn vùng cùng độ liên tục, hướng, dịch chuyển và phần biên yếu còn lại. Các phép đo bổ sung không tự tạo ngưỡng mới.
5. Kiểm tra thay đổi màu, cắt ngưỡng kênh và quầng biên theo cấu hình. Dịch sáng được chặn theo biên độ chung của RGB.
6. M1 nghiên cứu đo hai ảnh với cùng mặt nạ, cấu hình, chế độ và tọa độ. Cờ điều phối mới hoặc yêu cầu rà soát mới phủ quyết. Cờ thô mới ghi riêng. Việc vượt ngưỡng không tự chứng minh tổn hại vật lý.
7. Trả ảnh được chấp thuận hoặc bản sao chính xác. Lưu lý do, ứng viên, cờ cũ, mới, đã hết và chưa đo. Khi ảnh giữ nguyên, báo cáo đầu ra là báo cáo trước. Chênh lệch ứng viên nằm tại `candidate_evaluations`. Không xóa yêu cầu hậu kiểm.

Nhánh thử nghiệm dùng bộ dẫn hướng hoặc song phương và có thể thử nửa cường độ. Kết quả giữ riêng không ủng hộ dùng nhánh này để thay bộ chọn cũ. Phương án phát hành chấp nhận bỏ lỡ nhiều ca, đặc biệt ảnh có xung dày. Xem [thực nghiệm](EXPERIMENTS.md).
