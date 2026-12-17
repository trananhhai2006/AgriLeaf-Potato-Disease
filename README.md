# AgriLeaf-Potato-Disease

**Môn Xử lý ảnh · Đề tài 08 — Phát hiện vết bệnh trên lá cây nông nghiệp**

AgriLeaf tập trung vào ảnh lá khoai tây. Mục tiêu là làm nổi bật vùng nghi có vết bệnh, xác định vị trí và đường biên của vùng đó, đồng thời đánh giá chất lượng ảnh trước và sau xử lý.

Dự án đã khởi tạo cấu trúc thư mục. Theo dõi tiến độ 7 module trong [CHECKLIST.md](CHECKLIST.md).

## Thư viện Python 3

[requirements.txt](requirements.txt) liệt kê 5 thư viện theo đề cương môn học.

- `numpy` dùng để tự cài đặt các công thức xử lý ảnh trên ma trận.
- `opencv-python` dùng để đọc, ghi ảnh và đối chiếu kết quả xử lý.
- `matplotlib` dùng để hiển thị ảnh, biểu đồ mức xám và phổ tần số.
- `scipy` hỗ trợ kiểm tra kết quả lọc và biến đổi Fourier.
- `scikit-image` hỗ trợ đối chiếu thuật toán và đánh giá chất lượng ảnh bằng PSNR.

Theo yêu cầu của môn học, mỗi module cần kiểm chứng công thức tự viết bằng NumPy trên ma trận nhỏ trước khi dùng hàm tối ưu của thư viện trên ảnh lớn.

## Cấu trúc dự án

| Thư mục | Mục đích |
| --- | --- |
| `data/raw/` | Ảnh lá khoai tây gốc |
| `modules/` | Mã nguồn của 7 module |
| `notebooks/` | Thử nghiệm và so sánh kết quả |
| `outputs/` | Ảnh và số liệu do các module tạo ra |
| `tests/` | Kiểm thử |
| `docs/` | Tài liệu kỹ thuật |
| `reports/` | Báo cáo môn học |

Git chỉ theo dõi tệp `.gitkeep` trong `data/raw/` và `outputs/`. Hãy lưu dữ liệu gốc và kết quả xử lý trên máy cục bộ.
