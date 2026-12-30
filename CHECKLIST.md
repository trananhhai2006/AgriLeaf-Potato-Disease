# Tiến độ AgriLeaf

**CSE456 · Nhóm 01** · [Chạy trên bản clone](README.md) · [Kết quả nhánh xám](docs/GROUP01_RESULTS.md). Các mục dưới đây ghi nhận lịch sử nghiên cứu RGB.

Đánh dấu từng module sau khi kiểm tra đầu ra theo [đề cương bài tập lớn môn Xử lý ảnh](https://drive.google.com/file/d/1syymwY2lAI--56JtrBDTkfwoUuhKSQj5/view).

- [x] **M1 · Nghiệm thu kỹ thuật đạt (PASS)**. [Biên bản](docs/MODULE_01_ACCEPTANCE.md) ghi 158 kiểm thử, 2.152 báo cáo khớp, xác minh M2 và bản kê SHA-256.
- [x] **M1 · Kiểm chứng giả lập**. [Kết quả](docs/m01/EXPERIMENTS.md) ghi F1 mờ 0,9721 trên bộ đơn cũ, độ nhạy mờ hỗn hợp 99,60% trên bộ mới. Nhiễu Gaussian thích ứng và chiếu sáng chưa đạt mục tiêu.
- [x] **M1 · Sàng lọc trực quan mù 1 người hoàn tất (`260/260`, 2026-12-29)**. [Tổng hợp](docs/HUMAN_BATCH_REVIEW_2026_12_29.md#1-m1--chất-lượng-ảnh-chấm-mù-260260) ghi `207 ok`, `53` ảnh lỗi chất lượng (`TP=53/FN=204` so với cờ lẻ; `TP=4/FP=49/FN=27/TN=180` so với `review_required`). Chưa có đối chứng đa người chấm.
- [x] **M2 · Nghiệm thu kỹ thuật đạt (PASS)**. [Biên bản](docs/MODULE_02_ACCEPTANCE.md) ghi 182 kiểm thử, 2.152 bộ đầu ra và 35 ô mã. Đã sao lưu V1, giữ một API M2.
- [x] **M2 · Đối chiếu lá**. Có 248 cặp tham khảo. Kết quả trên 47 cặp giữ riêng giảm so với V1. [Thực nghiệm](docs/m02/EXPERIMENTS.md) ghi rõ các đánh đổi.
- [x] **M2 · Sàng lọc mã ẩn 1 người hoàn tất (`150/150`, 2026-12-29); chưa có mặt nạ pixel chuyên gia**. [Tổng hợp](docs/HUMAN_BATCH_REVIEW_2026_12_29.md#2-m2--mặt-nạ-lá-và-hiện-diện-tổn-thương-mã-ẩn-150150-505050) ghi `149/150 mask_ok`, `1 mask_under` và khớp hiện diện tổn thương `145/150` (`96,7%`) với nhãn lớp PlantVillage. Không thay thế mặt nạ pixel `IoU/Dice`.
- [x] **M3 · Nghiệm thu kỹ thuật đạt (PASS)**. [Biên bản](docs/MODULE_03_ACCEPTANCE.md) của thuật toán 2.0 ghi 233 kiểm thử đạt, đọc lại đủ 2.152 bộ đầu ra, 18 ô mã chạy từ nhân mới. Bảo toàn 483 ảnh hậu kiểm M2 và 35 ảnh cần rà soát tại M3.
- [x] **M3 · Kiểm chứng giả lập đã chạy, mục tiêu nghiên cứu đạt một phần (PARTIAL)**. [3.300 biến thể từ 100 nguồn](docs/m03/EXPERIMENTS.md). Trên 825 biến thể giữ riêng, V2 đạt 19,151 dB, SSIM 0,83193 và MAE 28,146. Trung bình tốt hơn V1 và giữ nguyên. Bóng đổ, khuếch đại tín hiệu tần số cao và độ trễ còn hạn chế.
- [x] **M3 · Sàng lọc trực quan 1 người hoàn tất trên tập kế thừa (`520/520`, 2026-12-29)**. Xem [tổng hợp M3/M4](docs/HUMAN_BATCH_REVIEW_2026_12_29.md#3-m3m4--rà-soát-kế-thừa-520520-ca-review_required); chưa có nhãn chuyên gia độc lập nhiều người chấm.
- [x] **M4 · Nghiệm thu kỹ thuật đạt (PASS)**. [Biên bản](docs/MODULE_04_ACCEPTANCE.md) ghi 287 kiểm thử đạt, 21 ô mã chạy từ nhân mới, 2.152 bộ kết quả đã đọc lại và 2.152 dòng bàn giao.
- [x] **M4 · Mục tiêu nghiên cứu đạt một phần (PARTIAL)**. [Kết quả](docs/m04/EXPERIMENTS.md) trên 750 suy giảm giữ riêng cho 56 ca xấu ở nhánh thử nghiệm và 7 ở V1. Bộ chọn dự phòng có 4 ca xấu khi chạy lại. Khớp xoay đúng 720/720 cảnh cài, báo nhầm 4/30 nền tự nhiên.
- [x] **M4 · Sàng lọc trực quan 1 người hoàn tất (`520/520`, 2026-12-29)**. [Tổng hợp M3/M4](docs/HUMAN_BATCH_REVIEW_2026_12_29.md#3-m3m4--rà-soát-kế-thừa-520520-ca-review_required) ghi `327 ok_keep`, `126 noise_issue|ok_keep`, `25 mask_issue|noise_issue`, `21 mask_issue`, `19 blur_damage|mask_issue`, `2 uncertain` (`"Mất viền"`). Chưa có đối chứng đa người chấm.
- [x] **M5 · Nghiệm thu kỹ thuật đạt (PASS)**. [Biên bản](docs/MODULE_05_ACCEPTANCE.md) ghi 335 kiểm thử, 14 ô mã từ nhân mới, 8.608 tệp đọc lại và 2.152 mã duy nhất bàn giao M6.
- [x] **M5 · Nghiên cứu đạt một phần (PARTIAL)**. [Đánh giá giữ riêng](docs/m05/EXPERIMENTS.md) đạt F1 0,9582. Khoảng cách đến phương án lý tưởng là 4,243 dB, vượt mục tiêu 0,5 dB.
- [x] **M5 · Rà soát trực quan 1 người hoàn tất (`1.019/1.019`, 2026-12-29); chờ chuyên gia cho các ca nghi vấn**. Phiên chấm [M5 chấm nhanh](docs/MODULE_05_ACCEPTANCE.md#kết-quả-rà-soát-trực-quan-m5-2026-12-29) ghi `1.004 preserve` (`13` chấm riêng + `991` theo lưới), `8 visible_damage`, `5 uncertain`, `2 expert_review`, `0 suspected_periodic`; ca đỉnh phổ `9544b26c08cb0ef8` (trùng đỉnh `3fd5eead8732883e`) được chấm `preserve`. Chưa có đối chứng đa người chấm độc lập.
- [x] **M6 · Dò biên và làm nét** đã đối chiếu NumPy/OpenCV trên 36 ảnh; chưa có nhãn biên độc lập để chấm độ chính xác. [Notebook và nghiệm thu kỹ thuật](docs/MODULE_06_ACCEPTANCE.md).
- [x] **M7 · Nén PNG không mất dữ liệu** vòng giải mã khớp pixel; mẫu 36 ảnh có tỷ số RGB thô/PNG gộp 1,575 và PNG/JPG nguồn trung bình 6,908. [Notebook và nghiệm thu kỹ thuật](docs/MODULE_07_ACCEPTANCE.md).
- [x] **M6–M7 · Rà soát trực quan mẫu đại diện (`3/3` ảnh đại diện 3 lớp, 2026-12-29)**. [Kết quả](docs/MODULE_06_ACCEPTANCE.md#rà-soát-trực-quan-mẫu-đại-diện-2026-12-29) ghi `2 edge_review` (biên Canny còn lẫn nền hạt) và `1 ok_keep_sharpen_off`; **tiếp tục giữ tắt làm nét** trên ảnh thật. Chưa có nhãn biên độc lập để chấm precision/recall.

## Demo web và hướng mở rộng

Xem [hướng dẫn chạy và triển khai](README.md#demo-web) cùng [kế hoạch mở rộng](docs/WEB_ROADMAP.md).

- [x] **Demo web M1–M7**. Flask gọi `main_pipeline.py`, hỗ trợ tải ảnh, chỉnh tham số, so sánh và xuất kết quả. Bản desktop vẫn chạy bằng `live_demo.py`.
- [ ] **Đề xuất 2 · Hệ thống gán nhãn đa người đánh giá** cho M1/M2/M5 (lưu tập trung CSV/DB, tính độ đồng thuận liên người chấm thay cho `localStorage`).
