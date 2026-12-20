# M2 · Quy tắc xử lý đã khóa

[Tham số](../../configs/m02_processing.json) có SHA-256 trên nội dung chuẩn hóa. Mã nguồn và cấu hình phải đi cùng phiên bản. API không nhận nhãn lớp. Định danh chỉ xuất hiện trong báo cáo.

## Lá

1. Lấy trung vị hai trục sắc Lab trong vành rộng 1/32 chiều ngắn. Tính khoảng cách màu, làm trơn Gauss 5×5 với σ=1 và đưa tuyến tính về 8 bit để tính Otsu. Đổi ngưỡng về miền gốc. Cắt ở nền cộng 0,7 lần phần chênh dương tới Otsu.
2. Mở, đóng bằng chữ thập 3×3. Chọn thành phần lớn nhất và lấp lỗ. Ghi diện tích, độ thay đổi khi dịch ngưỡng ±2 và thay đổi độ nét khi co, giãn hoặc dịch phải hai điểm. Không tạo nền đen ở đường bao để đo độ nét.
3. Từ chối mẫu số nếu không có lá, dưới 10%, kín khung, không đo được độ nhạy, độ nhạy vượt 0,0247402 hoặc chênh ngưỡng vượt 0,0995941 diện tích khung. Khi thử lại G−B > 10 với elip 5×5, yêu cầu bất đồng với mặt nạ đầu ≤ 0,0536194 khung và vượt qua cùng kiểm tra. Không ép diện tích về khoảng đích. Ngưỡng bất đồng kế thừa phân vị 95 của M1, dùng cho hai bộ dò là giả định cần kiểm chứng.
4. Ảnh tham khảo chỉ dùng đánh giá và lựa chọn trên hiệu chuẩn. API không truy cập chúng.

## Hiệu chỉnh

M1 thích ứng sàng lọc toàn khung. Tính kỳ vọng sáng qua mười bảng tra Gamma trên cả khung và trong lá. Giữ ảnh khi mặt nạ không ổn định hoặc sáng trong lá thuộc [0,331891, 0,581295]. Ngoài dải, chọn sai lệch trong lá nhỏ nhất trong các ứng viên giảm cả hai sai lệch so với Gamma 1. Đích trong lá 0,442654, toàn ảnh 0,503927. Áp dụng một số mũ cho Y toàn ảnh để không tạo đường nối ở mép. Giữ hai kênh màu YCrCb. Số mũ 1 trả bản sao, tránh mất mát chuyển màu.

M1 nghiên cứu đối chiếu đề xuất và gốc trên cùng mặt nạ. Chạy lại khi cần rà soát, nghi mờ, nhiễu hoặc chọn chế độ nghiên cứu. Khi chỉ sàng lọc, số đo M1 trong lá có thể trống. Yêu cầu cả hai sai lệch thực giảm, không thêm cờ điều phối, giữ biên và độ dốc, hạn chế sai màu, thay đổi đường bao và nhiễu. Không dùng điểm tổng hợp. Ngưỡng trên là phân vị 95, ngưỡng dưới là phân vị 5 từ ứng viên hiệu chuẩn. Riêng mức tăng bão hòa kênh bị chặn thêm ở 0,005, một giới hạn an toàn đặt trước khi mở tập giữ lại. Chỉ kiểm tra đầy đủ ứng viên xếp đầu. Từ chối thì giữ nguyên, không tìm tiếp.

Đo Sobel trong lõi co 3×3, biên mạnh từ phân vị 90 của ảnh gốc. Dùng trị tuyệt đối Laplacian trên vùng ít dốc dưới phân vị 25 làm chỉ báo nhiễu. Cộng 1 cho tử và mẫu khi lấy tỷ số. Không đo trực tiếp chất lượng gân lá. Độ dịch sắc dùng các điểm có độ bão hòa từ 20 ở cả hai ảnh.

## Ứng viên

Cắt dải [33,78] trên ảnh xám sau hiệu chỉnh cho bài thực hành. Tách biệt với mặt nạ nghi tổn thương trên màu gốc. Màu ấm yêu cầu H ≤ 25 (đơn vị 2 độ), S ≥ max(35, phân vị 10 trong lá), V ≥ 30. Kiểm tra thêm a ≥ 127 và b ≥ 135 hoặc phương sai 7×7 trên trung vị lá. Nhánh tối cần L dưới trung vị, a ≥ 130, b ≥ 132, S ≥ 20 và phương sai cao. Hợp các nhánh trong lá. Mô tối trung tính không tự động là vết.

Mở và đóng elip 3×3. Phục hồi hạt a ≥ 136, b ≥ 135, V ≥ 30 trong tập hạt gốc. Loại vùng yếu dưới 9 điểm, dải sát mép sâu tối đa 3 điểm và bán kính dưới 3, dải có tỷ số trục từ 4 và bán kính dưới 4, hoặc đám dưới 16 điểm mỏng hơn bán kính 2,2. Miễn loại khi có ít nhất ba điểm mạnh, chiếm tối thiểu một nửa vùng và bán kính từ 1,4. Trục tính từ trị riêng mômen trung tâm. Giao lại với lá. Các ngưỡng hình học là giả định cho ảnh 256×256, chưa có chuẩn điểm ảnh xác nhận.

Kết cấu bổ sung gồm mẫu nhị phân, độ dốc và lượng tin cục bộ dùng cho so sánh phân cụm. Chỉ phương sai tham gia quy tắc kết cấu chính. Các phép tính chập với nhân cố định có chi phí tuyến tính theo số điểm. K-means (phân cụm theo tâm) dùng tối đa 20 lượt trên tối đa 2.048 điểm, hạt giống 45602, rồi gán toàn ảnh theo tâm gần nhất. Tâm đầu ngẫu nhiên, các tâm sau xa nhất, giữ tâm cụm rỗng, dừng khi dịch dưới 0,0001. Chi phí tỷ lệ với số cụm và chiều đặc trưng.
