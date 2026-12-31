---
title: AgriLeaf
emoji: 🌿
colorFrom: green
colorTo: blue
sdk: gradio
sdk_version: 6.34.0
app_file: app.py
pinned: false
short_description: Xử lý ảnh lá khoai tây qua bảy bước M1–M7
---

# AgriLeaf · Xử lý ảnh lá khoai tây

Chọn ảnh mẫu hoặc tải ảnh JPG, PNG để so sánh kết quả M1–M7 và kiểm tra dữ liệu sau giải nén.
Máy chủ xử lý ảnh trong thư mục tạm. Chỉ khi bạn bấm **Phân tích AI**, ứng dụng mới gửi ảnh đến dịch vụ nhận diện bên ngoài. Dịch vụ này có thể chuyển ảnh sang Gemini. Kết quả chỉ mang tính tham khảo.

API Gradio `/m5_sweep` so sánh 12 cấu hình lọc thông thấp trên ảnh mẫu `healthy`, `early` hoặc `late` bằng GPU. Trường `rms` đo độ thay đổi mức xám so với ảnh đầu vào.

[Mã nguồn và hướng dẫn](https://github.com/trananhhai2006/AgriLeaf-Potato-Disease) · CSE456 · Nhóm 01
