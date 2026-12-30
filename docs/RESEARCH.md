# Nhánh nghiên cứu RGB

[Trang chính](../README.md) · [Môi trường](#chuẩn-bị-môi-trường) · [Dữ liệu](#dữ-liệu-plantvillage) · [Các mô-đun](#các-mô-đun) · [Bản đồ mã nguồn](#bản-đồ-mã-nguồn)

Các API, notebook và số liệu sau thuộc quy trình RGB trước đó. Ví dụ dùng `image_paths()` yêu cầu dữ liệu cục bộ theo cấu trúc bên dưới. Các lệnh tái lập nghiên cứu cần thêm hồ sơ của bước trước.

Chạy từng nhóm notebook bằng `python tests/run_notebooks.py m01`. Các nhóm còn lại là `m02`, `m03`, `m04`, `m05`, `m06_m07`. Lệnh giữ nguyên sổ gốc và ghi kết quả vào thư mục đầu ra tương ứng.

## Các mô-đun

| Mã | Phạm vi | Trạng thái |
|---|---|---|
| M1 | Đánh giá chất lượng ảnh | Đã chấm mù 260/260 ảnh |
| M2 | Hiệu chỉnh ánh sáng và khoanh vùng nghi tổn thương | Đã xem 150/150 ảnh, còn thiếu mặt nạ tổn thương do chuyên gia vẽ |
| M3 | Xử lý histogram | Đã rà soát cùng M4 trên tập kế thừa 520/520 ca |
| M4 | Lọc không gian và định vị mẫu | Đã rà soát 520/520 ca, còn hai ca chưa rõ |
| M5 | Lọc thích ứng trong miền tần số | Đã xem 1.019/1.019 ca, có hai ca cần chuyên gia xem xét |
| M6 | Dò biên và làm nét | Đã đối chiếu NumPy với OpenCV trên 36 ảnh, còn thiếu nhãn biên độc lập |
| M7 | Nén ảnh | Đã đo tỷ số nén PNG và xác minh khớp pixel trên mẫu 36 ảnh |

Một người đã thực hiện các lượt [rà soát M1–M4](HUMAN_BATCH_REVIEW_2026_12_29.md) và [M5](MODULE_05_ACCEPTANCE.md). Các con số phản ánh số ảnh đã xem. Cần thêm người chấm độc lập để đo mức độ đồng thuận.

## Sử dụng M1

Sau khi [chuẩn bị môi trường](#chuẩn-bị-môi-trường), từ gốc dự án có thể gọi trực tiếp thuật toán 2.1. Ví dụ chọn một ảnh từ thư mục màu cục bộ.

```python
from modules.m01_quality import assess_quality, image_paths, read_rgb

rgb = read_rgb(image_paths()[0])
report = assess_quality(rgb, mode="adaptive")
print(report["policy_flags"], report["review_required"])
for step in report["recommendations"]:
    print(step["target"], step["action"], step["reason"])
```

Dùng `fast` để xem nhanh, `adaptive` để sàng lọc và `research` cho bản đồ, toàn khung và vùng lá. Đầu vào là RGB `uint8`, mặt nạ tùy chọn dạng logic. Không cần M2 để đo ban đầu. Bộ tham số đóng gói trong [cấu hình M1](../configs/m01_quality.json). Không đưa nhãn bệnh vào API.

```powershell
conda activate agrileaf
python -m pip check
python -m pytest -q
python -m experiments.m01.run
```

Lệnh cuối chạy toàn bộ tập màu và tạo báo cáo trong `outputs/m01/assessment/`. Khi đã có kho đối chứng, dùng `python tests/verify_m01.py`, `python tests/verify_m02.py` và `python tests/run_notebooks.py m01`. Nếu cần tạo mới ảnh xám và bảng đầu vào cho M2, chạy `python -m experiments.m01.baseline` trên cây chưa có bảng cơ bản. Xem [cách tái lập từ ảnh gốc](m01/EXPERIMENTS.md).

## Sử dụng M2

```python
from modules.m01_quality import image_paths, read_rgb
from modules.m02_point_piecewise import process_image

result = process_image(read_rgb(image_paths()[0]), mode="adaptive")
print(result["gamma"], result["severity_pct"], result["review_required"])
```

M2 gọi M1, giữ RGB gốc khi không đủ bằng chứng hiệu chỉnh và trả tỷ lệ trống nếu mặt nạ thiếu tin cậy. Trong 2.152 ảnh, có 83 ảnh được hiệu chỉnh. Trên 152 ảnh khỏe còn 9 ảnh có ứng viên. IoU lá giảm trên 47 cặp giữ riêng. Chưa có mặt nạ tổn thương độc lập. Xem [bàn giao M3](m02/INTEGRATION_GUIDE.md) và [hướng dẫn gán nhãn](m02/ANNOTATION_GUIDELINE.md).

## Sử dụng M3

Với `result` trả về từ M2 ở trên, giữ đúng ảnh sau Gamma và hai mặt nạ cùng nguồn.

```python
from modules.m03_histogram import process_histogram

out = process_histogram(result["rgb"], result["leaf_mask"], result["lesion_mask"], result)
print(out["method"], out["review_required"], out["decision"])
```

M3 dùng chính sách thích ứng 2.0. Trong 2.152 ảnh, 1.533 ảnh giữ nguyên, 377 ảnh khớp độ sáng, 120 ảnh dịch sáng theo vùng, 115 ảnh dùng CLAHE và 7 ảnh cân bằng toàn khung. Cả 518 ca rà soát đều giữ nguyên. Số ảnh có cảnh báo theo ngưỡng cũ giảm từ 307 xuống 243. Trên 825 biến thể giữ riêng từ 25 nguồn, PSNR trung bình đạt 19,151 dB so với 19,025 dB khi giữ nguyên và 19,086 dB ở V1. Bóng cục bộ còn kém hơn giữ nguyên. Một người đã rà soát tập kế thừa chung của M3 và M4. Xem [kết quả và cách tái lập](m03/EXPERIMENTS.md) và [hợp đồng M4](m03/INTEGRATION_GUIDE.md).

## Sử dụng M4

Sau khi có kết quả M3, dùng `python -m experiments.m04.restore_template` để dựng lại `data/template.png` từ đúng vùng hiệu chuẩn. Mẫu và ảnh được giữ cục bộ.

```python
from modules.m04_spatial_filter import process_spatial

spatial = process_spatial(out["rgb"], out["leaf_mask"], out["lesion_mask"], out)
print(spatial["selected_filter"], spatial["template_matches"], spatial["review_required"])
```

M4 2.0 giữ nguyên cả 2.152 ảnh và chuyển 520 hồ sơ cần xem xét sang M5. Không phát sinh cờ M1 mới. Bộ lọc thử nghiệm làm tăng sai số ở 56/750 biến thể giữ riêng, nên bản phát hành dùng bộ chọn cũ có kiểm tra an toàn. Khớp xoay chỉ dùng trong chế độ nghiên cứu do nhận nhầm 4/30 nền không cài mẫu. Xem [đối chứng](m04/EXPERIMENTS.md), [giới hạn](m04/LIMITATIONS.md) và [hợp đồng M5](m04/INTEGRATION_GUIDE.md).

## Sử dụng M5

```python
from modules.m05_frequency import process_frequency

m05 = process_frequency(spatial["rgb"], out["leaf_mask"], out["lesion_mask"], spatial, mode="adaptive")
```

M5 đo phổ, kiểm tra cặp đỉnh và chỉ chặn nhiễu tuần hoàn khi có đủ bằng chứng. Trên 560 ca giữ riêng có cài sóng, PSNR trung bình tăng 6,50 dB, còn cách giới hạn chọn lý tưởng 4,24 dB. M5 giữ nguyên 2.152 ảnh thật và chuyển 520 ca có cờ rà soát sang M6. [Đợt sàng lọc trực quan](MODULE_05_ACCEPTANCE.md) đã hoàn tất với một người chấm. Kết quả nghiên cứu vẫn còn hạn chế. Xem [thực nghiệm](m05/EXPERIMENTS.md), [ca thất bại](m05/LIMITATIONS.md) và [cách đọc kết quả](m05/INTEGRATION_GUIDE.md).

## Sử dụng M6–M7

M6 tính biên bằng Canny, Sobel, Prewitt hoặc Laplacian. Làm nét mặc định tắt;
các cờ M5 và vùng tổn thương luôn được bảo vệ.

```python
from modules.m06_edges import process_edges
from modules.m07_compression import compress_image

m6 = process_edges(m05["rgb"], out["leaf_mask"], out["lesion_mask"], m05)
m7 = compress_image(m6["rgb"], m6, compression_level=6)
assert m7["round_trip_exact"]
```

M7 trả bytes PNG và ảnh RGB đã giải mã để xác minh chính xác từng pixel; API
không tự ghi ảnh ra đĩa. Để chạy mẫu phân tầng 36 ảnh và ghi CSV/summary cục
bộ, dùng `python -m experiments.m06_m07.benchmark`; bước M2–M5 chỉ chuẩn bị
hợp đồng đầu vào, benchmark đo M6–M7 chứ không chạy toàn bộ M1–M7.
Chạy kiểm thử bằng `python -m pytest -q tests/test_m06_m07.py tests/test_m06_m07_reference.py`
và thực thi notebook bằng `python tests/run_notebooks.py m06_m07`.
Xem [nghiệm thu M6](MODULE_06_ACCEPTANCE.md),
[nghiệm thu M7](MODULE_07_ACCEPTANCE.md),
[notebook M6](../notebooks/06_edges.ipynb), [notebook M7](../notebooks/07_compression.ipynb)
và [vấn đáp M6–M7](m06_m07/VAN_DAP.md).

## Thực hành và kết quả

1. [Khảo sát dữ liệu](../notebooks/00_dataset_overview.ipynb) giới thiệu tập ảnh và các nhóm.
2. [Đánh giá chất lượng](../notebooks/01_image_quality.ipynb) trình bày tính tay, đối chứng, bản đồ, điều chỉnh trực tiếp và các trường hợp thất bại. Sổ dùng dữ liệu và bảng cục bộ để tránh chạy lại hàng nghìn biến thể.
3. [Hiệu chỉnh quang học và vùng quan tâm](../notebooks/02_point_piecewise.ipynb) đọc đầu vào tương thích. Các lệnh chạy lại M2 chỉ dành cho cây kết quả mới. Xem [hồ sơ M2](MODULE_02_ACCEPTANCE.md).
4. [Xử lý biểu đồ và chuẩn hóa thích ứng](../notebooks/03_histogram.ipynb) trình bày ví dụ tính tay, khớp ảnh tham chiếu, xử lý cục bộ, điều chỉnh tương tác và đối chứng.
5. [Lọc không gian và định vị](../notebooks/04_spatial_filter.ipynb) minh họa tích chập, lọc tách, nhận diện nhiễu, định vị Cosine và thử tham số trực tiếp.
6. [Lọc miền tần số](../notebooks/05_frequency.ipynb) minh họa Fourier, sáu bộ lọc, dao động viền, chặn cặp đỉnh và kiểm tra an toàn.
7. [Dò biên và làm nét](../notebooks/06_edges.ipynb) trình bày kernel NumPy, đối chiếu OpenCV và mẫu ảnh thật.
8. [Nén không mất dữ liệu](../notebooks/07_compression.ipynb) đo PNG/JPEG, minh họa RLE và xác minh từng pixel.

M1 đã xử lý 2.152 ảnh màu. Có 326 ảnh cần rà soát kỹ thuật và 116 mặt nạ cần kiểm tra. F1 mờ trên 2.112 biến thể đơn cũ đạt 0,9721. Độ nhạy nhiễu Gaussian ở chế độ thích ứng là 68,06% trên biến thể đơn mới. Độ nhạy chiếu sáng không đều đạt 58,19% trên toàn họ mới. Xem [giới hạn](m01/LIMITATIONS.md) và [hướng dẫn chấm mù](m01/ANNOTATION_GUIDELINE.md) trước khi diễn giải.

## Bản đồ mã nguồn

| Đường dẫn | Vai trò |
|---|---|
| `web_demo.py`, `web/` | Máy chủ Flask, giao diện so sánh ảnh và xuất kết quả |
| [web/quick_tunnel.py](../web/quick_tunnel.py), `cloudflare/*.cmd` | Bật và tắt link demo tạm thời, kiểm tra HTTPS trước khi chia sẻ |
| `wrangler.jsonc`, `cloudflare/worker.mjs`, `Dockerfile` | Cấu hình Cloudflare và môi trường Python cho bản web |
| `modules/m01_quality.py` | API chính thức và tên tương thích cần cho M2 |
| `modules/m01_core/` | Phép đo, cấu hình, bằng chứng và điều phối |
| `modules/m02_point_piecewise.py`, `modules/m02_core/` | API M2, phép điểm, hiệu chỉnh, mặt nạ và kiểm tra độ tin cậy |
| `modules/m03_histogram.py`, `modules/m03_core/` | API M3, biểu đồ, ánh xạ và điều phối theo rủi ro |
| `modules/m04_spatial_filter.py`, `modules/m04_core/` | API M4, lọc không gian, điều phối và định vị mẫu |
| `modules/m05_frequency.py`, `modules/m05_core/` | API M5, biến đổi Fourier, phổ, hàm truyền và chính sách an toàn |
| `modules/m06_edges.py` | API M6, dò biên và làm nét có bảo vệ |
| `modules/m07_compression.py` | API M7, mã hóa/giải mã PNG không mất dữ liệu |
| `experiments/m05/`, `docs/m05/` | [Tái lập](m05/EXPERIMENTS.md), [hiệu năng](m05/PERFORMANCE.md) và [100 câu vấn đáp](m05/VAN_DAP.md) |
| `experiments/m04/`, `docs/m04/` | [Thực nghiệm](m04/EXPERIMENTS.md), [hiệu năng](m04/PERFORMANCE.md) và [132 câu vấn đáp](m04/VAN_DAP.md) |
| `experiments/m03/`, `docs/m03/` | [Tham chiếu](m03/REFERENCE_SELECTION.md), [hạn chế](m03/LIMITATIONS.md) và [110 câu vấn đáp](m03/VAN_DAP.md) |
| `experiments/m02/`, `docs/m02/` | [Tái lập](m02/EXPERIMENTS.md), [hạn chế](m02/LIMITATIONS.md) và [66 câu vấn đáp](m02/VAN_DAP.md) |
| `experiments/m01/` | Chạy lô, đối chứng, đo hiệu năng và rà soát mù |
| `tests/` | Kiểm thử và xác minh độc lập |
| `docs/m01/` | [Lý thuyết](m01/THEORY.md), [thuật toán](m01/ALGORITHMS.md), [hiệu năng](m01/PERFORMANCE.md) và [vấn đáp](m01/VAN_DAP.md) |
| `outputs/m01/`, `outputs/m02/`, `outputs/m03/`, `outputs/m04/`, `outputs/m05/`, `outputs/research/` | Đầu ra và đối chứng cục bộ, loại khỏi Git |

## Phân công nhóm

| Phụ trách | Triển khai | Kiểm thử và báo cáo |
| --- | --- | --- |
| Thành viên 1 | M1–M3 · Đánh giá ảnh, hiệu chỉnh ánh sáng, tạo mặt nạ và chuẩn hóa histogram | Chọn ảnh tham chiếu, lập bảng chỉ số trước và sau hiệu chỉnh, mô tả dữ liệu đầu vào |
| Thành viên 2 | M4–M5 · Định vị theo ảnh mẫu, lọc nhiễu trong miền không gian và miền tần số | Chọn ảnh mẫu, kiểm tra tọa độ, so sánh PSNR và minh họa ảnh hưởng của từng bộ lọc |
| Thành viên 3 | M6–M7 · Làm nét, dò biên và nén không mất mát | So sánh đường biên, đo tỷ số nén, kiểm tra dữ liệu sau giải nén và tổng hợp kết quả cuối |

Mỗi thành viên viết kiểm thử và phần báo cáo cho module mình phụ trách. Khi tích hợp, thành viên 1 chuẩn bị bộ ảnh thử đủ ba nhóm, thành viên 2 ghép các bước xử lý, thành viên 3 đối chiếu kết quả cuối với đầu vào. Cả nhóm cùng chạy thử trên ảnh mới và chuẩn bị vấn đáp về cả 7 module.

Theo [đề cương môn học](https://drive.google.com/file/d/1syymwY2lAI--56JtrBDTkfwoUuhKSQj5/view), các notebook M6–M7 có bản tham chiếu NumPy và RLE để kiểm chứng với OpenCV; API trên ảnh lớn dùng thư viện tối ưu.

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

Chạy các lệnh từ thư mục gốc của dự án. Nếu dùng Conda, tạo môi trường Python 3.11 một lần bằng [requirements/environment.yml](../requirements/environment.yml). Conda sẽ cài các thư viện trong [requirements.txt](../requirements.txt).

```bash
conda env create -f requirements/environment.yml
conda activate agrileaf
```

Nếu đã có môi trường `agrileaf`, chạy `conda activate agrileaf` rồi cập nhật thư viện bằng lệnh dưới đây. Bạn cũng có thể dùng lệnh này trong một môi trường Python 3.11 có sẵn.

```bash
python -m pip install -r requirements.txt
```

Kiểm tra các gói đã cài và mở JupyterLab trong môi trường đang dùng.

```bash
python -m pip check
python -m jupyter lab
```

Nếu mở Jupyter từ môi trường khác, đăng ký kernel một lần trong `agrileaf` bằng `python -m ipykernel install --user --name agrileaf --display-name "Python (agrileaf)"`. Sau đó chọn **Python (agrileaf)** trong notebook.

Chạy nhánh xám M1–M7 bằng `python main_pipeline.py --help` hoặc `python live_demo.py`. Xem [hướng dẫn](DEMO_GUIDE.md). Nhánh này có thêm Roberts, Kirsch và archive ALF2. Các notebook nghiên cứu RGB giữ cấu hình lịch sử, PNG là đối chứng.
