# Đề xuất mở rộng Web cho AgriLeaf (tùy chọn demo giảng viên)

Trạng thái: **BACKLOG / CHƯA TRIỂN KHAI**. Đồ án hiện tại đã đủ công cụ chạy ngoại tuyến (`live_demo.py`, `main_pipeline.py`, HTML gallery cục bộ). Hai đề xuất dưới đây chỉ nên triển khai khi cần gửi link trực tuyến cho giảng viên hoặc gom nhãn từ nhiều thành viên.

## Đề xuất 1 · Web Demo Upload ảnh cho giảng viên

- **Mục tiêu:** Cho phép giảng viên/người chấm tự upload ảnh lá khoai tây trên trình duyệt và điều chỉnh tham số M1–M7 mà không cần cài Python/Tkinter.
- **Hướng kỹ thuật gọn nhẹ:** Dùng **Streamlit** (hoặc **Gradio**) làm lớp giao diện mỏng gọi lại API sẵn có trong `main_pipeline.py` (không sửa thuật toán gốc, không dựng fullstack React/FastAPI).
- **Tính năng tối thiểu (MVP):**
  1. Upload 1 ảnh PNG/JPEG (tối thiểu 8×8, kiểm tra dung lượng).
  2. Thanh trượt tham số chính: `gamma`, khoảng ROI `low/high`, `kernel/sigma` (M4), họ bộ lọc/`order`/`d0` (M5), ngưỡng Canny `low/high` (M6).
  3. Hiển thị đối chiếu từng bước (M1 metrics, M2 ROI, M3 histogram/CDF, M4 vị trí & PSNR, M5 phổ & ringing, M6 6 toán tử biên, M7 kích thước & `Cr`/`Dr` cùng kết quả `verified_planes`).
  4. Tải xuống `metrics.json`, `03_cdf.csv` và archive `ALF` đã kiểm chứng.
- **Tiêu chí hoàn tất:**
  - Chạy cục bộ sạch từ `requirements-web.txt` (tách riêng để không làm nặng CI).
  - Không thay đổi kết quả số học so với `main_pipeline.py`.
  - Xóa thư mục tạm sau phiên xử lý, không lưu ảnh upload lên Git.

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
