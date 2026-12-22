# Phân biệt phần dư và chi tiết bị mất

Đo trên cùng tọa độ. Với ô 5×5, độ lệch chuẩn cục bộ bằng căn bậc hai của max(0, trung bình bình phương trừ bình phương trung bình). Nếu hai trị trung bình lần lượt là 104 và 10, độ lệch chuẩn bằng 2. Tỷ số sau/trước gần 1 không loại trừ mất một tổn thương rất nhỏ. Bảng toàn vùng luôn dùng ảnh gốc trước lọc. Bảng bù xung thay các vị trí nghi xung bằng giá trị ứng viên trước khi tính tỷ số.

Đánh giá biên bằng Sobel sau trung bình 3×3. Phân vị 50 và 90 tách mức yếu và mạnh trên ảnh trước. Lấy hướng theo chu kỳ 180°, khoảng cách tới biên gần nhất và tỷ lệ biên còn trong lân cận 3×3. Khi không đủ điểm, kết quả để trống. Đây là chỉ báo hình học, không xác nhận mô bệnh.

Đối chứng bổ sung dùng năm nguồn hiệu chuẩn, Gaussian σ=15. Bảng `study/texture.csv` giữ cùng tập tọa độ cho vùng ứng viên, ngoài ứng viên trong lá, nền, mép, tối, nâu, vàng và cấu trúc sáng giống gân. Lưu độ hỗn loạn cục bộ, phương sai, năng lượng Laplace, phân bố mẫu nhị phân cục bộ và độ tương phản, đồng nhất của cặp điểm ngang lượng tử hóa 16 mức. Năng lượng phần dư 3×3 trung bình theo từng vùng khả dụng là 499,14 ở nguồn, 688,87 khi thêm nhiễu và 523,67 ở ứng viên. Các vùng giao nhau, không coi đây là số liệu trên toàn tập.

Khi lọc song phương rồi dịch sáng chung, Δab trung bình là 0,348. Lọc RGB riêng đạt 0,863, RGB liên kênh 0,861, Y đạt 0,367 và L* đạt 0,498. Chỉ đổi màu rồi đổi ngược cũng gây Δab 0,026 với YCrCb và 0,459 với LAB 8 bit. Nhánh giữ nguyên tránh cả hai phép đổi. Bảo vệ kết cấu giảm độ trộn theo độ lớn đạo hàm và khoảng cách tới biên, về 0 nếu max RGB ≤ 50. Thay xung trực tiếp là ngoại lệ, cần xác nhận trước khi xuất.
