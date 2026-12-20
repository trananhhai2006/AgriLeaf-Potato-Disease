# Giới hạn và trường hợp thất bại

- Trên 47 cặp giữ riêng, IoU giảm 0,00527 và F1 biên giảm 0,01207. Lá và nền cùng sắc, bóng sát mép và lá chạm viền gây khó cho mô hình viền. Ảnh `91e3ecb524eee944` qua sàng lọc nội tại nhưng IoU giảm từ 0,9620 xuống 0,8228. Đây là lý do có danh sách hậu kiểm bổ sung.
- Trên 116 trường hợp cũ, 76 vẫn vướng ít nhất một tiêu chí cũ. Có 23 ca mới. Tổng số bất đồng lớn với tham khảo tăng từ 11 lên 14. Có 95 ảnh API không chấp nhận mẫu số. Không thay giá trị thiếu bằng 0. Mặt nạ tạm dùng được vẫn có thể sai.
- Trên 2.000 ảnh thuộc hai lớp bệnh, còn 1.948 ảnh có ứng viên so với 1.984 ở V1. Có 39 ảnh mất hoàn toàn ứng viên ban đầu và 3 ảnh xuất hiện ứng viên mới. Phần giao chiếm 69,64% số điểm cũ. Đặc biệt `1c86a5a71218fb59` mất 45.613 điểm cũ và thêm 54 điểm. Phải xem cả chồng lớp và ảnh gốc. Vùng đã mất có thể là nền hoặc tổn thương.
- Trên lá khỏe, còn 9 ảnh có ứng viên. Ảnh `5f1808c48cbe63ce` còn 89 điểm. Bộ lọc ghi nhận loại 12 dải sát vành và 38 cụm yếu trên nhóm khỏe. Chưa xác nhận chúng là gân, cuống hay bóng. Dạng kéo dài chỉ là dấu hiệu hình học. Chưa kiểm chứng riêng tác động phản sáng, nhiễu và nén JPEG. Không áp dụng bộ dò xương lá, mô hình bóng hoặc đặc trưng bổ sung chưa đủ bằng chứng.
- Hạt mạnh có thể khôi phục chấm màu lẫn nhiễu. Cửa sổ phương sai gần mép có thể chứa nền. Màu nâu yếu, vùng gần xám hoặc mô vàng đồng nhất dễ bị bỏ qua. Ảnh HSV trong thử nghiệm phân cụm tổn thương dùng mã góc thô, có gián đoạn ở mốc 0. Không dùng nhánh đó trong API.
- Giới hạn bão hòa kênh bảo vệ màu nhưng từ chối nhiều ứng viên làm tối. Chỉ 3 ảnh được chọn Gamma lớn hơn 1. Số ảnh có cờ theo chuẩn xám cũ sau hiệu chỉnh là 307, cao hơn 163 của V1. Sai lệch sáng tới trung vị và độ dốc là chỉ báo gián tiếp. Độ bão hòa màu có thể đổi đáng kể dù dịch góc nhỏ.
- Chỉ có một ảnh mỗi lần xử lý, giả định một lá chính và kích thước nghiên cứu 256×256. Chưa đánh giá độc lập trên ảnh ngoài hiện trường. Hình thái học phụ thuộc độ phân giải. Chưa thể xác nhận độ chính xác vùng bệnh, mức độ bệnh hay độ nhạy lâm sàng.

**Lesion Ground Truth Validation — PENDING HUMAN ANNOTATION.** Xem [quy trình gán nhãn](ANNOTATION_GUIDELINE.md).
