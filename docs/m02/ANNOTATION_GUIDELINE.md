# Gán nhãn vùng tổn thương độc lập

Bộ khởi đầu có 150 ảnh gốc, gồm 48 ảnh đốm vòng, 79 ảnh mốc sương và 23 ảnh khỏe theo nhãn cấp ảnh. Lấy mẫu có chủ đích theo kích thước vùng, cảnh báo sáng, chiếu sáng, bất đồng, hình học và các lớp. Đây là bộ rà soát khó, không đại diện cho tỷ lệ bệnh trong thực tế.

1. Điều phối viên giữ riêng `outputs/research/m02/annotation_manifest.csv` và toàn bộ bảng dự đoán. Chỉ chuyển thư mục `blind/` và phiếu trống `annotation_status.csv` cho người chấm. Tên tệp chỉ chứa mã. Không mở bảng ảnh kỹ thuật `review_*.jpg` trước khi chấm.
2. Dùng ảnh gốc đúng chiều 256×256. Phóng to để quan sát, vẽ trên lưới gốc. Lưu PNG một kênh 8 bit theo mã, không đổi cỡ, không làm mềm đường biên. Tách thư mục từng người chấm.
3. Quy ước 0 cho nền kể cả bóng rơi bên ngoài lá, 1 cho mô lá nhìn khỏe bao gồm gân và cuống còn nguyên, 2 cho mô tổn thương thấy rõ, 3 cho vùng không chắc chắn. Bóng, cháy sáng, mép cuộn, vết xước và màu tự nhiên không đủ để ép nhãn 2. Giữ cả tổn thương sát mép và chấm nhỏ có bằng chứng. Nếu khó phân biệt dùng 3.
4. Điền mã người chấm, đường dẫn mặt nạ, độ tin cậy thấp/vừa/cao và ghi chú. Tệp trống thể hiện chưa chấm. Kiểm tra tập mã, miền giá trị, hình học và điểm không chắc chắn. Nếu có thể, chấm độc lập hai lần và để người thứ ba phân xử khác biệt trước khi mở dự đoán.
5. Đóng băng nhãn và danh sách đánh giá theo nguồn. Bỏ mã 3 khỏi cả tử lẫn mẫu. Chỉ khi đó mới tính giao trên hợp, Dice, độ chính xác dương, độ nhạy, F1 điểm ảnh và sai số tỷ lệ diện tích. Ghi riêng ảnh cả hai mặt nạ rỗng và ảnh không có mẫu số hợp lệ. Nếu có chỉnh từ gợi ý máy, ghi nguồn và không dùng làm nhãn độc lập.

Tại nghiệm thu chưa có phiếu hoàn tất. Mã nguồn không tự tạo mặt nạ chuyên gia. Không đưa nhận dạng cá nhân hoặc kết quả chấm lên Git.
