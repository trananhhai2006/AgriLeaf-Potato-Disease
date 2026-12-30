[![TAH · AgriLeaf · Image processing](https://raw.githubusercontent.com/trananhhai2006/trananhhai2006/main/assets/banners/AgriLeaf-Potato-Disease-v3.svg)](https://github.com/trananhhai2006)

# AgriLeaf · Xử lý ảnh lá khoai tây

**CSE456 · Nhóm 01** · [Demo web](#demo-web) · [Cloudflare](#cloudflare) · [M1–M7](#đường-xử-lý-xám-m1m7) · [Nghiên cứu RGB](#nhánh-nghiên-cứu-rgb) · [Kiểm thử](#kiểm-thử) · [Tiến độ](docs/CHECKLIST.md)

AgriLeaf cho phép bạn đưa một ảnh lá khoai tây qua **bảy bước xử lý ảnh số**, so sánh kết quả với ảnh gốc và kiểm tra dữ liệu sau giải nén. Bạn có thể thử các mức Gamma, thay đổi bộ lọc và xem chi tiết nào còn giữ được trên lá.

**Phạm vi đồ án.** M1–M7 hỗ trợ quan sát và đo chất lượng xử lý ảnh. Tab [Nhận diện AI](#nhận-diện-ai) dùng dịch vụ bên ngoài để phân loại ảnh. Kết quả chỉ có giá trị tham khảo. Xem [kết quả và giới hạn](docs/GROUP01_RESULTS.md).

## Demo web

Từ thư mục gốc của repo, tạo môi trường với Python 3.11 bằng `python -m venv .venv`. Kích hoạt bằng `.\.venv\Scripts\Activate.ps1` trong PowerShell hoặc `source .venv/bin/activate` trên Linux và macOS.

```bash
python -m pip install -r requirements/web.txt
python web_demo.py
```

Mở [AgriLeaf trên máy của bạn](http://127.0.0.1:8501/). Giao diện Flask gọi trực tiếp [main_pipeline.py](main_pipeline.py). Bạn có thể thử ngay với ảnh riêng mà không cần tải bộ dữ liệu.

1. **Chọn ảnh.** Kéo thả một JPG hoặc PNG tĩnh, tối thiểu 8 × 8 px, tối đa 8 MB và 24 megapixel. Nếu cạnh dài vượt 1.024 px, web thu nhỏ theo tỷ lệ trước khi xử lý.
2. **So sánh.** Chọn M1–M7 rồi dùng **Song song** hoặc **Kéo trượt**. Ở M2, thử tăng ngưỡng trên của ROI từ 78 lên 130 và chọn **Áp dụng tham số** để quan sát vùng màu cam. Vùng này có thể bao gồm cả nền.
3. **Xem số liệu.** M3 hiển thị histogram và CDF. M4 so sánh PSNR trên nhiễu mô phỏng. M5 cho xem phổ tần số. M6 hiển thị sáu bản đồ biên. M7 kiểm chứng từng pixel của ảnh xám đã xử lý, mặt nạ ROI và biên Canny.
4. **Xuất kết quả.** Tải ảnh PNG đang xem, `metrics.json`, `metrics.csv`, `03_cdf.csv` hoặc `07_archive.bin` (ALF2). Máy chủ xóa thư mục tạm sau mỗi lượt xử lý.

**Ảnh mẫu tùy chọn.** Đặt `healthy.jpg`, `early.jpg` và `late.jpg` trong `data/web_samples/`. Khi thiếu mẫu, bản cục bộ tìm JPG trong thư mục lớp tương ứng ở `data/raw/color/`. Bản chia sẻ chỉ dùng các mẫu được đặt riêng trong `data/web_samples/`. Xem [cách khôi phục tài nguyên M3 và M4](#khôi-phục-tài-nguyên-riêng).

### Nhận diện AI

Chọn ảnh, mở [tab AI](http://127.0.0.1:8501/#ai) bên cạnh M7 và bấm **Phân tích AI**. Chỉ thao tác này gửi bản màu đã bỏ siêu dữ liệu đến [AgriLeaf trên Hugging Face](https://huggingface.co/spaces/hai31/AgriLeaf-Potato-Disease). Space có thể chuyển ảnh sang Gemini để nhận xét. Chỉ dùng ảnh bạn được phép chia sẻ.

EfficientNet-B0 chấm điểm ba nhóm **Lá khỏe**, **Đốm vòng** và **Mốc sương**. Web cảnh báo khi điểm cao nhất dưới 70% hoặc nhận xét không khớp với dự đoán. Nếu Gemini gặp lỗi, bạn vẫn xem được điểm phân loại. Chọn **Xuất kết quả** trên tab AI để tải JSON. Xem [cách đọc kết quả](docs/DEVELOPMENT.md#nhận-diện-ai).

## Cloudflare

| Nhu cầu | Cách chạy | Khi tắt máy |
|---|---|---|
| Chia sẻ demo trong buổi học | [Quick Tunnel](#quick-tunnel) · miễn phí, không cần tài khoản | Link ngừng hoạt động |
| Duy trì web với URL ổn định | [Cloudflare Containers](#cloudflare-containers) · cần Workers Paid | Web vẫn phục vụ qua `workers.dev` |

### Quick Tunnel

Cài [cloudflared](https://developers.cloudflare.com/tunnel/downloads/) và kích hoạt môi trường Python ở mục [Demo web](#demo-web). Sau đó chạy hai lệnh sau từ thư mục gốc.

```bash
python -m pip install -r requirements/tunnel.txt
python -m web.quick_tunnel
```

Chờ **AgriLeaf đã sẵn sàng** rồi lấy URL từ terminal hoặc `outputs/quick_tunnel/Link.txt`. [Quick Tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) không xuất hiện trong Workers & Pages. Ai có link cũng có thể gửi ảnh đến máy bạn khi tunnel đang chạy.

Dừng bằng **Ctrl+C** hoặc `python -m web.quick_tunnel --stop`. Trên Windows có thể dùng [Bat-demo.cmd](cloudflare/Bat-demo.cmd) và [Tat-demo.cmd](cloudflare/Tat-demo.cmd). Mỗi lần bật lại sẽ có link mới.

### Cloudflare Containers

Flask và OpenCV chạy trong [Cloudflare Containers](https://developers.cloudflare.com/containers/guides/deploy/). Xem [giá và hạn mức](https://developers.cloudflare.com/containers/platform/pricing/) trước khi bật. Trong **Workers & Pages**, kết nối repo GitHub rồi cấu hình bản build.

| Cài đặt | Giá trị |
|---|---|
| Worker name | `agrileaf-potato-disease` |
| Production branch | `main` |
| Root directory | Thư mục gốc của repo (`/`) |
| Build command | Để trống |
| Build variables and secrets | `SKIP_DEPENDENCY_INSTALL` = `1` |
| Deploy command | `npx --yes wrangler@4.177.0 deploy` |

Đặt `SKIP_DEPENDENCY_INSTALL` tại **Settings → Build → Build variables and secrets** để tránh lỗi cài SciPy trước khi [Dockerfile](Dockerfile) cài thư viện web. Sau khi triển khai, mở URL `workers.dev` và kiểm tra M7. Xem [hướng dẫn triển khai và xử lý lỗi](docs/DEVELOPMENT.md#cloudflare-containers).

## Kiểm thử

Cài môi trường đầy đủ để kiểm tra cả pipeline, giao diện web và Quick Tunnel.

```bash
python -m pip install -r requirements.txt -r requirements/tunnel.txt
python -m pip check
python -m pytest -q -ra
python -m validation.verify_whitebox
python -m validation.verify_compression
```

- [Kiểm thử web](tests/test_web_demo.py) đối chiếu ảnh, số liệu và tệp nén với CLI trên cùng đầu vào. [Kiểm thử tunnel](tests/test_quick_tunnel.py) chạy cục bộ.
- [White-box](docs/WHITEBOX_VALIDATION.md) kiểm tra 96 phép tính. Trên bản clone sạch, [bộ đọc độc lập](validation/reader.py) đối chiếu 30 mảng sau giải nén và kiểm tra 12 đầu vào không hợp lệ.
- Sáu ca M4 và M5 cần hồ sơ lịch sử. Xem lý do bỏ qua bằng `-ra` và [quy trình kiểm thử](docs/DEVELOPMENT.md#kiểm-thử).

## CLI và GUI

Thay `leaf.jpg` bằng ảnh của bạn (JPG hoặc PNG, tối thiểu 8×8). Mỗi lượt cần một thư mục đầu ra mới. Hai lệnh dùng cùng Gamma và seed để so sánh E mặc định với F đối chứng.

```bash
python main_pipeline.py --input leaf.jpg --output outputs/demo_E --gamma 1 --seed 607
python main_pipeline.py --input leaf.jpg --output outputs/demo_F --gamma 1 --seed 607 --kernel 3 --sigma 0.7 --family gaussian --d0 0.28 --amount 0.25
python live_demo.py
```

GUI cần Tcl/Tk và màn hình. Trên Windows có thể mở [Demo.bat](Demo.bat). Chọn ảnh, chọn bước xử lý, chỉnh thanh trượt rồi bấm **Áp dụng**. GUI khởi đầu với Gamma 1 và ghi kết quả vào `outputs/live/`. CLI tự chọn Gamma theo M1 nếu bỏ cờ `--gamma`.

## Đường xử lý xám M1–M7

[main_pipeline.py](main_pipeline.py) điều phối [phép lọc](modules/demo.py), [bảo vệ vùng lá](modules/m06_edge_sharpen.py) và [archive](modules/archive.py).

| Bước | Phương pháp và dữ liệu chuyển tiếp |
|---|---|
| M1 | Đổi RGB sang Y, lấy x = Y/255. Đo trung bình, phương sai, entropy −Σ p log₂ p và G trung bình của √(Δx² + Δy²) với sai phân tiến. |
| M2 | Ánh xạ LUT x^γ. Tách ROI theo khoảng [A,B] và ước lượng mặt nạ từ RGB. |
| M3 | Khớp CDF với tham chiếu rồi chuẩn hóa cục bộ CLAHE. |
| M4 | Ghép cosine và ZNCC đa tỷ lệ. Phân biệt candidate với matches vượt ngưỡng. Chuyển ảnh lọc Gaussian sang M5. |
| M5 | Đệm, FFT, nhân đáp ứng, biến đổi ngược và cắt. Gaussian thông thấp H(D) = exp(−D²/(2D₀²)). |
| M6 | So sáu bộ dò biên. Chỉ áp dụng làm nét Laplace khi qua kiểm tra bảo vệ. |
| M7 | Chọn luồng xám Huffman hoặc LZW, dùng RLE cho ROI và biên, kiểm CRC32 và giải mã ALF2. Cr = byte thô / byte archive. |

E dùng kernel 5, σ 1, D₀ 0,18 và lượng nét 0,5. Trên [30 ảnh giữ riêng](docs/GROUP01_RESULTS.md), F giữ 53,97% biên so với 26,09% của E nhưng vẫn kém M3 trực tiếp về PSNR và SSIM khi thêm nhiễu. Chưa có cơ sở đổi mặc định. Đảm bảo không mất mát chỉ áp dụng cho ba mảng đầu vào M7.

## Khôi phục tài nguyên riêng

Thiếu `data/golden_ref.png` thì M3 ghi `missing_identity` và bỏ khớp CDF. Thiếu `data/template.png` thì M4 báo `missing_template`. Kết quả có thể khác gói giao bài. Từ bản giao được phép sử dụng, kiểm [bảng SHA-256](docs/GROUP01_RESULTS.md) rồi sao chép các tệp còn thiếu vào cùng đường dẫn tương đối. Dừng nếu hash khác. Sau khi có mẫu và `validation/historical.npy`, chạy `python -m validation.template_demo`. Đối chiếu LZW Early cần bộ đầu ra Early trong gói.

Lệnh `python -m experiments.build_submission` còn cần [thư viện báo cáo](requirements/report.txt), thông tin nhóm, dữ liệu gốc và hồ sơ đo tại máy dựng. [Hướng dẫn demo](docs/DEMO_GUIDE.md) dành cho gói nộp đã giải nén.

## Nhánh nghiên cứu RGB

Nhánh nghiên cứu xử lý ảnh màu RGB. Các ví dụ M1–M7 dưới đây dùng chung kết quả giữa các bước. Hãy [chuẩn bị môi trường](#chuẩn-bị-môi-trường) và [dữ liệu PlantVillage](#dữ-liệu-plantvillage) trước khi chạy. [Tài liệu nghiên cứu](docs/RESEARCH.md) ghi chi tiết cách tái lập và các giới hạn.

### Các mô-đun

| Mã | Phạm vi | Trạng thái |
|---|---|---|
| M1 | Đánh giá chất lượng ảnh | Đã chấm mù 260/260 ảnh |
| M2 | Hiệu chỉnh ánh sáng và khoanh vùng nghi tổn thương | Đã xem 150/150 ảnh, còn thiếu mặt nạ tổn thương do chuyên gia vẽ |
| M3 | Xử lý histogram | Đã rà soát cùng M4 trên tập kế thừa 520/520 ca |
| M4 | Lọc không gian và định vị mẫu | Đã rà soát 520/520 ca, còn hai ca chưa rõ |
| M5 | Lọc thích ứng trong miền tần số | Đã xem 1.019/1.019 ca, có hai ca cần chuyên gia xem xét |
| M6 | Dò biên và làm nét | Đã đối chiếu NumPy với OpenCV trên 36 ảnh, còn thiếu nhãn biên độc lập |
| M7 | Nén ảnh | Đã đo tỷ số nén PNG và xác minh khớp pixel trên mẫu 36 ảnh |

Một người đã thực hiện các lượt [rà soát M1–M4](docs/HUMAN_BATCH_REVIEW_2026_12_29.md) và [M5](docs/MODULE_05_ACCEPTANCE.md). Các con số phản ánh số ảnh đã xem. Cần thêm người chấm độc lập để đo mức độ đồng thuận.

### Sử dụng M1

Sau khi [chuẩn bị môi trường](#chuẩn-bị-môi-trường), từ gốc dự án có thể gọi trực tiếp thuật toán 2.1. Ví dụ chọn một ảnh từ thư mục màu cục bộ.

```python
from modules.m01_quality import assess_quality, image_paths, read_rgb

rgb = read_rgb(image_paths()[0])
report = assess_quality(rgb, mode="adaptive")
print(report["policy_flags"], report["review_required"])
for step in report["recommendations"]:
    print(step["target"], step["action"], step["reason"])
```

Dùng `fast` để xem nhanh, `adaptive` để sàng lọc và `research` cho bản đồ, toàn khung và vùng lá. Đầu vào là RGB `uint8`, mặt nạ tùy chọn dạng logic. Không cần M2 để đo ban đầu. Bộ tham số đóng gói trong [cấu hình M1](configs/m01_quality.json). Không đưa nhãn bệnh vào API.

Chạy `python -m experiments.m01.run` để tạo báo cáo tại `outputs/m01/assessment/`. Khi đã có dữ liệu đối chứng, dùng `python tests/verify_m01.py` và `python tests/run_notebooks.py m01`. Xem [cách tái lập M1](docs/m01/EXPERIMENTS.md).

### Sử dụng M2

```python
from modules.m01_quality import image_paths, read_rgb
from modules.m02_point_piecewise import process_image

result = process_image(read_rgb(image_paths()[0]), mode="adaptive")
print(result["gamma"], result["severity_pct"], result["review_required"])
```

M2 gọi M1, giữ RGB gốc khi không đủ bằng chứng hiệu chỉnh và trả tỷ lệ trống nếu mặt nạ thiếu tin cậy. Trong 2.152 ảnh, có 83 ảnh được hiệu chỉnh. Trên 152 ảnh khỏe còn 9 ảnh có ứng viên. IoU lá giảm trên 47 cặp giữ riêng. Chưa có mặt nạ tổn thương độc lập. Xem [bàn giao M3](docs/m02/INTEGRATION_GUIDE.md) và [hướng dẫn gán nhãn](docs/m02/ANNOTATION_GUIDELINE.md).

### Sử dụng M3

Với `result` trả về từ M2 ở trên, giữ đúng ảnh sau Gamma và hai mặt nạ cùng nguồn.

```python
from modules.m03_histogram import process_histogram

out = process_histogram(result["rgb"], result["leaf_mask"], result["lesion_mask"], result)
print(out["method"], out["review_required"], out["decision"])
```

Trong 2.152 ảnh, M3 giữ nguyên 1.533 ảnh. Số ảnh có cảnh báo theo ngưỡng cũ giảm từ 307 xuống 243. Trên 825 biến thể giữ riêng, PSNR trung bình đạt 19,151 dB so với 19,025 dB khi giữ nguyên. Vùng bóng cục bộ vẫn cần cải thiện. Xem [thực nghiệm M3](docs/m03/EXPERIMENTS.md) và [bàn giao M4](docs/m03/INTEGRATION_GUIDE.md).

### Sử dụng M4

Sau khi có kết quả M3, dùng `python -m experiments.m04.restore_template` để dựng lại `data/template.png` từ đúng vùng hiệu chuẩn. Mẫu và ảnh được giữ cục bộ.

```python
from modules.m04_spatial_filter import process_spatial

spatial = process_spatial(out["rgb"], out["leaf_mask"], out["lesion_mask"], out)
print(spatial["selected_filter"], spatial["template_matches"], spatial["review_required"])
```

M4 2.0 giữ nguyên cả 2.152 ảnh và chuyển 520 hồ sơ cần xem xét sang M5. Không phát sinh cờ M1 mới. Bộ lọc thử nghiệm làm tăng sai số ở 56/750 biến thể giữ riêng, nên bản phát hành dùng bộ chọn cũ có kiểm tra an toàn. Khớp xoay chỉ dùng trong chế độ nghiên cứu do nhận nhầm 4/30 nền không cài mẫu. Xem [đối chứng](docs/m04/EXPERIMENTS.md), [giới hạn](docs/m04/LIMITATIONS.md) và [hợp đồng M5](docs/m04/INTEGRATION_GUIDE.md).

### Sử dụng M5

```python
from modules.m05_frequency import process_frequency

m05 = process_frequency(spatial["rgb"], out["leaf_mask"], out["lesion_mask"], spatial, mode="adaptive")
```

M5 đo phổ, kiểm tra cặp đỉnh và chỉ chặn nhiễu tuần hoàn khi có đủ bằng chứng. Trên 560 ca giữ riêng có cài sóng, PSNR trung bình tăng 6,50 dB, còn cách giới hạn chọn lý tưởng 4,24 dB. M5 giữ nguyên 2.152 ảnh thật và chuyển 520 ca có cờ rà soát sang M6. [Đợt sàng lọc trực quan](docs/MODULE_05_ACCEPTANCE.md) đã hoàn tất với một người chấm. Kết quả nghiên cứu vẫn còn hạn chế. Xem [thực nghiệm](docs/m05/EXPERIMENTS.md), [ca thất bại](docs/m05/LIMITATIONS.md) và [cách đọc kết quả](docs/m05/INTEGRATION_GUIDE.md).

### Sử dụng M6–M7

M6 tính biên bằng Canny, Sobel, Prewitt hoặc Laplacian. Nhánh RGB mặc định tắt làm nét để bảo vệ vùng tổn thương và những vùng M5 đã đánh dấu.

```python
from modules.m06_edges import process_edges
from modules.m07_compression import compress_image

m6 = process_edges(m05["rgb"], out["leaf_mask"], out["lesion_mask"], m05)
m7 = compress_image(m6["rgb"], m6, compression_level=6)
assert m7["round_trip_exact"]
```

M7 trả về dữ liệu PNG và ảnh đã giải mã để kiểm tra từng pixel. Chạy `python -m experiments.m06_m07.benchmark` để đo riêng M6–M7 trên 36 ảnh. Xem [nghiệm thu M6](docs/MODULE_06_ACCEPTANCE.md), [nghiệm thu M7](docs/MODULE_07_ACCEPTANCE.md) và [vấn đáp](docs/m06_m07/VAN_DAP.md).

## Thực hành và kết quả

1. [Khảo sát dữ liệu](notebooks/00_dataset_overview.ipynb) giới thiệu tập ảnh và các nhóm.
2. [Đánh giá chất lượng](notebooks/01_image_quality.ipynb) trình bày tính tay, đối chứng, bản đồ, điều chỉnh trực tiếp và các trường hợp thất bại. Sổ dùng dữ liệu và bảng cục bộ để tránh chạy lại hàng nghìn biến thể.
3. [Hiệu chỉnh quang học và vùng quan tâm](notebooks/02_point_piecewise.ipynb) đọc đầu vào tương thích. Các lệnh chạy lại M2 chỉ dành cho cây kết quả mới. Xem [hồ sơ M2](docs/MODULE_02_ACCEPTANCE.md).
4. [Xử lý biểu đồ và chuẩn hóa thích ứng](notebooks/03_histogram.ipynb) trình bày ví dụ tính tay, khớp ảnh tham chiếu, xử lý cục bộ, điều chỉnh tương tác và đối chứng.
5. [Lọc không gian và định vị](notebooks/04_spatial_filter.ipynb) minh họa tích chập, lọc tách, nhận diện nhiễu, định vị Cosine và thử tham số trực tiếp.
6. [Lọc miền tần số](notebooks/05_frequency.ipynb) minh họa Fourier, sáu bộ lọc, dao động viền, chặn cặp đỉnh và kiểm tra an toàn.
7. [Dò biên và làm nét](notebooks/06_edges.ipynb) trình bày kernel NumPy, đối chiếu OpenCV và mẫu ảnh thật.
8. [Nén không mất dữ liệu](notebooks/07_compression.ipynb) đo PNG/JPEG, minh họa RLE và xác minh từng pixel.

M1 đã xử lý 2.152 ảnh màu. Có 326 ảnh cần rà soát kỹ thuật và 116 mặt nạ cần kiểm tra. F1 mờ trên 2.112 biến thể đơn cũ đạt 0,9721. Độ nhạy nhiễu Gaussian ở chế độ thích ứng là 68,06% trên biến thể đơn mới. Độ nhạy chiếu sáng không đều đạt 58,19% trên toàn họ mới. Xem [giới hạn](docs/m01/LIMITATIONS.md) và [hướng dẫn chấm mù](docs/m01/ANNOTATION_GUIDELINE.md) trước khi diễn giải.

Chạy `python tests/run_notebooks.py m01` để kiểm tra sổ M1. Thay `m01` bằng `m02`, `m03`, `m04`, `m05` hoặc `m06_m07` cho các nhóm còn lại.

## Cấu trúc

| Đường dẫn | Vai trò |
|---|---|
| [main_pipeline.py](main_pipeline.py) | Điều phối đường xử lý xám M1–M7 |
| [web_demo.py](web_demo.py), [web/](web/), [live_demo.py](live_demo.py) | Máy chủ Flask, giao diện trình duyệt và desktop |
| [modules/](modules/), [configs/](configs/) | Thuật toán, tham số xử lý và cấu hình dùng chung |
| [experiments/](experiments/), [notebooks/](notebooks/) | Thực nghiệm, đối chứng, báo cáo và bài thực hành |
| [tests/](tests/), [validation/](validation/) | Kiểm thử tự động, tính tay và giải mã độc lập |
| [requirements/](requirements/) | Thư viện cho web, tunnel, báo cáo và môi trường Conda |
| [cloudflare/](cloudflare/), [wrangler.jsonc](wrangler.jsonc), [Dockerfile](Dockerfile) | Chia sẻ demo và triển khai container |
| [docs/](docs/) | [Chạy thử](docs/DEVELOPMENT.md), [mã nguồn từng mô-đun](docs/RESEARCH.md#bản-đồ-mã-nguồn) và [kết quả](docs/GROUP01_RESULTS.md) |
| `data/`, `outputs/` | Dữ liệu và kết quả lưu cục bộ, loại khỏi Git |

## Phân công nhóm

| Phụ trách | Triển khai | Kiểm thử và báo cáo |
| --- | --- | --- |
| Thành viên 1 | M1–M3 · Đánh giá ảnh, hiệu chỉnh ánh sáng, tạo mặt nạ và chuẩn hóa histogram | Chọn ảnh tham chiếu, lập bảng chỉ số trước và sau hiệu chỉnh, mô tả dữ liệu đầu vào |
| Thành viên 2 | M4–M5 · Định vị theo ảnh mẫu, lọc nhiễu trong miền không gian và miền tần số | Chọn ảnh mẫu, kiểm tra tọa độ, so sánh PSNR và minh họa ảnh hưởng của từng bộ lọc |
| Thành viên 3 | M6–M7 · Làm nét, dò biên và nén không mất mát | So sánh đường biên, đo tỷ số nén, kiểm tra dữ liệu sau giải nén và tổng hợp kết quả cuối |

Mỗi thành viên viết kiểm thử và phần báo cáo cho module mình phụ trách. Khi tích hợp, thành viên 1 chuẩn bị bộ ảnh thử đủ ba nhóm, thành viên 2 ghép các bước xử lý, thành viên 3 đối chiếu kết quả cuối với đầu vào. Cả nhóm cùng chạy thử trên ảnh mới và chuẩn bị vấn đáp về cả 7 module.

Theo [đề cương môn học](https://drive.google.com/file/d/1syymwY2lAI--56JtrBDTkfwoUuhKSQj5/view), các notebook M6–M7 có bản tham chiếu NumPy và RLE để kiểm chứng với OpenCV. API trên ảnh lớn dùng thư viện tối ưu.

## Dữ liệu PlantVillage

Bộ dữ liệu ba dạng trong nghiên cứu RGB ban đầu có **6.456 tệp JPG** thuộc ba dạng ảnh. Đây là số tệp tính trên cả ba dạng, không đại diện cho số lá riêng biệt.

| Thư mục nhãn | Ảnh màu | Ảnh xám | Ảnh đã phân đoạn | Tổng |
| --- | ---: | ---: | ---: | ---: |
| `Potato___Early_blight` | 1.000 | 1.000 | 1.000 | 3.000 |
| `Potato___Late_blight` | 1.000 | 1.000 | 1.000 | 3.000 |
| `Potato___healthy` | 152 | 152 | 152 | 456 |
| **Tổng** | **2.152** | **2.152** | **2.152** | **6.456** |

GitHub không chứa ảnh hoặc tệp ZIP. Sau khi clone, đặt ảnh theo mẫu `data/raw/<dạng ảnh>/<thư mục nhãn>/<tên tệp>`. Giữ nguyên ảnh gốc và ghi kết quả vào `outputs/`.

Để ghép ba phiên bản của cùng một ảnh, đối chiếu nhãn và tên tệp. Hai thư mục `color` và `grayscale` dùng tên `<tên ảnh>.JPG`, còn `segmented` dùng `<tên ảnh>_final_masked.jpg`.

Ảnh trong `grayscale` được lưu với ba kênh giống nhau. Khi cần ma trận xám 8 bit để đối chiếu với M1, dùng `cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)` để nhận mảng `uint8` kích thước 256 × 256.

## Chuẩn bị môi trường

Chạy các lệnh từ thư mục gốc của dự án. Nếu dùng Conda, tạo môi trường Python 3.11 một lần bằng [requirements/environment.yml](requirements/environment.yml). Conda sẽ cài các thư viện trong [requirements.txt](requirements.txt).

```bash
conda env create -f requirements/environment.yml
conda activate agrileaf
```

Nếu đã có môi trường Python 3.11, cài `python -m pip install -r requirements.txt`. Kiểm tra bằng `python -m pip check` rồi mở JupyterLab với `python -m jupyter lab`.

Nếu mở Jupyter từ môi trường khác, đăng ký kernel một lần trong `agrileaf` bằng `python -m ipykernel install --user --name agrileaf --display-name "Python (agrileaf)"`. Sau đó chọn **Python (agrileaf)** trong notebook.
