# Nghiệm thu M1 V2 · Đánh giá chất lượng ảnh nâng cao

Ngày chạy 19/12/2026 trên máy dự án. Mốc trước khi nâng cấp gồm [M1 V1](MODULE_01_ACCEPTANCE.md) tại `ea2c855` và [M2 V1](MODULE_02_ACCEPTANCE.md) tại `c1b5af7`.

| Hạng mục | Trạng thái và bằng chứng |
|---|---|
| Kỹ thuật | **PASS** · 2.152 ảnh, 8.608 tệp JSON và 410 bộ bản đồ đã đọc lại, 113 kiểm thử đạt |
| Giả lập | 4.608 biến thể của 128 ảnh gốc, 12 loại × 3 mức, không trùng ảnh nguồn giữa hai tập |
| Ảnh thật | **PENDING HUMAN REVIEW** · 260 ảnh chờ chấm, chưa có nhãn độc lập. Độ chính xác trên ảnh thật chưa xác minh |
| Phạm vi | Chỉ nâng cấp M1. Không thay M1 V1, M2 V1, không huấn luyện mô hình, không thực thi bộ lọc theo khuyến nghị |

Đã đối chiếu [đề cương bài tập lớn](https://drive.google.com/file/d/1syymwY2lAI--56JtrBDTkfwoUuhKSQj5/view) và [phiếu thực hành CSE456](https://drive.google.com/file/d/1e0al78PAd5idjJDQONq6LFI_I4Z0UsPO/view). Giữ bốn chỉ số, quy ước thang xám, sai phân biên và ví dụ hộp trắng. Không phát hiện yêu cầu xung đột. Đo trong lá, bản đồ, giả lập, điểm thử nghiệm và bộ điều phối là phần mở rộng. Xem [công thức](M01_QUALITY_METRICS.md), [so sánh và phân tích thất bại](M01_V1_V2_COMPARISON.md) và [55 câu vấn đáp](M01_V2_VAN_DAP.md).

## Chạy lại từ thư mục gốc

Cần có dữ liệu gốc gồm ba bộ màu, xám và tách nền, cùng đầu ra đã nghiệm thu trong `outputs/m01` và `outputs/m02`. Dùng bản sao riêng nếu muốn giữ cả lượt chạy V2 hiện tại. Lệnh hiệu chuẩn ghi lại cấu hình V2, lệnh lập báo cáo ghi lại bảng và kết quả V2. Sao lưu tệp nhãn trước khi thay đổi mẫu rà soát. Không chạy lại các sổ V1 để kiểm tra V2.

```powershell
conda activate agrileaf
python -m pip install -r requirements.txt
python -m pip check
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -m pytest -q
python tests/verify_m01_v2.py --snapshot
python -m modules.m01_v2_experiment extract --workers 2
python -m modules.m01_v2_experiment fit --workers 2
python -m modules.m01_v2_experiment evaluate --workers 2
python -m modules.m01_v2_experiment report
python -m modules.m01_v2_blur_study
python -m modules.m01_v2_experiment benchmark
python tests/verify_m01_v2.py
python tests/run_m01_v2_notebooks.py
```

Dùng nhân Jupyter `agrileaf` đã đăng ký theo README. Lệnh cuối khởi động một nhân riêng mỗi sổ và lưu bản có hình vào thư mục đầu ra. Để tương tác, chạy `python -m jupyter lab` rồi mở sổ tương ứng trong `notebooks`. Mở cục bộ trên máy tin cậy. Jupyter cảnh báo giao tiếp TCP với nhân chưa mã hóa. Không chia sẻ cổng hay tệp kết nối.

Các bước theo thứ tự là lập danh mục băm, trích chỉ số, tạo biến thể hiệu chuẩn và khóa cấu hình, tạo biến thể giữ riêng, xuất báo cáo, nghiên cứu 104 ảnh, đo hiệu năng và kiểm tra. Danh mục đã tồn tại sẽ được đối chiếu, không tự thay thế. Nếu chỉ cần kiểm tra bộ kết quả hiện có, dùng hai lệnh kiểm tra cuối và bộ kiểm thử. Giữ Python ở chế độ thông thường để các câu lệnh kiểm tra `assert` có hiệu lực.

## Dữ liệu và kiểm tra tính đúng

- 1.000 ảnh đốm vòng, 1.000 ảnh mốc sương và 152 ảnh lá khỏe. Cả 2.152 ảnh màu có kích thước 256 × 256 × 3. Tách theo định danh V1 trước khi tạo biến thể. 431 ảnh giữ riêng đã từng được khảo sát.
- Kết quả SHA-256 trước và sau trùng từng đường dẫn, kích thước và nội dung của **25.954 tệp**. Có 6.456 ảnh gốc và một tệp giữ thư mục, 6.461 tệp M1 và 13.036 tệp M2. Các danh mục nằm tại `sha256_raw.csv`, `sha256_m01.csv`, `sha256_m02.csv`.
- SHA-256 của cấu hình khóa là `3e2c9c12fe5cc5aa869d6c99d7658a2836095b4fe40523015934655d16ece434`. Kiểm tra lại trước khi chạy tập giữ riêng. Hạt giống 45601. Các ảnh giả lập chỉ tạo khi dùng.
- Đối chiếu bốn chỉ số toàn khung với CSV V1 trùng chính xác từng ảnh. Khi tính lại bằng công thức độc lập, sai số tuyệt đối lớn nhất của phương sai là 2,43 × 10⁻¹⁶ và Tenengrad là 1,11 × 10⁻¹⁶. Giá trị trung bình, lượng tin, G, tương phản hiệu dụng và phương sai Laplacian có sai số 0. So sánh trực tiếp ba bản đồ đạo hàm NumPy với OpenCV trên 12 ảnh cho sai số tối đa 8,88 × 10⁻¹⁶.
- Đã xử lý sai số độ lệch chuẩn rất nhỏ trên ảnh hằng để tránh chia sai. Đã tách bộ đếm cờ khỏi các cờ logic sau khi kiểm tra đọc lại phát hiện sai kiểu. Bộ xác minh kiểm tra cả chỉ số trong lá, định danh, cấu hình, tách tập, đề xuất, mã ảnh của phiếu và trung vị sáu bản đồ.
- Trước nâng cấp, 59/59 kiểm thử cũ đạt. Lần kiểm tra cuối có 113/113 đạt trong 3,15 giây, gồm 54 kiểm thử bổ sung. Kiểm tra phụ thuộc không có lỗi. Không thay mã hoặc sổ V1.

## Kết quả trên ảnh thật

| Trung bình theo ảnh | Toàn khung | Trong mặt nạ lá |
|---|---:|---:|
| Độ sáng | 0,498429 | 0,443775 |
| Phương sai | 0,029583 | 0,022288 |
| Lượng tin, bit | 7,216335 | 7,127482 |
| Độ lớn biến thiên G | 0,098921 | 0,121487 |
| Tương phản hiệu dụng | 0,169334 | 0,145688 |
| Phương sai Laplacian | 0,085337 | 0,112865 |
| Tenengrad | 0,212576 | 0,280296 |
| Ước lượng nhiễu Haar | 0,031319 | 0,046722 |
| Ước lượng nhiễu trên vùng ít biến thiên | 0,015697 | 0,033565 |
| Chênh sáng tần số thấp | 0,317795 | 0,174634 |
| Tỷ lệ gần đen | 0,1218% | 0,0534% |
| Tỷ lệ gần trắng | 0,0250% | 0,0187% |

Trung bình các trung vị cục bộ là 0,447181 cho độ sáng, 0,117589 cho G và 6,623661 bit cho lượng tin. Trong lá, độ sáng thấp hơn nhưng G cao hơn. Số liệu vùng lá gồm cả 116 mặt nạ bị nghi ngờ để phục vụ điều tra. 2.036 mặt nạ còn lại chỉ đạt kiểm tra sơ bộ. Không coi chênh lệch này là bằng chứng nền luôn làm ảnh tốt hoặc xấu đi.

V2 có 547 ảnh với ít nhất một trong 11 cờ chất lượng. Tính cả nghi vấn mặt nạ, có 583 ảnh chưa chắc chắn, gồm 277 ca cần rà soát và 306 ca chỉ có đề xuất thử xử lý. 1.569 ảnh được đề nghị giữ nguyên. Số ảnh có đề xuất M2 / M3 / M4 / M5 / M6 lần lượt là 302 / 128 / 85 / 0 / 88. Các đích có thể chồng lặp. Không có bằng chứng tuần hoàn để đề xuất M5. Không tự động thay đổi ảnh.

Trong 104 ca nghi mờ V1, 103 thuộc lớp mốc sương. V2 vẫn có 103 trong 111 ca, nhưng chỉ 63 ảnh được cả hai phiên bản đánh dấu. Giữ quy tắc E cho thử nghiệm vì đạt độ chính xác cân bằng cao nhất khi hiệu chuẩn mờ giả lập. Trên biến thể đơn giữ riêng, chỉ số này tăng từ 85,32% lên 90,77%. Kết quả này không xác minh nguyên nhân mất nét trên ảnh thật. [Báo cáo so sánh](M01_V1_V2_COMPARISON.md) có bảng ngưỡng, thử nghiệm loại bỏ và các trường hợp bỏ sót.

## Máy và chi phí thực nghiệm

Intel Core i3-10100F, RAM vật lý 7,87 GiB, còn khoảng 0,75 GiB lúc bắt đầu trích số liệu. Hai luồng xử lý ảnh, một luồng OpenCV, giới hạn luồng đại số tuyến tính. Python 3.11.18, NumPy 2.4.6, OpenCV 5.1.0, pandas 3.1.2, môi trường Conda `agrileaf`. Không dùng GPU. Đo bộ nhớ tiến trình cư trú bằng `psutil`, đỉnh lấy mẫu có thể bỏ qua các đợt cấp phát ngắn.

| Công đoạn | Giây thực đo | Đỉnh bộ nhớ tiến trình, MiB |
|---|---:|---:|
| Trích và đối chiếu 2.152 ảnh | 141,638 | 128,90 |
| Tạo và đo 2.304 biến thể hiệu chuẩn | 67,540 | 119,70 |
| Tạo và đo 2.304 biến thể giữ riêng | 68,027 | 114,15 |
| Lập bảng và xuất kết quả | 44,158 | 169,63 |
| Nghiên cứu ghép 104 cặp | 26,825 | Chưa đo riêng |
| Đọc lại, xác minh và so SHA-256 | 152,847 | 185,29 |

Thời gian mỗi tác vụ trích ảnh trung vị 118,10 ms, trung bình 130,32 ms. Tổng thời gian đọc cộng theo các luồng là 61,947 giây, có chồng lặp. Ghi bảng trích mất 0,390 giây. Riêng xuất kết quả là 39,696 giây nằm trong 44,158 giây báo cáo. Các số đo theo công đoạn chưa gồm thời gian mở Python, chạy sổ và đo hiệu năng.

Trên 12 ảnh hiệu chuẩn × 5 lượt, ba đạo hàm NumPy mất 8,579 ms mỗi ảnh, OpenCV 1,551 ms, nhanh khoảng 5,53 lần. Đọc RGB mất 1,270 ms, thử đọc và ghi JSON mất 4,194 ms. Đọc kèm trích đặc trưng tuần tự mất 98,214 ms, hai luồng mất 95,930 ms, khoảng tứ phân vị là 13,589 và 40,082 ms. Biến động lớn nên chưa kết luận xử lý song song luôn nhanh hơn. Xem `benchmark.csv` để tra từng phép đo.

## Kiểm tra sổ Jupyter

| Sổ | Ô mã đã chạy từ nhân mới | Giây cho phiên |
|---|---:|---:|
| [Phép đo và điều chỉnh trực tiếp](../notebooks/01_v2_advanced_quality.ipynb) | 13/13 | 126,486 |
| [Rà soát mù](../notebooks/01_v2_manual_review.ipynb) | 3/3 | 1,839 |
| [Đánh giá và vấn đáp](../notebooks/01_v2_quality_evaluation.ipynb) | 16/16 | 7,747 |

Cả ba nhân chạy đủ thứ tự và không có lỗi ô mã. Thời gian phiên gồm cả khởi động và kết thúc nhân. Sổ có điều khiển tương tác có độ trễ lớn sau khi chạy ô cuối trên Windows. Sau một lần gặp lỗi kết nối ZeroMQ lúc đóng nhân, chương trình kiểm tra dùng vòng lặp bất đồng bộ hỗ trợ bộ chọn trên Windows. Phiên cuối không tái hiện lỗi đó. Đã kiểm tra đổi phương pháp đo nét, điều hướng ảnh và giữ nguyên phiếu khi chưa nhấn lưu. Các điều khiển chỉ thay đổi phần hiển thị, trừ nút lưu nhãn trong sổ rà soát.

## Tệp bàn giao

Mã trong `modules/` gồm bốn tệp `m01_quality_{v2,metrics,calibration,policy}.py` và năm tệp `m01_v2_{experiment,evaluation,reports,blur_study,review}.py`. Bốn nhóm kiểm thử trong `tests/test_m01_quality_*.py` cùng hai chương trình kiểm tra lại dữ liệu và sổ.

Mỗi thư mục `outputs/m01_v2/<nhãn>/<tên ảnh gồm đuôi>/` chứa `01_v2_metrics.json`, `01_v2_quality_report.json`, `01_v2_recommendation.json`, `01_v2_review_status.json`. Có thêm `quality_maps.npz` cho hợp của ảnh mẫu, ảnh trong phiếu và ảnh cần rà soát. Mở bằng `np.load(path, allow_pickle=False)`.

| Nội dung | Tệp chính dưới `outputs/m01_v2/` |
|---|---|
| Số liệu, phân vị và phân nhóm | `quality_metrics.csv`, `quality_statistics.csv`, `quality_by_class.csv`, `quality_by_scope.csv` |
| Điều tra | `blur_analysis.csv`, `blur_groups.csv`, `blur_matched.csv`, `noise_analysis.csv`, `illumination_analysis.csv`, `mask_sensitivity.csv`, `window_stability.csv` |
| Hiệu chuẩn và đánh giá | `synthetic_validation.csv`, `synthetic_classification.csv`, `calibration_results.csv`, `threshold_sensitivity.csv`, `v1_v2_comparison.csv`, `ablation_results.csv` |
| Điều phối và rà soát | `recommendations.csv`, `manual_review_manifest.csv`, `manual_quality_labels.csv` |
| Tái lập | `parameters.json`, `parameters.sha256`, `benchmark.csv`, `run.json`, `verification.json`, `notebook_checks.json` |

Bản đầy đủ của sổ, dữ liệu và phiếu đánh giá ở máy cục bộ. Bản Git không chứa ảnh nhúng hay thông tin người chấm. [Hướng dẫn rà soát](M01_ANNOTATION_GUIDELINE.md) quy định cách xử lý trường hợp không chắc chắn và tránh thiên lệch.

## Đề xuất cho M2 V2

Ưu tiên kiểm tra lại đường bao của 116 ca, nhất là năm mặt nạ cực đoan. Khi mặt nạ chưa đáng tin, giữ số liệu toàn khung và yêu cầu kiểm tra trước khi chọn tham số theo lá. Đối chiếu Gamma trên ảnh gốc với thay đổi hai đuôi sáng tối và màu trong lá. Giữ nguyên khi mất chi tiết hoặc phát sinh cờ mới. Thu thập ảnh chụp độc lập và nhãn thật trước khi dùng điểm thử nghiệm để tự động chọn xử lý. Chưa triển khai các thay đổi này.
