# Nghiệm thu M2 · Hiệu chỉnh quang học và vùng quan tâm

**Đạt yêu cầu triển khai và kiểm tra dữ liệu ngày 19/12/2026.** Đã xử lý 2.152 ảnh và xác minh 12.912 tệp bắt buộc. Giữ nguyên ngưỡng M1, số ảnh có ít nhất một cảnh báo giảm từ 353 xuống 163. Các mặt nạ màu là ước tính cần kiểm tra bằng mắt. Chưa có nhãn độc lập để xác nhận vị trí bệnh.

## Phạm vi và cách chạy

Đối chiếu [đề cương bài tập lớn](https://drive.google.com/file/d/1syymwY2lAI--56JtrBDTkfwoUuhKSQj5/view) và [phiếu CSE456](https://drive.google.com/file/d/1e0al78PAd5idjJDQONq6LFI_I4Z0UsPO/view). Không thấy xung đột. Đề cương yêu cầu bảng tra cho Gamma và kéo giãn, hai kiểu cắt lớp cùng tỷ lệ vùng mục tiêu trên toàn khung. Theo yêu cầu mở rộng, tách thêm hai mặt nạ trên ảnh màu. Mẫu số của tỷ lệ nghi bệnh là diện tích lá.

Dùng Windows, Intel Core i3-10100F, 4 tiến trình xử lý, Conda `agrileaf`, Python 3.11.18. Giữ các thư viện [M1](MODULE_01_ACCEPTANCE.md), thêm ipywidgets 8.1.9 cho notebook. Tệp môi trường lấy danh sách gói từ `requirements.txt`. Không cài bộ công cụ học sâu.

Cần các ảnh gốc `data/raw/color/`, phiên bản `data/raw/segmented/` tương ứng và đầu ra M1 tại commit `ea2c855`. Từ thư mục gốc, chạy

```bash
conda activate agrileaf
python -m pip install -r requirements.txt
python -m pytest -q
python -m modules.m02_experiment
python tests/verify_m02.py
python -m jupyter lab
```

Mở [notebook 02](../notebooks/02_point_piecewise.ipynb) bằng nhân Python (agrileaf), khởi động lại và chạy toàn bộ. Notebook đọc các bảng của lượt chạy, tạo bảng chênh lệch và danh sách rà soát. Các thanh điều chỉnh chỉ thay đổi hiển thị. Bản Git giữ mã, công thức, bảng, nhận xét và 32 câu vấn đáp. Trạng thái tương tác và ảnh chỉ lưu cục bộ.

## Phép đo và quyết định hiệu chỉnh

[Mã xử lý](../modules/m02_point_piecewise.py) làm tròn nửa lên sau khi chặn miền 0–255. Với mức r, kiểm chứng âm bản 255 − r, lôgarit 255 ln(1+r)/ln(256), Gamma 255(r/255)^γ, kéo giãn 255(r−u)/(v−u) và cắt khoảng đóng [A,B]. Cận kéo giãn lấy từ cực trị hoặc phân vị nội suy 2% và 98% trên ảnh gốc. Giữ nguyên khi u = v. Mặt nạ loại 1 chỉ chứa 0 và 255. Loại 2 giữ phần ngoài khoảng. Đã kiểm tra âm bản hai lần trên toàn bộ ảnh.

[Chương trình thực nghiệm](../modules/m02_experiment.py) đọc `quality.csv`, `run.json`, `01_gray.npy` và `qa_baseline.json` của M1. Dùng đúng chỉ định hiệu chuẩn M1, 1.721 ảnh, và giữ riêng 431 ảnh. Chọn đích μ = 0,503927, trung vị độ sáng ảnh không có cờ trong tập hiệu chuẩn. Với từng nhóm phơi sáng, tối thiểu hóa trung vị khoảng cách tuyệt đối đến đích trong các số mũ đúng hướng, có cả phương án giữ nguyên. Thử cả mười số mũ 0,3, 0,5, 0,7, 0,9, 1,0, 1,2, 1,5, 2,0, 2,5 và 3,0 trên mỗi ảnh.

| Nhóm M1 | Tập | Số ảnh | Gamma đề xuất | Lệch trung vị trước → sau | Còn cờ ban đầu |
| --- | --- | ---: | ---: | ---: | ---: |
| Tối | Hiệu chuẩn | 86 | 0,7 | 0,114744 → 0,012583 | 10 |
| Tối | Giữ riêng | 26 | 0,7 | 0,114515 → 0,010882 | 1 |
| Sáng | Hiệu chuẩn | 86 | 1,5 | 0,100209 → 0,024260 | 1 |
| Sáng | Giữ riêng | 20 | 1,5 | 0,096528 → 0,021061 | 0 |

Khóa tham số trước khi đánh giá tập giữ riêng. Từ chối nếu không gần đích hơn hoặc tạo loại cờ mới theo M1. Áp dụng 0,7 cho 101 ảnh, 1,5 cho 105 ảnh. Giữ nguyên 1.946 ảnh, gồm 12 trường hợp có cờ phơi sáng. Không đổi riêng vì ảnh mờ hoặc ít thông tin. Không tự xóa ảnh.

| Phương án và miền đo | Độ sáng μ | Phương sai σ² | Thông tin E (bit) | Độ sắc nét G |
| --- | ---: | ---: | ---: | ---: |
| M1 toàn khung | 0,498429 | 0,029583 | 7,216335 | 0,098921 |
| Âm bản | 0,501571 | 0,029583 | 7,216335 | 0,098921 |
| Lôgarit | 0,855916 | 0,009228 | 5,811872 | 0,043500 |
| Giãn theo cực trị | 0,519939 | 0,032464 | 7,216335 | 0,103396 |
| Giãn theo P2–P98 | 0,610880 | 0,066326 | 7,040645 | 0,146668 |
| M2 đã chọn, toàn khung | 0,498145 | 0,029709 | 7,205764 | 0,099538 |
| Mở rộng đổi Y của RGB rồi đo lại | 0,498157 | 0,029700 | 7,205946 | 0,099525 |
| M1 trong mặt nạ lá | 0,443775 | 0,022288 | 7,127482 | 0,121487 |
| M2 trong cùng mặt nạ lá | 0,443507 | 0,022442 | 7,120085 | 0,122220 |

G là trung bình độ lớn sai phân tiến như M1. Trong lá, đặt thành phần sai phân bằng 0 nếu điểm kế tiếp nằm ngoài lá. Chỉ áp ngưỡng M1 cho toàn khung. Sai số tuyệt đối lớn nhất khi đối chiếu bốn phép đo M2 với hàm M1 trên ảnh đã chọn là 2,23 × 10⁻¹⁶ hoặc nhỏ hơn.

P2–P98 cắt trung bình 1,812% điểm dưới cận và 1,858% điểm trên cận. Sau làm tròn, 2,205% điểm đen và 2,160% điểm trắng. Phương sai tăng nhưng có mất thông tin ở hai đầu. Với Gamma 3, tỷ lệ điểm đen lên tới 4,739%. Phương án đã chọn tăng tỷ lệ đen từ 0,004244% lên 0,005321%, giữ tỷ lệ trắng khoảng 0,000100%. Số mức phân biệt trung bình giảm từ 235,46 còn 233,02. Gamma không phục hồi chi tiết cháy sáng.

### Cảnh báo và khác biệt theo nhóm

| Cờ | Gốc | Sau | Gốc giữ riêng | Sau giữ riêng |
| --- | ---: | ---: | ---: | ---: |
| Quá tối | 112 | 11 | 26 | 1 |
| Quá sáng | 106 | 1 | 20 | 0 |
| Tương phản kém | 102 | 99 | 16 | 16 |
| Ít thông tin | 100 | 100 | 14 | 14 |
| Nghi mờ | 104 | 101 | 18 | 18 |
| Có ít nhất một cờ | 353 | 163 | 72 | 27 |

Hiệu chuẩn có 281 → 136 ảnh có cờ. Nhóm tối tăng μ trung bình 0,105583 nhưng E giảm 0,135821 bit. Nhóm sáng giảm μ trung bình 0,117330 và G tăng 0,014294. Có 102/102 ảnh gốc tương phản kém, 100/100 ảnh ít thông tin và 102/104 ảnh nghi mờ vẫn mang ít nhất một cờ. Cả 1.799 ảnh không có cờ giữ nguyên. Các nhóm chồng lặp.

Trong 104 ảnh nghi mờ, 103 thuộc nhóm mốc sương. G trung bình của toàn nhóm mốc sương là 0,081856 toàn khung và 0,106791 trong lá. Trong lá, đốm vòng đạt 0,133076 và lá khỏe 0,141937. Chênh lệch vẫn còn khi bỏ nền. Điều kiện chụp, kết cấu, nhiễu và cách tách lá đều có thể tác động. Số cờ giảm không chứng minh phục hồi chi tiết.

## ROI xám và mặt nạ màu

- Các mốc 33, 78, 99, 115 là mức đầu tiên đạt 5%, 15%, 25%, 35% số điểm xám hiệu chuẩn tích lũy. Thử ba dải đóng liên tiếp trên ảnh sau lựa chọn. Tỷ lệ trung bình trên khung lần lượt 10,153%, 10,086% và 10,956%. Chọn [33,78] để quan sát vùng tối, hạn chế đuôi đen. Có trung bình 6.653,72 điểm ROI mỗi ảnh. Trung bình theo ảnh, 16,03% điểm ROI ở ngoài mặt nạ lá.
- Thử ba cận chênh lục trừ lam, hai cận bão hòa HSV và Otsu. Dùng mở, đóng elip 5 × 5, thành phần tám liên thông lớn nhất và lấp lỗ. Ghép ảnh tách nền theo tên, nhãn, kích thước. Kiểm tra tương quan cường độ bên trong mặt nạ tham khảo sau khi giảm nhiễu nén và co biên. Giữ cặp có tương quan ít nhất 0,90 để giảm nguy cơ so sai vị trí. Chỉ 201 cặp hiệu chuẩn và 47 cặp giữ riêng đạt điều kiện này.
- Chọn lục trừ lam lớn hơn 10. Trên 201 cặp, phần diện tích bất đồng với tham khảo trung bình là 2,605%, thấp hơn 3,596% ở cận 5, 2,652% ở cận 15, 6,759% và 7,702% ở hai cấu hình HSV, 6,961% với Otsu. Trên 47 cặp giữ riêng, bất đồng là 2,321%. Không ngoại suy cho toàn bộ ảnh. Tham khảo chỉ có ý nghĩa đối với đường bao lá.
- Tìm sắc nâu ấm với H từ 0 đến 25, S ít nhất 35 và V ít nhất 30 theo OpenCV. Đây là giả thuyết về màu, chưa tối ưu theo tổn thương. Mở và đóng elip 3 × 3, giao với lá trước và sau. Đếm 100 × số điểm ứng viên trong lá / số điểm lá. Trả về giá trị thiếu nếu không có lá. Không dùng nhãn làm điều kiện chọn điểm.

| Nhãn | Số ảnh | ROI / khung | Lá / khung | Nghi / lá trung bình | Nghi / lá trung vị | Ảnh có ứng viên |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Đốm vòng | 1.000 | 6,91% | 57,90% | 13,18% | 9,42% | 997 |
| Mốc sương | 1.000 | 13,11% | 48,05% | 13,26% | 9,01% | 987 |
| Khỏe | 152 | 12,07% | 51,17% | 0,148% | 0,020% | 89 |
| Toàn bộ | 2.152 | 10,15% | 52,85% | 12,30% | 8,17% | 2.073 |

Mỗi ảnh có trọng số bằng nhau. Không có mẫu số rỗng. Có 3 mặt nạ dưới 10% và 2 mặt nạ phủ kín khung. Danh sách xem lại nêu cả 5 mã ảnh, không dùng mốc này để chọn lại thuật toán. Riêng `a7dad20a` có mặt nạ phủ kín và bất đồng 70,90% toàn khung với tham khảo. Trên `ebd47dca`, mép sẫm bị loại khỏi lá, ước tính bằng 0%. Trên ảnh khỏe `52dd2fdd`, cuống bị chọn nhầm. Các số này là ước tính từ màu, chưa có xác nhận chuyên gia. Không có mặt nạ bệnh độc lập để đánh giá độ chính xác phân vùng.

## Bảng tra và thời gian

Mỗi bảng 256 phần tử khớp tính trực tiếp và `cv2.LUT` sau làm tròn. Đo 64 ảnh hiệu chuẩn với hạt giống 456, một lượt làm nóng rồi 9 lượt đảo thứ tự. Đơn vị µs/ảnh, trung vị và khoảng tứ phân vị trong ngoặc. Cột cuối là thời gian trực tiếp chia cho thời gian tạo và tra OpenCV đo chung.

| Phép | Trực tiếp | Tạo | Tra NumPy | Tra OpenCV | Tạo và tra | Tăng tốc |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Âm bản | 50,41 (7,61) | 4,27 (0,29) | 177,98 (14,10) | 42,81 (5,76) | 54,78 (13,55) | 0,92× |
| Lôgarit | 730,32 (140,61) | 16,44 (1,41) | 187,07 (20,97) | 41,43 (2,90) | 67,48 (5,83) | 10,82× |
| Gamma 0,7 | 1.625,64 (291,90) | 24,49 (0,87) | 175,76 (17,71) | 44,77 (6,18) | 76,27 (16,98) | 21,315× |
| P2–P98 | 272,49 (47,68) | 20,85 (2,76) | 178,78 (12,19) | 43,26 (14,63) | 65,89 (5,48) | 4,14× |
| Cắt loại 1 | 91,72 (11,52) | 16,04 (1,04) | 175,16 (10,07) | 44,50 (9,25) | 64,12 (5,38) | 1,43× |
| Cắt loại 2 | 87,93 (8,25) | 15,02 (0,27) | 179,01 (2,50) | 39,97 (5,27) | 61,37 (4,69) | 1,43× |

Tìm phân vị là chi phí chung 159,97 µs (8,53), đo riêng. Nếu cộng vào hai trung vị, kéo giãn đạt khoảng 1,91×. Âm bản trực tiếp nhanh hơn tạo rồi tra. Kết quả phụ thuộc phần cứng và tải máy.

## Nghiệm thu và bằng chứng

| Hạng mục | Kết quả |
| --- | --- |
| Trước triển khai | 17/17 kiểm thử M1 đạt trong 7,87 giây. Đã đối chiếu toàn bộ ảnh xám, JSON và biểu đồ M1 |
| Lượt chạy M2 | 206,051 giây, gồm 21,425 giây hiệu chuẩn, 180,286 giây xử lý và ghi bảng, 4,340 giây đo bảng tra |
| [Kiểm thử](../tests/test_m02_point_piecewise.py) | 59/59 đạt, gồm 17 M1 và 42 M2, trong 4,08 giây |
| [Đọc lại đầu ra](../tests/verify_m02.py) | 2.152/2.152 bộ đạt trong 206,823 giây. Đối chiếu trực tiếp ảnh, chỉ số, cờ, mặt nạ, tỷ lệ, ảnh chồng lớp và định danh |
| Notebook 00 và 01 | Nhân mới trong bản sao tạm, 5 ô mã trong 9,009 giây và 13 ô trong 117,526 giây. Bảng M1 trùng từng byte |
| Notebook 02 | Nhân mới, 29 ô mã trong 12,127 giây. Đã chạy cấu hình thứ hai, kiểm tra các lần đổi Gamma, không có ô lỗi |

Đã so khớp SHA-256 trước và sau theo cách băm của M1, sắp xếp đường dẫn rồi băm chuỗi mã nhị phân. Có 2.152 ảnh màu, 6.456 ảnh JPG cả ba dạng và 6.461 tệp M1.

| Phạm vi | SHA-256 trước và sau |
| --- | --- |
| Ảnh màu | `75a73fe586060b5b7986cb38f73225a04e7a77fc49c44fddc173ed94d803fc42` |
| Ba dạng ảnh | `5adae37534436cdd43546d9cae726b997a241c5ec46b6072485e6247be4c707c` |
| Đầu ra M1 | `749ff92dfc1ca223a8de0e785167058607b3a69ed3af3b3f831b6934dae8140d` |

### Tra cứu tệp

Mỗi thư mục `outputs/m02/<nhãn>/<tên gốc gồm đuôi>/` có `02_photo.npy`, `02_roi_mask.png`, `02_leaf_mask.png`, `02_disease_candidate_mask.png`, `02_overlay.png` và `02_metrics.json`. Chỉ năm ảnh đại diện có thêm các bản trung gian. Giữ cùng định danh với M1.

- `quality_comparison.csv` có 49.496 dòng, gồm 23 phương án mỗi ảnh. `gamma_experiments.csv` có 21.520 dòng. `roi_statistics.csv` có 2.152 dòng.
- `lut_benchmark.csv` ghi sáu phép đo. `parameters.json` lưu cấu hình khóa trước đánh giá, `run.json` lưu thông tin lượt chạy và tên năm mẫu, `verification.json` ghi mã băm và sai số.
- Notebook tạo `group_deltas.csv` với 207 dòng so sánh 23 phương án theo chín nhóm, cùng `leaf_review.csv` gồm năm trường hợp cực đoan.

### Khả năng dùng lại

Dùng `m01_quality.read_rgb` lấy màu gốc hoặc gọi `m02_point_piecewise.rgb_gamma(rgb, gamma)` trên kênh Y với tham số đã lưu. Không bắt buộc chuyển dữ liệu màu thành xám. Trước thử nghiệm học máy, chia theo định danh lá hoặc phiên chụp, giữ mọi biến thể của cùng ảnh ở một phía. Hiệu chuẩn lại chỉ trên phần huấn luyện của mỗi lần chia. Tập 431 ảnh đã dùng đánh giá M2 không phải tập kiểm tra mới chưa từng xem.

**Đề xuất cho M3.** So sánh các phương pháp histogram trên cùng ảnh và cùng mặt nạ lá đã rà soát. Theo dõi bão hòa, gân và báo nhầm ở lá khỏe. Giữ riêng ảnh tham chiếu trong tập hiệu chuẩn. Chưa triển khai M3.
