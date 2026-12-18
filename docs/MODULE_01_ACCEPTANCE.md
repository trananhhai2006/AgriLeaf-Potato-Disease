# Nghiệm thu M1 · Chẩn đoán chất lượng ảnh

**Đạt ngày 19/12/2026 trên Windows** · 2.152 ảnh màu, 2.152 bộ kết quả, 17 kiểm thử đạt. Có **353 ảnh cần xem lại (16,40%)**. Không loại ảnh. Phạm vi gồm khảo sát dữ liệu và M1.

## Dữ liệu và cách tái lập

Ba nhóm gồm 1.000 ảnh đốm vòng, 1.000 ảnh mốc sương và 152 ảnh lá khỏe. Mọi ảnh đều là JPEG, RGB ba kênh, 256 × 256. Chỉ đọc `data/raw/color/<nhãn>/<tên tệp>`. Các ảnh có 2.152 mã SHA-256 riêng biệt. Mã băm tổng hợp trước và sau chạy khớp nhau. Để tái lập, sắp xếp đường dẫn bằng `sorted(Path("data/raw/color").rglob("*.jpg"))` trên Windows, nối các giá trị băm SHA-256 dạng 32 byte theo thứ tự rồi băm SHA-256 lần nữa.

```text
75a73fe586060b5b7986cb38f73225a04e7a77fc49c44fddc173ed94d803fc42
```

Trong môi trường Conda `agrileaf`, dùng Python 3.11.18, NumPy 2.4.6, OpenCV 5.1.0.95, SciPy 1.17.1, pandas 3.1.2, Pillow 13.0.0, Matplotlib 3.11.2, JupyterLab 4.7.0 và pytest 9.2.0. Xem [cài đặt](../README.md#chuẩn-bị-môi-trường). Từ thư mục gốc chạy

```bash
conda activate agrileaf
python -m pytest -q
python -m modules.m01_quality
python -m jupyter lab
```

Trong JupyterLab, chọn **Python (agrileaf)**. Khởi động lại nhân và chạy toàn bộ các ô của [00 · Khảo sát](../notebooks/00_dataset_overview.ipynb) rồi [01 · Chất lượng](../notebooks/01_image_quality.ipynb). Notebook 01 tự chạy lại M1, có thể bỏ qua lệnh chạy mô-đun riêng khi dùng notebook. Bản lưu trên GitHub lược đầu ra hai ô chứa ảnh lá. Mã hiển thị vẫn có trong hai ô.

## Cách tính và đối chứng

Theo [đề cương](https://drive.google.com/file/d/1syymwY2lAI--56JtrBDTkfwoUuhKSQj5/view) và [phiếu CSE456, bài 1.1–1.2](https://drive.google.com/file/d/1e0al78PAd5idjJDQONq6LFI_I4Z0UsPO/view), [mã nguồn](../modules/m01_quality.py) tự tính trên NumPy. Ảnh xám Y là tổng các kênh đỏ, lục, lam với trọng số 0,299, 0,587 và 0,114, làm tròn nửa lên. Lưu số nguyên không dấu 8 bit. Dùng I = Y/255 để đo độ sáng, phương sai tổng thể và trung bình độ lớn sai phân tiến G. Đặt sai phân theo hàng bằng 0 ở hàng cuối và theo cột bằng 0 ở cột cuối. Tính lượng thông tin Shannon từ tần suất 256 mức của Y.

| Chỉ số | Nhỏ nhất | Trung bình | Trung vị | Lớn nhất | Sai số tuyệt đối lớn nhất so với thư viện |
| --- | ---: | ---: | ---: | ---: | ---: |
| Độ sáng μ | 0,325220 | 0,498429 | 0,500446 | 0,651990 | 0 |
| Phương sai σ² | 0,007417 | 0,029583 | 0,029338 | 0,074499 | 2,429 × 10⁻¹⁶ |
| Lượng thông tin E (bit) | 6,375551 | 7,216335 | 7,266918 | 7,687392 | 2,665 × 10⁻¹⁵ |
| Độ sắc nét G | 0,027261 | 0,098921 | 0,101484 | 0,170968 | 2,776 × 10⁻¹⁷ |

Đối chiếu trên cùng Y với `numpy.mean`, `numpy.var`, `scipy.stats.entropy` và `cv2.filter2D` kết hợp `cv2.magnitude`. Mọi sai số dưới 10⁻¹². Phép đổi RGB sang xám so với `cv2.cvtColor` lệch 1 mức tại 110/141.033.472 điểm ảnh, còn lại trùng khớp. Sai khác phù hợp với làm tròn khi dùng hệ số gần đúng.

Trên hai ma trận 4 × 4 và 8 × 8 của bài thực hành, μ = 0,4375, σ² = 0,10109375, E ≈ 2,483459 bit. G lần lượt là 0,486394 và 0,543128 do các đường nối mới. Notebook 01 trình bày từng bước thay số và 15 câu vấn đáp.

## Quy tắc cảnh báo và kiểm chứng

Sắp thứ tự theo SHA-256 của đường dẫn tương đối dùng dấu `/` trong từng nhãn. Lấy phần nguyên của 80% mỗi nhóm để hiệu chuẩn (800 + 800 + 121 = 1.721 ảnh), giữ riêng 431 ảnh. Mục tiêu vận hành là rà soát khoảng một ảnh trong 20 theo mỗi cờ trên tập hiệu chuẩn. Dùng phân vị 5% và 95% nội suy tuyến tính. So sánh nghiêm ngặt với ngưỡng đủ độ chính xác trong `run.json`. Các số dưới đây đã làm tròn.

| Cảnh báo | Điều kiện | Toàn bộ | Gốc giữ riêng | Giả lập có cờ / 431 | Mới có cờ / gốc chưa có cờ |
| --- | --- | ---: | ---: | ---: | ---: |
| Quá tối | μ < 0,404855 | 112 | 26 | 431 | 405/405 |
| Quá sáng | μ > 0,590036 | 106 | 20 | 431 | 411/411 |
| Tương phản kém | σ² < 0,013328 | 102 | 16 | 426 | 410/415 |
| Ít thông tin | E < 6,694761 | 100 | 14 | 431 | 417/417 |
| Nghi mờ | G < 0,052790 | 104 | 18 | 431 | 413/413 |

Trên 431 ảnh giữ riêng, 72 ảnh gốc có ít nhất một cờ. Tạo bốn biến thể **giả lập** trên mỗi ảnh trong bộ nhớ, gồm dịch nửa khoảng về đen, dịch nửa khoảng về trắng, co nửa khoảng về mức trung bình và làm mờ Gauss với độ lệch chuẩn 2 điểm ảnh. Hai cờ tương phản và lượng thông tin dùng chung biến thể co về trung bình. Tổng cộng 1.724 biến thể. Chúng không tham gia hiệu chuẩn.

| Tỷ lệ mỗi đuôi | Ảnh gốc giữ riêng có cờ | Phát hiện giảm tương phản giả lập |
| --- | ---: | ---: |
| 1% | 11 | 369/431 |
| 2,5% | 38 | 401/431 |
| 5% | 72 | 426/431 |
| 10% | 120 | 431/431 |

Tăng từ 5% lên 10% phát hiện thêm 5 ảnh giảm tương phản giả lập và đưa thêm 48 ảnh gốc vào danh sách rà soát. Giữ mức 5% theo ngân sách từng cờ. Trên tất cả ảnh, 243 ảnh có đúng một cờ, 110 ảnh có nhiều cờ, 1.799 ảnh không có cờ.

## Bằng chứng chạy và tệp bàn giao

- [17 kiểm thử](../tests/test_m01_quality.py) đạt trong 5,50 giây. Phạm vi gồm hai ma trận bài giảng, ảnh đen, trắng, đồng nhất, tương phản cao, ảnh một hàng hoặc cột, thứ tự màu, sai số, đầu vào sai, biên ngưỡng, phép chia tập và trùng tên ở hai nhãn.
- Lệnh chạy M1 độc lập mất 43,501 giây. Thời gian đo gồm đọc ảnh, đo, lập ngưỡng và ghi tệp trên máy này.
- Hai notebook được chạy từ nhân mới bằng nbclient. Notebook 00 chạy 5 ô mã trong 10,083 giây. Notebook 01 chạy 13 ô mã trong 57,845 giây, bao gồm 32,492 giây chạy M1. Số thứ tự thực thi liên tiếp từ 1, không có ô lỗi.
- Đọc lại đủ 2.152 ma trận `01_gray.npy` và đối chiếu từng phần tử với phép chuyển từ ảnh nguồn. Kiểm tra 2.152 tệp `qa_baseline.json` với bảng tổng, tính lại cờ theo ngưỡng và xác minh định dạng, tính toàn vẹn của 2.152 biểu đồ `histogram.png`.

Mỗi bộ nằm trong `outputs/m01/<nhãn>/<tên tệp gồm đuôi>/`. Mỗi bản JSON ghi tên ảnh, nhãn, bốn chỉ số, dấu hiệu thuộc tập hiệu chuẩn, năm cờ, danh sách cảnh báo và các ngưỡng. Danh sách trống biểu thị không có cờ. Trong biểu đồ, k là mức xám và n(k) là số điểm ảnh. Trục dọc điều chỉnh theo từng ảnh.

Trong `outputs/m01/`, tra từng ảnh tại `quality.csv`, phân bố tại `statistics.csv`, thông số chạy tại `run.json`, kết quả giả lập tại `validation.csv` và so sánh ngưỡng tại `sensitivity.csv`. Hai bảng cuối được tạo từ notebook 01. Các tệp này chỉ lưu cục bộ.

## Hạn chế

- Tỷ lệ có cờ là 99/1.000 ở nhóm đốm vòng, 246/1.000 ở nhóm mốc sương và 8/152 ở nhóm khỏe. Nhóm mốc sương chiếm 103/104 cờ nghi mờ, gồm cả 18/18 trên tập giữ riêng. Bóng đổ, nền, gân, nhiễu và diện tích lá ảnh hưởng chỉ số toàn khung.
- Chưa có nhãn chất lượng do người đánh giá độc lập. Không suy ra độ chính xác hay tỷ lệ báo sai ngoài thực tế từ các phép giả lập. Chia theo tệp không đảm bảo độc lập theo lá hoặc phiên chụp.
- Mỗi lần chạy tính lại phân vị từ tập đầu vào. Không áp ngưỡng này mặc định cho dữ liệu khác kích thước hoặc nguồn chụp. M1 không phân đoạn hoặc xác định bệnh.
