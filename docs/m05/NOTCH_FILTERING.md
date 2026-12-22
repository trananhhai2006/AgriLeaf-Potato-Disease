# Chặn cặp đỉnh chọn lọc

Với mỗi tâm c = (fy,fx), khoảng cách từng trục là min(|f−c|, 1−|f−c|) theo lưới tuần hoàn. Lấy chuẩn Euclid hai trục. Tại c và −c, nhân các hệ số 1−LPF(D, b). Gộp tâm trùng, giữ DC bằng 1 và từ chối tâm nằm trong bán kính b quanh DC. Bảo đảm đối xứng liên hợp ngay cả ở biên phổ. Ideal xử lý chung hai ô đối xứng nếu sai số làm tròn khiến chúng rơi hai phía ngưỡng.

Với Gauss ở khoảng cách b, mỗi thừa số là 0,39347. Tại tâm bằng 0. Độ rộng lớn giúp chặn phần rò phổ nhưng mất nhiều cấu trúc. Chặn tròn trên lưới tần số chuẩn hóa có thể chiếm số ô khác nhau trên hai chiều nếu ảnh chữ nhật.

## Cấu hình phát hành

Ba họ × độ rộng 0,8 / 1,5 / 2,5 ô × sáu mức trộn được so sánh trên 120 ca xác thực tuần hoàn. Chọn Gauss 2,5/cạnh ngắn, α cơ sở 1. Không có bậc Butterworth áp dụng cho Gauss. Vị trí, số cặp, mức trộn theo vùng và phương án giảm nửa thay đổi theo ảnh. Không tìm bán kính mới trên tập giữ riêng.

Đo mức suy giảm 1−Σ|F_sau|²/Σ|F_trước|² tại các ô đỉnh đại diện và năng lượng sai khác tương đối ở vùng H > 0,995 ngoài DC. Đỉnh giảm chưa bảo đảm hình thái lá còn nguyên. Kiểm tra [an toàn](SAFETY_POLICY.md) trên ảnh RGB đã lượng tử hóa.
