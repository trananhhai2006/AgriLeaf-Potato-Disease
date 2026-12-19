[![TAH · AgriLeaf · Image processing](https://raw.githubusercontent.com/trananhhai2006/trananhhai2006/main/assets/banners/AgriLeaf-Potato-Disease-v3.svg)](https://github.com/trananhhai2006)

## AgriLeaf · In progress

Locate suspected lesions on potato leaves. **Modules 1–2 complete · quality assessment, exposure correction and candidate regions.**

### Problem and objective

Distinguish suspected lesions from leaf veins and margins, including on healthy leaves.

| Project overview | Implementation |
| --- | --- |
| Dataset and inputs | PlantVillage potato leaf images. The group keeps the images locally under `data/raw/`. |
| Method and architecture | Planned pipeline: normalize lighting → mask leaves → filter noise → segment regions → trace boundaries. |
| Technology stack | OpenCV · NumPy · SciPy |
| Repository structure | [CHECKLIST.md](CHECKLIST.md) · [modules](modules) · [reports](reports) |

### Installation and usage

From the project root, run `conda env create -f environment.yml` and then `conda activate agrileaf`. If you already have a Python 3.11 environment, run `python -m pip install -r requirements.txt` in it. See [setup instructions](#chuẩn-bị-môi-trường) for JupyterLab. There is no end-to-end executable yet.

### Experimental results, limitations and next steps

Run `python -m modules.m01_quality` to assess the original color images. Module 1 flagged 353 of 2,152 images for visual review. These relative quality flags do not identify lesions. See the [validation report](docs/MODULE_01_ACCEPTANCE.md).

Run `python -m modules.m02_experiment` after M1 with the matching local segmented images available. Under fixed M1 thresholds, 163 images retained at least one flag. The color masks are estimates without independent lesion annotations. See [M2 validation](docs/MODULE_02_ACCEPTANCE.md).

[M1 V2](docs/MODULE_01_V2_ACCEPTANCE.md) adds whole-image, leaf and local quality profiles. Technical checks passed for all 2,152 images. The [synthetic evaluation](docs/M01_V1_V2_COMPARISON.md) covers controlled degradations. Independent human review is pending.

[M1 V2.1](docs/MODULE_01_V21_ACCEPTANCE.md) provides fast, adaptive and research modes. It detected added blur in 123 of 128 previously missed mixed cases. Natural blur and mild noise still require independent review. See the [limitations](docs/M01_V21_LIMITATIONS.md).

**Author and project context** · [Tran Anh Hai](https://github.com/trananhhai2006) · Image processing. Group project. See the original Vietnamese documentation below for scope and credits.

---

# AgriLeaf · Phát hiện vết bệnh trên lá khoai tây

| Tổng quan | AgriLeaf |
| --- | --- |
| Kiến trúc | Nhóm nghiên cứu quy trình tăng cường ảnh, lọc nhiễu, phân đoạn và phát hiện biên vết bệnh trên lá khoai tây. |
| Kết quả thực nghiệm | M1 đo 2.152 ảnh màu. Khi giữ ngưỡng M1, số ảnh có cảnh báo giảm từ 353 xuống 163 sau M2. |
| Bắt đầu | Cài thư viện theo phần cuối, chuẩn bị ảnh PlantVillage trong `data/raw/` và đối chiếu [checklist](CHECKLIST.md) trước khi thử từng bước. |

**Môn Xử lý ảnh · Đề tài 08 · Nhóm 3 thành viên**

AgriLeaf hướng đến việc xác định vị trí và đường biên của vùng nghi có vết bệnh trên ảnh lá khoai tây. Nhóm sẽ so sánh kết quả trên lá bị bệnh và lá khỏe để kiểm tra khi nào thuật toán nhầm gân lá hoặc mép lá với vết bệnh.

**Tiến độ** — Đã nghiệm thu [M1](docs/MODULE_01_ACCEPTANCE.md) và [M2](docs/MODULE_02_ACCEPTANCE.md). M3–M7 chưa triển khai. Xem [checklist](CHECKLIST.md).

## M1 V2.1 · Phát hiện suy giảm hỗn hợp và hiệu năng

**Đã nghiệm thu kỹ thuật, chờ đánh giá độc lập trên ảnh thật.** Có thể dùng [API](modules/m01_quality_v21.py) với ảnh RGB 8 bit và [cấu hình đóng gói](configs/m01_v21.json), không cần chạy lại thí nghiệm.

```python
from modules.m01_quality_v21 import assess_quality

def screen(rgb, leaf_mask=None):
    return assess_quality(rgb, leaf_mask, mode="adaptive")
```

Chọn `fast` để xem trước, `adaptive` để sàng lọc và `research` để xem bản đồ hoặc kiểm tra nhiễu nhẹ. Các cờ thô trong `quality_flags` nhận biết dấu hiệu can thiệp. Khi tích hợp, đọc thêm `policy_flags`, `uncertainty` và `review_required`. Giữ bằng chứng mờ V2 khi hai phương pháp bất đồng.

- [Biên bản và lệnh tái lập](docs/MODULE_01_V21_ACCEPTANCE.md) · [Thuật toán](docs/M01_V21_ALGORITHMS.md) · [So sánh V1, V2, V2.1](docs/M01_V1_V2_V21_COMPARISON.md)
- [Hiệu năng](docs/M01_V21_PERFORMANCE.md) · [Giới hạn](docs/M01_V21_LIMITATIONS.md) · [Bàn giao M2 V2](docs/M01_V21_M02_HANDOFF.md) · [42 câu vấn đáp](docs/M01_V21_VAN_DAP.md)
- Sổ Jupyter về [nhiễu](notebooks/01_v21_noise_optimization.ipynb), [chiếu sáng](notebooks/01_v21_illumination_optimization.ipynb), [suy giảm hỗn hợp và điều chỉnh trực tiếp](notebooks/01_v21_mixed_degradation.ipynb) và [đánh giá cuối](notebooks/01_v21_final_evaluation.ipynb).

## M1 V2 · Đánh giá chất lượng nâng cao

**Đã nghiệm thu kỹ thuật. Đang chờ đánh giá độc lập trên ảnh thật.** V2 giữ nguyên bốn phép đo M1 V1, bổ sung các chỉ số trong lá và sáu bản đồ cục bộ. Trong 2.152 ảnh, 547 ảnh có cờ chất lượng mở rộng và 277 ảnh cần rà soát theo bộ điều phối. Hai nhóm có giao nhau. Các khuyến nghị không tự chạy bộ lọc.

- Xem [biên bản và lệnh tái lập](docs/MODULE_01_V2_ACCEPTANCE.md), [công thức](docs/M01_QUALITY_METRICS.md), [điều tra 104 ca nghi mờ và so sánh V1–V2](docs/M01_V1_V2_COMPARISON.md).
- Sau khi đã có kết quả trong `outputs/m01_v2/`, dùng `python tests/verify_m01_v2.py` để đọc lại kết quả và `python tests/run_m01_v2_notebooks.py` để chạy ba sổ từ nhân mới. Dữ liệu cục bộ và đầu ra V1 cần được giữ nguyên.
- Mở [sổ điều chỉnh trực tiếp](notebooks/01_v2_advanced_quality.ipynb), [sổ đánh giá](notebooks/01_v2_quality_evaluation.ipynb) hoặc [55 câu vấn đáp](docs/M01_V2_VAN_DAP.md). Người chấm độc lập chỉ dùng [hướng dẫn](docs/M01_ANNOTATION_GUIDELINE.md) và [phiếu rà soát mù](notebooks/01_v2_manual_review.ipynb).

## Chạy M2 từ kết quả M1

Dùng môi trường `agrileaf` đã cập nhật [thư viện](requirements.txt). Cần ảnh màu, các tệp tách nền tương ứng trong `data/raw/segmented/` và kết quả M1 có sẵn trong `outputs/m01/`. Nếu đã có đủ dữ liệu M1, chạy thẳng các lệnh sau từ thư mục gốc.

```bash
python -m pytest -q
python -m modules.m02_experiment
python tests/verify_m02.py
python -m jupyter lab
```

Mở [02 · Hiệu chỉnh quang học và vùng quan tâm](notebooks/02_point_piecewise.ipynb) rồi khởi động lại nhân **Python (agrileaf)** và chạy toàn bộ để hiện ảnh, biểu đồ và thanh điều chỉnh. [Mã xử lý](modules/m02_point_piecewise.py) tách khỏi [chương trình thực nghiệm](modules/m02_experiment.py). Mỗi lần chạy chương trình chỉ cập nhật kết quả trong `outputs/m02/`.

| Kết quả trong `outputs/m02/<nhãn>/<tên ảnh gồm đuôi>/` | Ý nghĩa |
| --- | --- |
| `02_photo.npy` | Ảnh xám 8 bit sau quyết định giữ nguyên hoặc hiệu chỉnh Gamma |
| `02_roi_mask.png` | Mặt nạ nhị phân dải xám [33, 78] trên ảnh đã chọn |
| `02_leaf_mask.png` | Vùng lá ước tính từ ảnh màu gốc |
| `02_disease_candidate_mask.png` | Vùng màu nghi ngờ nằm trong lá |
| `02_overlay.png` | Viền lá xanh ngọc và vùng nghi ngờ tô đỏ |
| `02_metrics.json` | Định danh, tham số, số điểm, tỷ lệ và chỉ số trước và sau |

Tra cứu `quality_comparison.csv`, `gamma_experiments.csv`, `roi_statistics.csv`, `lut_benchmark.csv` và `run.json` trong `outputs/m02/`. Notebook tạo thêm `group_deltas.csv` và `leaf_review.csv`. Tỷ lệ vùng màu nghi ngờ trung bình là 12,30% diện tích lá. Có 89/152 ảnh khỏe xuất hiện ứng viên. Cần xem lại mặt nạ trước khi diễn giải tỷ lệ này.

## Chạy M1 và kiểm tra kết quả

Sau khi [chuẩn bị môi trường](#chuẩn-bị-môi-trường), đặt ảnh JPEG vào `data/raw/color/<nhãn>/`. Chạy từ thư mục gốc.

```bash
python -m pytest -q tests/test_m01_quality.py
python -m modules.m01_quality
```

Mỗi lần chạy tính lại ngưỡng từ tập đầu vào và cập nhật kết quả cùng tên trong `outputs/m01/`. Giữ nguyên bộ 2.152 ảnh để tái lập số liệu nghiệm thu.

| Chỉ số trên từng ảnh | Trung bình của 2.152 ảnh | Trung vị |
| --- | ---: | ---: |
| Độ sáng μ | 0,498429 | 0,500446 |
| Phương sai σ² | 0,029583 | 0,029338 |
| Lượng thông tin E (bit) | 7,216335 | 7,266918 |
| Độ sắc nét G | 0,098921 | 0,101484 |

M1 tính μ, σ² và G trên cường độ đã chia cho 255. Mỗi thư mục `outputs/m01/<nhãn>/<tên tệp gồm đuôi>/` chứa `01_gray.npy`, `qa_baseline.json` và `histogram.png`. Tra từng ảnh trong `quality.csv`, thống kê trong `statistics.csv` và thông số lượt chạy trong `run.json`.

Chạy lần lượt [00 · Khảo sát dữ liệu](notebooks/00_dataset_overview.ipynb) và [01 · Chất lượng ảnh](notebooks/01_image_quality.ipynb) với kernel **Python (agrileaf)**. Notebook 01 chạy lại M1 và ghi thêm `validation.csv`, `sensitivity.csv`. Các ô có ảnh mẫu cần chạy cục bộ. Bản trên GitHub chỉ lưu bảng và biểu đồ, không nhúng ảnh lá.

## Phân công nhóm

| Phụ trách | Triển khai | Kiểm thử và báo cáo |
| --- | --- | --- |
| Thành viên 1 | M1–M3 · Đánh giá ảnh, hiệu chỉnh ánh sáng, tạo mặt nạ và chuẩn hóa histogram | Chọn ảnh tham chiếu, lập bảng chỉ số trước và sau hiệu chỉnh, mô tả dữ liệu đầu vào |
| Thành viên 2 | M4–M5 · Định vị theo ảnh mẫu, lọc nhiễu trong miền không gian và miền tần số | Chọn ảnh mẫu, kiểm tra tọa độ, so sánh PSNR và minh họa ảnh hưởng của từng bộ lọc |
| Thành viên 3 | M6–M7 · Làm nét, dò biên và nén không mất mát | So sánh đường biên, đo tỷ số nén, kiểm tra dữ liệu sau giải nén và tổng hợp kết quả cuối |

Mỗi thành viên viết kiểm thử và phần báo cáo cho module mình phụ trách. Khi tích hợp, thành viên 1 chuẩn bị bộ ảnh thử đủ ba nhóm, thành viên 2 ghép các bước xử lý, thành viên 3 đối chiếu kết quả cuối với đầu vào. Cả nhóm cùng chạy thử trên ảnh mới và chuẩn bị vấn đáp về cả 7 module.

## Quy trình xử lý dự kiến

| Module | Công việc | Kết quả bàn giao |
| --- | --- | --- |
| M1 | Chuyển ảnh sang thang xám 8 bit, tính trung bình, phương sai, entropy và độ sắc nét | `01_gray.npy`, `qa_baseline.json` |
| M2 | Hiệu chỉnh quang học, cắt lớp mức xám, tách lá và vùng nghi bệnh | `02_photo.npy`, `02_roi_mask.png`, các mặt nạ màu, ảnh chồng lớp và chỉ số |
| M3 | So sánh cân bằng histogram, khớp histogram với ảnh tham chiếu và xử lý cục bộ | `03_norm_local.npy` |
| M4 | Tìm vùng khớp mẫu và lọc nhiễu trong miền không gian | `04_spatial_clean.npy`, tọa độ `(x, y)` |
| M5 | Phân tích phổ Fourier và so sánh các bộ lọc tần số | `05_freq_clean.npy`, `spectrum.png` |
| M6 | Làm nét bằng Laplacian và so sánh các phương pháp dò biên | `06_sharpened.npy`, `06_edges.png` |
| M7 | Nén ảnh và mặt nạ, giải nén rồi kiểm tra từng phần tử | `07_archive.bin` |

Theo [đề cương môn học](https://drive.google.com/file/d/1syymwY2lAI--56JtrBDTkfwoUuhKSQj5/view), nhóm tự viết các công thức cốt lõi bằng NumPy và kiểm chứng trên ma trận nhỏ trong giáo trình trước khi dùng hàm tối ưu của thư viện trên ảnh lớn.

## Dữ liệu PlantVillage

Bộ dữ liệu cục bộ có **6.456 tệp JPG** thuộc ba dạng ảnh. Đây là số tệp tính trên cả ba dạng, không đại diện cho số lá riêng biệt.

| Thư mục nhãn | Ảnh màu | Ảnh xám | Ảnh đã phân đoạn | Tổng |
| --- | ---: | ---: | ---: | ---: |
| `Potato___Early_blight` | 1.000 | 1.000 | 1.000 | 3.000 |
| `Potato___Late_blight` | 1.000 | 1.000 | 1.000 | 3.000 |
| `Potato___healthy` | 152 | 152 | 152 | 456 |
| **Tổng** | **2.152** | **2.152** | **2.152** | **6.456** |

GitHub không chứa ảnh hoặc tệp ZIP. Sau khi clone, đặt ảnh theo mẫu `data/raw/<dạng ảnh>/<thư mục nhãn>/<tên tệp>`. Giữ nguyên ảnh gốc và ghi kết quả vào `outputs/`.

Để ghép ba phiên bản của cùng một ảnh, đối chiếu nhãn và tên tệp. Hai thư mục `color` và `grayscale` dùng tên `<tên ảnh>.JPG`, còn `segmented` dùng `<tên ảnh>_final_masked.jpg`.

Ảnh trong `grayscale` được lưu với ba kênh giống nhau. Khi cần ma trận xám 8 bit để đối chiếu với M1, dùng `cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)` để nhận mảng `uint8` kích thước 256 × 256.

## Cấu trúc dự án

```text
AgriLeaf-Potato-Disease/
├── data/raw/          Ảnh gốc trên máy cục bộ
├── modules/           Mã nguồn của 7 module
├── notebooks/         Thử nghiệm và trực quan hóa
├── outputs/           Ảnh và số liệu đầu ra cục bộ
├── tests/             Kiểm thử công thức và quy trình
├── docs/              Tài liệu kỹ thuật
├── reports/           Báo cáo và bảng so sánh
├── CHECKLIST.md       Tiến độ nghiệm thu
├── environment.yml    Môi trường Conda agrileaf
├── requirements.txt   Thư viện Python
└── README.md
```

## Chuẩn bị môi trường

Chạy các lệnh từ thư mục gốc của dự án. Nếu dùng Conda, tạo môi trường Python 3.11 một lần bằng [environment.yml](environment.yml). Conda sẽ cài các thư viện trong [requirements.txt](requirements.txt).

```bash
conda env create -f environment.yml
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

Hiện chưa có chương trình chạy toàn bộ quy trình xử lý ảnh.
