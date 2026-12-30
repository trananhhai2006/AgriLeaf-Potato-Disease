[![TAH · AgriLeaf · Image processing](https://raw.githubusercontent.com/trananhhai2006/trananhhai2006/main/assets/banners/AgriLeaf-Potato-Disease-v3.svg)](https://github.com/trananhhai2006)

# AgriLeaf · Xử lý ảnh lá khoai tây

**CSE456 · Nhóm 01** · [Demo web](#demo-web) · [Cloudflare](#cloudflare) · [Kiểm thử](#kiểm-thử) · [Kết quả](docs/GROUP01_RESULTS.md) · [Tiến độ](docs/CHECKLIST.md)

AgriLeaf đưa một ảnh lá khoai tây qua **7 bước xử lý ảnh số**. Bạn có thể chỉnh Gamma, khoanh vùng theo mức xám, thử bộ lọc và so sánh bản đồ biên với ảnh gốc. Bước cuối kiểm tra từng pixel sau khi giải nén ảnh, mặt nạ và đường biên.

Các nhãn Lá khỏe, Đốm vòng và Mốc sương đến từ bộ dữ liệu PlantVillage. **AgriLeaf chưa có chức năng chẩn đoán bệnh.**

## Demo web

Dùng Python 3.11 trong [môi trường ảo](docs/DEVELOPMENT.md#demo-web). Từ thư mục gốc, chạy

```bash
python -m pip install -r requirements/web.txt
python web_demo.py
```

Mở [localhost:8501](http://127.0.0.1:8501/), chọn ảnh JPG hoặc PNG tối đa 8 MB rồi thử **M2 → Ngưỡng ROI → Áp dụng tham số**. Chọn **M7** để kiểm tra kết quả giải nén. Bạn có thể dùng ảnh riêng ngay sau khi clone.

- [Cách thêm ảnh mẫu và tải kết quả](docs/DEVELOPMENT.md#demo-web)
- [Chạy bằng dòng lệnh hoặc desktop](docs/DEVELOPMENT.md#cli-và-gui) · Trên Windows có thể mở [Demo.bat](Demo.bat).
- [Khôi phục ảnh tham chiếu cho M3 và M4](docs/DEVELOPMENT.md#khôi-phục-tài-nguyên-riêng)

## Cloudflare

| Cách chia sẻ | Khi nào nên dùng |
|---|---|
| [Quick Tunnel](docs/DEVELOPMENT.md#quick-tunnel) | Demo miễn phí từ máy cá nhân. Ai có link đều truy cập được khi máy và tunnel đang chạy. |
| [Containers](docs/DEVELOPMENT.md#cloudflare-containers) | Chạy độc lập trên Workers & Pages với gói Workers Paid. |

## Mã nguồn

| Thành phần | Nơi bắt đầu |
|---|---|
| Xử lý ảnh M1–M7 | [main_pipeline.py](main_pipeline.py) · [Thuật toán](modules/) · [Cấu hình](configs/) |
| Giao diện | [Web](web_demo.py) · [HTML, CSS và JavaScript](web/) · [Desktop](live_demo.py) |
| Nghiên cứu RGB | [Hướng dẫn](docs/RESEARCH.md) · [Notebook](notebooks/) · [Thực nghiệm](experiments/) |
| Kiểm chứng | [Kiểm thử](tests/) · [Đối chiếu độc lập](validation/) · [Quy trình M1–M7](docs/DEVELOPMENT.md#đường-xử-lý-xám-m1m7) |

## Kiểm thử

```bash
python -m pip install -r requirements.txt -r requirements/tunnel.txt
python -m pytest -q -ra
```

Xem [kiểm thử chuyên sâu](docs/DEVELOPMENT.md#kiểm-thử) và [giới hạn của kết quả](docs/GROUP01_RESULTS.md). Sáu ca M4 và M5 cần hồ sơ nghiên cứu lưu riêng.
