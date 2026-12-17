[![TAH · AgriLeaf · Image processing](https://raw.githubusercontent.com/trananhhai2006/trananhhai2006/main/assets/banners/AgriLeaf-Potato-Disease-v3.svg)](https://github.com/trananhhai2006)

## AgriLeaf · In progress

Locate suspected lesions on potato leaves. **Study design · implementation pending.**

### Problem and objective

Distinguish suspected lesions from leaf veins and margins, including on healthy leaves.

| Project overview | Implementation |
| --- | --- |
| Dataset and inputs | PlantVillage potato leaf images. The group keeps the images locally under `data/raw/`. |
| Method and architecture | Planned pipeline: normalize lighting → mask leaves → filter noise → segment regions → trace boundaries. |
| Technology stack | OpenCV · NumPy · SciPy |
| Repository structure | [CHECKLIST.md](CHECKLIST.md) · [modules](modules) · [reports](reports) |

### Installation and usage

Run `python -m pip install -r requirements.txt`. Follow `CHECKLIST.md` to prepare inputs. There is no end-to-end executable yet.

### Experimental results, limitations and next steps

No modules or quantitative comparisons were complete at the documented checkpoint. Start with a reference set and compare false detections on healthy leaves.

**Author and project context** · [Tran Anh Hai](https://github.com/trananhhai2006) · Image processing. Group project. See the original Vietnamese documentation below for scope and credits.

---

# AgriLeaf · Phát hiện vết bệnh trên lá khoai tây

| Tổng quan | AgriLeaf |
| --- | --- |
| Kiến trúc | Nhóm nghiên cứu quy trình tăng cường ảnh, lọc nhiễu, phân đoạn và phát hiện biên vết bệnh trên lá khoai tây. |
| Kết quả thực nghiệm | Quy trình đang được xây dựng. README chưa có bảng so sánh định lượng. |
| Bắt đầu | Cài thư viện theo phần cuối, chuẩn bị ảnh PlantVillage trong `data/raw/` và đối chiếu [checklist](CHECKLIST.md) trước khi thử từng bước. |

**Môn Xử lý ảnh · Đề tài 08 · Nhóm 3 thành viên**

AgriLeaf hướng đến việc xác định vị trí và đường biên của vùng nghi có vết bệnh trên ảnh lá khoai tây. Nhóm sẽ so sánh kết quả trên lá bị bệnh và lá khỏe để kiểm tra khi nào thuật toán nhầm gân lá hoặc mép lá với vết bệnh.

**Tiến độ** — Đã sắp xếp dữ liệu cục bộ và khai báo thư viện. Chưa triển khai module nào trong 7 module. Xem [checklist nghiệm thu](CHECKLIST.md) để theo dõi từng đầu ra.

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
| M2 | Hiệu chỉnh độ sáng và tương phản, tạo mặt nạ vùng quan tâm (ROI) | `02_photo.npy`, `02_roi_mask.png` |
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

GitHub không chứa ảnh hoặc tệp ZIP. Sau khi clone, đặt ảnh theo mẫu `data/raw/<dạng ảnh>/<thư mục nhãn>/<tên ảnh gốc>.JPG`. Ba thư mục dạng ảnh là `color`, `grayscale` và `segmented`. Giữ nguyên ảnh gốc và ghi kết quả vào `outputs/`.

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
├── requirements.txt   Thư viện Python
└── README.md
```

## Chuẩn bị môi trường

Dự án dùng Python 3 với NumPy, OpenCV, Matplotlib, SciPy và scikit-image. Để cài các thư viện trong [requirements.txt](requirements.txt), chạy lệnh sau từ thư mục gốc của dự án khi đã chọn môi trường Python phù hợp.

```bash
python -m pip install -r requirements.txt
```

Hiện chưa có chương trình chạy toàn bộ quy trình xử lý ảnh.
