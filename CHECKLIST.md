# Tiến độ AgriLeaf

Đánh dấu từng module sau khi kiểm tra đầu ra theo [đề cương bài tập lớn môn Xử lý ảnh](https://drive.google.com/file/d/1syymwY2lAI--56JtrBDTkfwoUuhKSQj5/view).

- [x] **1. Chẩn đoán chất lượng** — Đã kiểm tra 2.152 bộ `01_gray.npy`, `qa_baseline.json`, `histogram.png`, đối chiếu bốn chỉ số và chạy đạt 17 kiểm thử. Xem [biên bản nghiệm thu M1](docs/MODULE_01_ACCEPTANCE.md).
  - [x] **M1 V2 · Kỹ thuật** — [Nghiệm thu](docs/MODULE_01_V2_ACCEPTANCE.md) 2.152 ảnh, 8.608 JSON, 410 bộ bản đồ, 113 kiểm thử và ba sổ từ nhân mới. Bảo toàn dữ liệu gốc và đầu ra V1 theo SHA-256.
  - [x] **M1 V2 · Giả lập** — [So sánh hai phiên bản](docs/M01_V1_V2_COMPARISON.md) trên 4.608 biến thể, phân tích 104 ca nghi mờ, ảnh hưởng mặt nạ, ngưỡng và loại bỏ thành phần.
  - [ ] **M1 V2 · Ảnh thật** — Chờ chấm 260 ảnh theo [hướng dẫn rà soát độc lập](docs/M01_ANNOTATION_GUIDELINE.md). Chưa xác nhận độ chính xác thực tế.
  - [x] **M1 V2.1 · Kỹ thuật** — [Nghiệm thu](docs/MODULE_01_V21_ACCEPTANCE.md) 2.152 ảnh, 152 kiểm thử, 4 sổ, ba chế độ và đối chiếu 35.016 tệp SHA-256.
  - [x] **M1 V2.1 · Thực nghiệm** — [So sánh](docs/M01_V1_V2_V21_COMPARISON.md) 4.608 biến thể V2 và 6.624 biến thể mới. Đã ghi [các mục tiêu chưa đạt](docs/M01_V21_LIMITATIONS.md) và [hồ sơ chuyển M2 V2](docs/M01_V21_M02_HANDOFF.md).
  - [ ] **M1 V2.1 · Ảnh thật** — Chờ người đánh giá 260 ảnh theo phiếu mù V2. Chưa xác nhận dấu mờ tự nhiên, nhiễu nhẹ và bão hòa.
- [x] **2. Hiệu chỉnh quang học & ROI** — Đã kiểm tra 2.152 bộ gồm ảnh hiệu chỉnh, ROI xám, mặt nạ lá, vùng nghi bệnh, ảnh chồng lớp và chỉ số. 59 kiểm thử M1–M2 đạt. Xem [biên bản nghiệm thu M2](docs/MODULE_02_ACCEPTANCE.md) và các hạn chế của mặt nạ.
- [ ] **3. Xử lý Histogram** — So sánh các phương pháp chuẩn hóa độ sáng và kiểm tra `03_norm_local.npy`.
- [ ] **4. Lọc không gian & Định vị** — Kiểm tra ảnh giảm nhiễu `04_spatial_clean.npy` và tọa độ vùng khớp mẫu `(x, y)`.
- [ ] **5. Lọc miền tần số** — Đối chiếu phổ `spectrum.png` và ảnh sau lọc `05_freq_clean.npy`.
- [ ] **6. Làm nét & Dò biên** — So sánh độ sắc nét trước và sau xử lý, kiểm tra `06_sharpened.npy` và `06_edges.png`.
- [ ] **7. Nén không mất mát** — Giải nén `07_archive.bin` và kiểm tra từng mảng khôi phục có trùng khớp hoàn toàn với đầu vào.
