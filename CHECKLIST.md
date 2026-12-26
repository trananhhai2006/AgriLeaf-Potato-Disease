# Tiến độ AgriLeaf

**CSE456 · Nhóm 01** · [Chạy trên bản clone](README.md) · [Kết quả nhánh xám](docs/GROUP01_RESULTS.md). Các mục dưới đây ghi nhận lịch sử nghiên cứu RGB.

Đánh dấu từng module sau khi kiểm tra đầu ra theo [đề cương bài tập lớn môn Xử lý ảnh](https://drive.google.com/file/d/1syymwY2lAI--56JtrBDTkfwoUuhKSQj5/view).

- [x] **M1 · Nghiệm thu kỹ thuật đạt (PASS)**. [Biên bản](docs/MODULE_01_ACCEPTANCE.md) ghi 158 kiểm thử, 2.152 báo cáo khớp, xác minh M2 và bản kê SHA-256.
- [x] **M1 · Kiểm chứng giả lập**. [Kết quả](docs/m01/EXPERIMENTS.md) ghi F1 mờ 0,9721 trên bộ đơn cũ, độ nhạy mờ hỗn hợp 99,60% trên bộ mới. Nhiễu Gaussian thích ứng và chiếu sáng chưa đạt mục tiêu.
- [ ] **M1 · Kiểm chứng thực tế đang chờ người đánh giá (PENDING HUMAN REVIEW)**. Chưa có phiếu hoàn thành trong [260 ảnh](docs/m01/ANNOTATION_GUIDELINE.md). 116 mặt nạ cần kiểm tra.
- [x] **M2 · Nghiệm thu kỹ thuật đạt (PASS)**. [Biên bản](docs/MODULE_02_ACCEPTANCE.md) ghi 182 kiểm thử, 2.152 bộ đầu ra và 35 ô mã. Đã sao lưu V1, giữ một API M2.
- [x] **M2 · Đối chiếu lá**. Có 248 cặp tham khảo. Kết quả trên 47 cặp giữ riêng giảm so với V1. [Thực nghiệm](docs/m02/EXPERIMENTS.md) ghi rõ các đánh đổi.
- [ ] **M2 · Kiểm chứng tổn thương chờ người gán nhãn (PENDING HUMAN ANNOTATION)**. [150 ảnh mã ẩn](docs/m02/ANNOTATION_GUIDELINE.md), chưa có mặt nạ độc lập.
- [x] **M3 · Nghiệm thu kỹ thuật đạt (PASS)**. [Biên bản](docs/MODULE_03_ACCEPTANCE.md) của thuật toán 2.0 ghi 233 kiểm thử đạt, đọc lại đủ 2.152 bộ đầu ra, 18 ô mã chạy từ nhân mới. Bảo toàn 483 ảnh hậu kiểm M2 và 35 ảnh cần rà soát tại M3.
- [x] **M3 · Kiểm chứng giả lập đã chạy, mục tiêu nghiên cứu đạt một phần (PARTIAL)**. [3.300 biến thể từ 100 nguồn](docs/m03/EXPERIMENTS.md). Trên 825 biến thể giữ riêng, V2 đạt 19,151 dB, SSIM 0,83193 và MAE 28,146. Trung bình tốt hơn V1 và giữ nguyên. Bóng đổ, khuếch đại tín hiệu tần số cao và độ trễ còn hạn chế.
- [ ] **M3 · Kiểm chứng thực tế chờ người đánh giá (PENDING HUMAN REVIEW)**. [Giới hạn](docs/m03/LIMITATIONS.md) ghi 518 ca cần rà soát. Chưa có nhãn chuyên gia độc lập.
- [x] **M4 · Nghiệm thu kỹ thuật đạt (PASS)**. [Biên bản](docs/MODULE_04_ACCEPTANCE.md) ghi 287 kiểm thử đạt, 21 ô mã chạy từ nhân mới, 2.152 bộ kết quả đã đọc lại và 2.152 dòng bàn giao.
- [x] **M4 · Mục tiêu nghiên cứu đạt một phần (PARTIAL)**. [Kết quả](docs/m04/EXPERIMENTS.md) trên 750 suy giảm giữ riêng cho 56 ca xấu ở nhánh thử nghiệm và 7 ở V1. Bộ chọn dự phòng có 4 ca xấu khi chạy lại. Khớp xoay đúng 720/720 cảnh cài, báo nhầm 4/30 nền tự nhiên.
- [ ] **M4 · Kiểm chứng thực tế chờ người đánh giá (PENDING HUMAN REVIEW)**. [518 ca kế thừa và hai ca mâu thuẫn lịch sử](docs/m04/LIMITATIONS.md).
- [x] **M5 · Nghiệm thu kỹ thuật đạt (PASS)**. [Biên bản](docs/MODULE_05_ACCEPTANCE.md) ghi 335 kiểm thử, 14 ô mã từ nhân mới, 8.608 tệp đọc lại và 2.152 mã duy nhất bàn giao M6.
- [x] **M5 · Nghiên cứu đạt một phần (PARTIAL)**. [Đánh giá giữ riêng](docs/m05/EXPERIMENTS.md) đạt F1 0,9582. Khoảng cách đến phương án lý tưởng là 4,243 dB, vượt mục tiêu 0,5 dB.
- [ ] **M5 · Kiểm chứng thực tế chờ người đánh giá (PENDING HUMAN REVIEW)**. Giữ đủ [520 trường hợp](docs/m05/LIMITATIONS.md); dùng [gallery cục bộ](docs/MODULE_05_ACCEPTANCE.md#rà-soát-trực-quan-ảnh-thật) để rà soát ảnh và xuất phiếu.
- [x] **M6 · Dò biên và làm nét** đã đối chiếu NumPy/OpenCV trên 36 ảnh; chưa có nhãn biên độc lập để chấm độ chính xác. [Notebook và nghiệm thu kỹ thuật](docs/MODULE_06_ACCEPTANCE.md).
- [x] **M7 · Nén PNG không mất dữ liệu** vòng giải mã khớp pixel; mẫu 36 ảnh có tỷ số RGB thô/PNG gộp 1,575 và PNG/JPG nguồn trung bình 6,908. [Notebook và nghiệm thu kỹ thuật](docs/MODULE_07_ACCEPTANCE.md).
- [ ] **M6–M7 · Rà soát thực tế** cần xem trực quan ảnh đầu ra và xác nhận trước khi làm nét ảnh thật; không có nhãn biên độc lập.
