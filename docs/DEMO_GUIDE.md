# AgriLeaf · Hướng dẫn trình diễn

Thực hành bảy bước từ đo chất lượng đến lưu xám, ROI và biên không mất mát. Dùng CPU và Python 3.11. Sau khi cài đủ thư viện, có thể trình diễn ngoại tuyến.

## Chạy trên Windows PowerShell

Tại thư mục chứa main_pipeline.py sau khi giải nén, với Python 3.11 có Tcl/Tk.

```powershell
py -3.11 -m venv .venv
$p = ".\.venv\Scripts\python.exe"
& $p -m pip install -r requirements.txt
& $p -m pip check
& $p main_pipeline.py --help
& $p live_demo.py
```

Có thể bấm đúp Demo.bat. Script chọn .audit311, rồi .venv, rồi py -3.11. Không sửa ExecutionPolicy. Tại kho phát triển đã chuẩn bị, dùng .audit311 và chọn một ảnh từ data/raw. Thư mục chứa bốn JPG tên ngắn nằm trong bản ZIP.

1. Chọn ảnh. Bên trái là RGB, bên phải là kết quả. Chọn M2 Gamma, giảm Gamma, bấm Enter hoặc Áp dụng. GUI bắt đầu ở Gamma 1 để đối chiếu, CLI bỏ cờ thì dùng ngưỡng M1.
2. Chọn M2 ROI, chỉnh A < B. Chọn M4 khi đổi kích thước hoặc sigma. Chọn M5 và đặt họ butterworth trước khi đổi bậc để thấy tác động ở đầu ra chính.
3. Chọn M6 Canny. Đổi ngưỡng rồi xem biên. Dòng µ, G luôn so M1 với M6, kể cả khi đang xem bước khác. Nếu gặp upstream_review, xem Thử Laplace để phân biệt ảnh thử với kết quả giữ nguyên.
4. Mỗi lần áp dụng tạo outputs/live theo thời điểm. Nút Lưu ảnh đang xem yêu cầu tên mới. Đặt lại trả tham số mặc định giao diện và chạy lại. Thay đổi thanh trượt chỉ có hiệu lực sau khi áp dụng.

## Lệnh thử riêng trong thư mục đã giải nén

```powershell
$p = ".\.venv\Scripts\python.exe"
$run = Get-Date -Format yyyyMMdd_HHmmss_fff
& $p main_pipeline.py --input "data/raw/Early.jpg" --output "outputs/$run-1" --gamma 1 --seed 45607
& $p main_pipeline.py --input "data/raw/Early.jpg" --output "outputs/$run-2" --gamma 0.65 --low 33 --high 120 --kernel 3 --sigma 0.8 --family butterworth --order 4 --d0 0.14 --amount 0.3 --canny-low 30 --canny-high 100 --seed 45607
Get-Content "outputs/$run-2/metrics.json" -Encoding UTF8
```

Thay tên JPG bằng đường dẫn ảnh lạ. Dùng thư mục đầu ra mới. CLI yêu cầu tối thiểu 8×8 và bỏ alpha khi lấy RGB. Đối chiếu thêm 03_cdf.csv, metrics.csv và 07_archive.bin. verified_planes bằng 3 chỉ được ghi sau khi tiến trình khác giải mã và đối chiếu kích thước, kiểu và pixel.

## Bảng điều chỉnh

| Biến | Tăng | Giảm | Cơ sở | Rủi ro | Thử một biến |
|---|---|---|---|---|---|
| Gamma | Tối | Sáng | x^γ trên (0,1) | Dồn mức | 1 → 0,65 |
| A, --low | Thu ROI | Nới ROI | Y ≥ A | Bỏ vùng tối | 33 → 5 |
| B, --high | Nới ROI | Thu ROI | Y ≤ B | Chọn nền | 78 → 130 |
| Kernel | Rộng hơn | Hẹp hơn | k×k | Mờ gân, tăng chi phí | 5 → 3 |
| Sigma | Mượt | Sắc hơn | exp(−r²/2σ²) | Sigma quá lớn gần trung bình | 1 → 1,8 |
| D0 | Giữ chi tiết | Mượt | D/D0 giảm khi D0 tăng | Mất gân hoặc giữ nhiễu | 0,18 → 0,09 |
| Order | Cắt dốc | Cắt mềm | (D/D0)^(2n) | Gợn | 2 → 8 |
| Amount | Nét mạnh | Giảm, 0 tắt | Y − aΔY/4 | Quá biên | 0,5 → 0 |
| Canny thấp | Bớt biên yếu | Nối thêm biên | Hysteresis | Vụn hoặc đứt | 50 → 10 |
| Canny cao | Ít điểm mạnh | Nhiều điểm mạnh | Ngưỡng hạt | Nhạy nhiễu | 150 → 70 |
| Family | Không có thứ tự | Chọn họ | H lý tưởng, Gaussian, Butterworth | Gợn khác nhau | gaussian → butterworth |
| Seed | Mẫu nhiễu khác | Mẫu nhiễu khác | Bộ sinh giả ngẫu nhiên | So khác nhiễu | 607 → 42 trong CLI |

CLI dùng dấu chấm thập phân. A, B trong 0…255. Canny thấp < cao, tối đa 2040. Kernel lẻ 3…15, sigma 0,1…20, D0 từ 0,000001 đến 0,5 chu kỳ/pixel, order nguyên 1…32. Đổi A hoặc B chỉ tác động nhánh ROI. Seed chỉ dùng cho thử nhiễu.

## Archive và các nhánh

ALF2 chứa header big-endian 26 byte, gồm 4 byte magic, H và W mỗi trường 4 byte, dtype 1 là uint8, codec 0 Huffman hoặc 1 LZW, rồi 3 độ dài uint32 theo byte. Xám, ROI, biên theo hàng và cuối cùng CRC32 bốn byte của toàn phần trước. ALF1 cũ không có CRC. Huffman lưu số ký hiệu uint16, cặp byte và tần số uint32, phá hòa bằng ký hiệu nhỏ nhất, bit cao trước. LZW mã 16 bit, đóng băng ở 65536. RLE gồm AGRLE phiên bản 1, độ dài 8 byte và cặp đếm, giá trị từng byte. Giá trị Cr là tổng byte thô chia kích thước ALF2, Dr = 1 − 1/Cr.

Ảnh âm, log, stretch, equalization, AHE, nhiễu, cao tần và Laplace thử là đối chứng. Đường chính dùng LUT Gamma, matching PNG, CLAHE, Gaussian không gian, thông thấp được chọn, làm nét có điều kiện rồi nén. Bằng chứng thực nghiệm không xác lập độ chính xác bệnh học.

## Kiểm chứng tại chỗ

Trong PowerShell dùng môi trường vừa cài.

```powershell
& $p verify_whitebox.py
& $p verify_compression.py
& $p -m validation.template_demo
```

Xem outputs/whitebox/results.csv, outputs/compression/benchmark.json và docs/TUNING_RESULTS.md. Dùng Python thường để bật assert. Ở GUI chọn Calibration → Mở mẫu → M4 Vị trí. Màu xanh xác nhận mẫu nguồn, vàng chỉ là ứng viên. So với Early. Late minh họa upstream_review. Tên, tọa độ và giá trị trong metrics.json thuộc lần đã áp dụng. Đọc location.candidate và location.matches tách riêng. Đối chiếu 06_sharpened.npy với bản giải mã. Trong ZIP, tài liệu nhắc DEMO_GUIDE.md chính là README này. Các đường dẫn experiments, tests và docs/audit thuộc kho phát triển.

## Xử lý sự cố

Nếu thiếu Tk, dùng CLI. Nếu không thấy ảnh, giải nén cả cây thư mục, giữ data và configs cùng cấp main_pipeline.py. Với lỗi quyền ghi, chọn nơi có quyền ghi và thư mục đích mới. Không đổi tệp tham chiếu đã khóa. Nếu ảnh quá lớn hãy tạo bản sao nhỏ và ghi lại kích thước mới. Trường hợp báo không khớp vẫn có đầu ra lọc và nén. Không dùng gói này để quyết định điều trị cây.
