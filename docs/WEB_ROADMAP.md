# AgriLeaf trên web

Đã hoàn thành [demo web](../README.md#demo-web) và [triển khai trên Hugging Face Spaces](DEVELOPMENT.md#hugging-face-spaces). Công cụ gán nhãn nhiều người vẫn là đề xuất.

## 1 · Demo xử lý ảnh M1–M7

Giảng viên có thể tải ảnh từ trình duyệt, thay đổi tham số, đối chiếu từng bước và xuất ảnh, bảng số liệu cùng tệp ALF2. [Máy chủ Flask](../web_demo.py) gọi lại pipeline của CLI. Bản desktop và các notebook nghiên cứu vẫn hoạt động độc lập.

[Bộ kiểm thử web](../tests/test_web_demo.py) kiểm tra đầu vào, dọn tệp tạm và đối chiếu từng ảnh đầu ra với CLI. Khi so sánh ảnh lớn, hãy dùng cùng kích thước đầu vào vì web thu nhỏ cạnh dài xuống tối đa 1.024 px.

## Đề xuất 2 · Công cụ gán nhãn đa người đánh giá (M1 / M2 / M5)

- **Mục tiêu:** Thay thế luồng `localStorage` + tải CSV thủ công khi nhiều thành viên cùng tham gia rà soát ảnh thật, giảm sai lệch chủ quan từ một người chấm.
- **Hướng kỹ thuật:**
  - Backend nhỏ (SQLite/CSV có khóa ghi nguyên tử theo mẫu `experiments/m01/review.py`, kiểm tra SHA-256 phiên bản tránh ghi đè chéo).
  - Giao diện duyệt theo hàng đợi ưu tiên (`review_required` + `spectral_uncertainty`, sau đó mở rộng sang 260 ảnh M1 và 150 ảnh M2 mã ẩn).
  - Lưu trường `reviewer_id` (ẩn danh), `timestamp`, `outcome`, `confidence`, `notes` tách biệt khỏi nhãn lớp PlantVillage để chấm mù.
- **Báo cáo tổng hợp tự động:**
  - Tỷ lệ hoàn thành theo người chấm.
  - Ma trận nhầm lẫn và độ đồng thuận liên người chấm (Cohen's κ / Fleiss' κ cho nhãn phân loại M1/M5; IoU/Dice cho mặt nạ M2).
  - Danh sách ca bất đồng để họp đối chiếu lại.
- **Tiêu chí hoàn tất:**
  - Không đẩy ảnh gốc/CSV kết quả thô có thông tin cá nhân lên Git (giữ trong `outputs/` hoặc kho riêng được ignore).
  - Có kiểm thử unit cho khóa chống ghi đè và xuất báo cáo đồng thuận.
