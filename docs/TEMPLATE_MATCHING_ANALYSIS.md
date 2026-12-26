# M4 · Định vị và trường hợp từ chối

Chạy `python -m validation.template_demo` để kiểm chứng M3 lịch sử. Trong GUI mở Calibration rồi chọn M4 Vị trí. Đổi sang Early để thấy từ chối. Dữ liệu trong docs/matching.csv tính cả mili giây mỗi lần gọi locate. Bộ sinh là experiments/detail.py trong kho phát triển.

Mẫu 24×24 có phương sai 4348,027 mức xám². SHA-256 của M3 lịch sử là 11491d728ef454a799e2c947f4917c415b7677507b8614141761ab5bb573a2dc. SHA-256 của JPG hiệu chuẩn là 0601ec177e86dd1bb455832ede61269d654538fb616183e67d3558a3889d7bbd. Lát cắt [192:216,150:174] của M3 lịch sử bằng mẫu từng byte. Trên JPG chạy mới, ZNCC lần lượt 0,99992 ở M1 và M2, 0,97555 sau khớp histogram và 0,98285 sau CLAHE. Vị trí vẫn chính xác. Ảnh này không tính vào 30 ảnh.

modules/m04_core/template_matching.py chọn cực đại ZNCC qua bốn tỷ lệ trước ngưỡng, ghi cosine cùng tọa độ. Hai trường peak cũ có thể là hai vị trí khác nhau. Xem candidate để đọc cặp điểm, matches để kết luận. Chỉ giữ cực đại cục bộ qua cả cosine ≥0,8 và ZNCC ≥0,7780868, khử hộp trùng. Khi từ chối vẫn lưu hộp vàng. Không có cửa sổ vừa ảnh thì không báo tọa độ. Cửa sổ phẳng có ZNCC 0. M6 chỉ dùng hộp đã xác nhận.

Dán trên nền ngẫu nhiên với seed 45607 cho 8/9 ca qua ngưỡng, 7/9 khớp tuyệt đối tọa độ và kích thước. Xoay 90° cho ZNCC 0,498, sai 7,07 px. Kích thước 44 vượt miền dò, hộp 36 px lệch 6,40 px và IoU 0,669. Tăng 30 mức hay nhân 0,65 giữ thứ tự cục bộ nếu không bão hòa, ZNCC gần 1. Thêm Gaussian σ15 còn 0,977, làm nhòe σ2 còn 0,869. Không có dương giả trên hai nền biết chắc không chứa mẫu. Ca 8×8 không đủ chỗ. Sai số là khoảng cách Euclid hai góc trên trái, IoU đo trên ứng viên kể cả khi bị loại.

Nền sáng có thể đẩy cosine lên cao dù hình dạng khác. ZNCC trừ trung bình nhưng không bất biến với xoay, biến dạng hoặc ánh xạ cục bộ. Ba ảnh minh họa đều bị loại, toàn lô có cực đại 0,73347 và 0/30 khớp. Biến thể nhòe riêng của Early lại đạt 0,78025. Không có nhãn hộp thật để chấm recall. Giữ nguyên khóa, không coi khớp mẫu là bằng chứng bệnh.
