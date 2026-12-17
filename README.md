# AgriLeaf-Potato-Disease

**Môn Xử lý ảnh · Đề tài 08 — Phát hiện vết bệnh trên lá cây nông nghiệp**

AgriLeaf tập trung vào ảnh lá khoai tây. Mục tiêu là làm nổi bật vùng nghi có vết bệnh, xác định vị trí và đường biên của vùng đó, đồng thời đánh giá chất lượng ảnh trước và sau xử lý.

Dự án đã khởi tạo cấu trúc thư mục. Theo dõi tiến độ 7 module trong [CHECKLIST.md](CHECKLIST.md).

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
