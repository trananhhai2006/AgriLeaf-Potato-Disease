# 1. Thao tác khi bảo vệ
**Bắt đầu
Chọn ảnh mới. Giữ bộ gốc trước khi đổi biến. Thanh trượt chỉ cập nhật sau Enter hoặc Áp dụng. Đặt lại đưa Gamma về 1. Mỗi lượt nằm trong outputs/live.
**M2 • Ánh sáng và ROI
Gamma 1 → 0,65 nâng mức trung gian vì x^γ > x. Đọc 02_photo. Hạ A hoặc nâng B mở rộng khoảng đóng. Vùng màu cam có thể lẫn nền. Chọn M2 ROI.
**M3 và M4 • Chi tiết và lọc
Matching dùng PNG. CLAHE giới hạn đỉnh histogram. Kéo kernel 5 → 3, sigma 1 → 1,8 trong hai lượt riêng. Xem M4. Tỷ số phép nhân 5×5 là 2,5, thời gian đo không buộc giống.
**M5 • Phổ
D0 0,18 → 0,09 làm mượt mạnh. Đặt Butterworth rồi tăng bậc 2 → 8. Cạnh cắt dốc có thể tăng ringing. H cao = 1 − H thấp.
**M6 và M7 • Biên và nén
Hạ Canny cao 150 → 70 để thêm điểm mạnh. Amount 0 tắt nét. Kiểm tra quyết định và G trước khi nói ảnh sắc hơn. Xem verified_planes = 3, Cr và Dr.
# 2. Bằng chứng cần nhớ
**Đơn vị
µ, phương sai tổng thể và G trên [0,1]. E theo bit. PSNR theo dB với đỉnh 255. D0 theo chu kỳ/pixel. Tỷ lệ diện tích theo %. Nén tính byte gồm header, bảng mã và CRC.
**Khi gặp câu hỏi khó
Không có hộp không chứng minh lá khỏe. Mẫu khớp trên nguồn chỉ kiểm tọa độ. G tăng có thể do nhiễu. Không lấy số pixel biên thay cho độ chính xác.
**Số liệu của lô đo
30 ảnh thật, 10 mỗi lớp, 1 ca giữ nguyên khi làm nét. 0/30 khớp mẫu. Mỗi ảnh có ba mảng giải mã chính xác. Tỷ số nén trung vị 2,131. Canny có khoảng 94,8% điểm thuộc cụm từ 20 pixel, Prewitt giữ IoU cao hơn khi nhiễu.
**Cấu trúc tệp
qa_baseline.json ghi cờ. 03_cdf.csv ghi CDF và LUT. metrics.csv ghi sáu bước. metrics.json ghi tham số, PSNR, G và byte. 07_archive.bin tự giải mã từ đĩa.
**Nếu demo bị chặn
Chọn thư mục mới. Kiểm tra ảnh ít nhất 8×8, A < B và Canny thấp < cao. Chạy python main_pipeline.py --help nếu không có giao diện Tk.

# 3. Ba đối chứng tại bàn
**Định vị
Calibration → Mở mẫu → M4 Vị trí. Hộp xanh (150,192), tỷ lệ 1, ZNCC 0,98285. Đổi Early. Hộp vàng chỉ là cực đại. Cosine 0,914 cao nhưng ZNCC 0,678 thấp hơn 0,77809. Không thay ngưỡng.
**Giảm mờ
Đặt lại rồi thử cạnh 3, σ 0,7, D0 0,28 và lượng nét 0,25. Đây là F. Lô 30 ảnh giữ 55,4% biên M3, so với 26,8% mặc định. F vẫn kém ảnh chỉ thêm nhiễu về PSNR. Không khẳng định tối ưu.
**Nén
Chạy python verify_compression.py. Early dùng Huffman 91.025 byte, LZW 95.284. Mở validation/Early_lzw.bin qua decode. Ca một điểm ảnh làm Cr dưới 1 vì chi phí header.
**Tính nhanh
ABBA → 0110 → 01100000 = 96. ABABABA → A, B, AB, ABA → 65, 66, 256, 258. Dùng python verify_whitebox.py nếu cần xem lại các bước kiểm tra.
