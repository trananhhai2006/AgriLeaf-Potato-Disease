# Tiến độ AgriLeaf

Đánh dấu từng module sau khi kiểm tra đầu ra theo [đề cương bài tập lớn môn Xử lý ảnh](https://drive.google.com/file/d/1syymwY2lAI--56JtrBDTkfwoUuhKSQj5/view).

- [x] **M1 · Nghiệm thu kỹ thuật đạt (PASS)**. [Biên bản](docs/MODULE_01_ACCEPTANCE.md) ghi 158 kiểm thử, 2.152 báo cáo khớp, xác minh M2 và bản kê SHA-256.
- [x] **M1 · Kiểm chứng giả lập**. [Kết quả](docs/m01/EXPERIMENTS.md) ghi F1 mờ 0,9721 trên bộ đơn cũ, độ nhạy mờ hỗn hợp 99,60% trên bộ mới. Nhiễu Gaussian thích ứng và chiếu sáng chưa đạt mục tiêu.
- [ ] **M1 · Kiểm chứng thực tế đang chờ người đánh giá (PENDING HUMAN REVIEW)**. Chưa có phiếu hoàn thành trong [260 ảnh](docs/m01/ANNOTATION_GUIDELINE.md). 116 mặt nạ cần kiểm tra.
- [x] **M2 · Nghiệm thu kỹ thuật đạt (PASS)**. [Biên bản](docs/MODULE_02_ACCEPTANCE.md) ghi 182 kiểm thử, 2.152 bộ đầu ra và 35 ô mã. Đã sao lưu V1, giữ một API M2.
- [x] **M2 · Đối chiếu lá**. Có 248 cặp tham khảo. Kết quả trên 47 cặp giữ riêng giảm so với V1. [Thực nghiệm](docs/m02/EXPERIMENTS.md) ghi rõ các đánh đổi.
- [ ] **M2 · Kiểm chứng tổn thương chờ người gán nhãn (PENDING HUMAN ANNOTATION)**. [150 ảnh mã ẩn](docs/m02/ANNOTATION_GUIDELINE.md), chưa có mặt nạ độc lập.
- [ ] **M3–M7** chưa triển khai. Đã có [hợp đồng dữ liệu cho M3](docs/m02/INTEGRATION_GUIDE.md).
