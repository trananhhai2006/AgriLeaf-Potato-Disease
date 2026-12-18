# Tiến độ AgriLeaf

Đánh dấu từng module sau khi kiểm tra đầu ra theo [đề cương bài tập lớn môn Xử lý ảnh](https://drive.google.com/file/d/1syymwY2lAI--56JtrBDTkfwoUuhKSQj5/view).

- [x] **1. Chẩn đoán chất lượng** — Đã kiểm tra 2.152 bộ `01_gray.npy`, `qa_baseline.json`, `histogram.png`, đối chiếu bốn chỉ số và chạy đạt 17 kiểm thử. Xem [biên bản nghiệm thu M1](docs/MODULE_01_ACCEPTANCE.md).
- [ ] **2. Hiệu chỉnh quang học & ROI** — Kiểm tra ảnh hiệu chỉnh `02_photo.npy` và mặt nạ vùng quan tâm `02_roi_mask.png`.
- [ ] **3. Xử lý Histogram** — So sánh các phương pháp chuẩn hóa độ sáng và kiểm tra `03_norm_local.npy`.
- [ ] **4. Lọc không gian & Định vị** — Kiểm tra ảnh giảm nhiễu `04_spatial_clean.npy` và tọa độ vùng khớp mẫu `(x, y)`.
- [ ] **5. Lọc miền tần số** — Đối chiếu phổ `spectrum.png` và ảnh sau lọc `05_freq_clean.npy`.
- [ ] **6. Làm nét & Dò biên** — So sánh độ sắc nét trước và sau xử lý, kiểm tra `06_sharpened.npy` và `06_edges.png`.
- [ ] **7. Nén không mất mát** — Giải nén `07_archive.bin` và kiểm tra từng mảng khôi phục có trùng khớp hoàn toàn với đầu vào.
