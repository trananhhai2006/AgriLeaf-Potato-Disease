# Module 1 – Image Quality Assessment (Đánh giá chất lượng ảnh)

**Biên bản ngày 19/12/2026 · AgriLeaf · thuật toán 2.1 · Python 3.11.18**

| Hạng mục | Kết quả |
|---|---|
| Kỹ thuật | **PASS**. 158/158 kiểm thử, 2.152 báo cáo giống mốc trước hợp nhất, xác minh M2 và bản kê SHA-256 |
| Giả lập | Đã tính lại 58 dòng thống kê từ đặc trưng giữ riêng, khớp mốc nghiên cứu. Một số mục tiêu chưa đạt |
| Ảnh thật | **PENDING HUMAN REVIEW**. 0/260 phiếu độc lập. Chưa có độ chính xác xác nhận trên ảnh thật |
| Tích hợp | M2 V1 hoạt động với giao diện tương thích. M2 V2 và M3–M7 chưa triển khai |

## Phạm vi và cách sử dụng

`from modules.m01_quality import assess_quality` rồi gọi `assess_quality(rgb, leaf_mask=None, mode="adaptive")`. Nhanh (`fast`) dùng cho xem trước, thích ứng (`adaptive`) để sàng lọc và nghiên cứu (`research`) bổ sung bản đồ, toàn ảnh, vùng lá và chi tiết cục bộ. Mặt nạ không tin cậy trả kết quả toàn khung. Trường chưa tính giữ `None`. Đọc `policy_flags`, `uncertainty` và `review_required` trước khi dùng `recommendations`. Mọi đề xuất đều chưa thực thi.

### Công thức và lựa chọn thuật toán

Ảnh xám 8 bit $Y=⌊(299R+587G+114B+500)/1000⌋$, cường độ $I=Y/255$. Với $N$ điểm ảnh, biểu đồ 256 mức có $p_k=n_k/N$. Dùng $μ=ΣI/N$, $σ²=ΣI²/N−μ²$, $E=−Σ_{p_k>0}p_k log_2(p_k)$ và $G=Σ√{Δ_x²+Δ_y²}/N$. Sai phân tiến bằng 0 theo hướng thiếu láng giềng. Kiểm thử ma trận 4 × 4 và 8 × 8 cùng đối chiếu thư viện giữ nguyên. Xem [lý thuyết](m01/THEORY.md) và [sổ thực hành](../notebooks/01_image_quality.ipynb).

Giữ phương sai Laplacian, năng lượng Sobel, tương phản hiệu dụng, nhiễu Haar, trung vị và độ lệch tuyệt đối trung vị cục bộ, kiểm tra hai đầu bão hòa, tỷ số màu, khối nén, độ dốc chiếu sáng, lượng tin cục bộ và đánh giá biên mặt nạ. Bộ dò mờ chính kết hợp bù năng lượng nhiễu, phân tích đa tỷ lệ và biên. E của V2 làm tham chiếu trong chế độ thích ứng và nghiên cứu, đồng thời là bộ dò nhanh. Bất đồng kích hoạt rà soát. Không thay mô hình, ngưỡng hay quy tắc đã khóa. Điểm tổng thử nghiệm V2 chỉ dùng cho đối chứng. Xem [thuật toán](m01/ALGORITHMS.md).

## Kiểm tra sau hợp nhất

- Đối chứng ban đầu `e4ec202` có 152/152 kiểm thử đạt. Giữ các tình huống cũ, bổ sung sáu trường hợp kiểm tra hồi quy, tham số, đường dẫn và hai chiều bất đồng. `pip check` không báo xung đột.
- Sổ M1 có 88 ô, toàn bộ **41 ô mã** chạy từ nhân mới trong 162,895 giây. Kiểm tra lỗi trong điều khiển tương tác. Chỉ lưu bản có ảnh trong `outputs/m01/assessment/`. Sổ 00 và 02 giữ nguyên. Công cụ chấm mù đã mở ảnh và đổi phiếu thành công, không nhập nhãn.
- Mỗi báo cáo thích ứng khớp tất cả trường của `e4ec202` trừ thời gian. Kiểm tra cả số đo, điểm, cờ, lời giải thích, mặt nạ và thứ tự khuyến nghị. 36 báo cáo của 12 ảnh ở cả ba chế độ khớp theo mã băm. Các bảng đầu ra đọc lại theo mã ảnh duy nhất, từ chối số không hữu hạn. Đối chiếu bốn chỉ số cơ bản với dung sai tuyệt đối 10⁻¹².
- [Kiểm tra M2](../tests/verify_m02.py) đọc lại 2.152 bộ, 23 phương pháp mỗi ảnh và 10 giá trị Gamma. Ảnh xám, ảnh hiệu chỉnh, ba mặt nạ và ảnh chồng lớp khớp chính xác. Sai số lớn nhất của bốn chỉ số là 2,22 × 10⁻¹⁶. Không ghi vào kết quả M2. Mã kiểm tra ảnh đầu vào trước ở M2 chuyển sang `modules/_image.py`, dùng chung và giữ nguyên nội dung.
- SHA-256 khớp **35.087 tệp** trong bản kê, gồm 6.456 ảnh gốc, một tệp giữ thư mục và 28.630 tệp đầu ra. Trong đó có 6.461 đầu ra cơ bản, 9.062 tệp V2, 65 tệp V2.1 và 13.036 tệp M2. Bản sao ZIP bên ngoài dự án đã được đọc lại trước khi di chuyển. SHA-256 bản kê là `523b5fc26df18d7a5a32af8d1b3a3ee06eb1c1be91da50986152d13e30d72147`.
- Tệp cấu hình đóng gói giữ nguyên đối tượng Git `039361fa151c60cdb5c28d7bd98c28aa60521c52`. Mỗi giá trị triển khai khớp cấu hình nghiên cứu, có SHA-256 `00138afff2e93b758a1288b70bf273b181ff2c1beff2996462305cb1a74455e8`. Gói chỉ mang các hệ số cần dùng.

## Dữ liệu thực nghiệm và giới hạn

| Phép kiểm chứng | Kết quả | Phạm vi |
|---|---|---|
| Mờ | Chính xác 98,48%, chuẩn xác 97,55%, nhạy 96,88%, F1 0,9721, diện tích ROC 0,9989 | 2.112 biến thể đơn cũ |
| Muối tiêu | Chuẩn xác và nhạy đều 100% | 3.312 biến thể mới giữ riêng |
| Nhiễu Gaussian | Nhạy 68,06% thích ứng và 93,75% nghiên cứu | Can thiệp đơn mới |
| Chiếu sáng không đều | Nhạy 58,19% | Toàn bộ họ mới giữ riêng |
| Mờ trong tổ hợp | Nhạy 99,60% | Tổ hợp mới giữ riêng |

Bốn trung bình toàn khung là 0,498429, 0,029583, 7,216335 bit và 0,098921. Trong 2.152 ảnh màu có 326 ảnh cần rà soát, 1.595 đề xuất giữ nguyên, 116 mặt nạ cần kiểm tra. Dấu mã hóa JPEG xuất hiện ở 2.041 ảnh nhưng chỉ 25 ca thỏa điều kiện rà nén. Số cờ mờ lịch sử là 104, 111 và 0. Có 112 bất đồng giữa hai bộ dò khi tính trực tiếp, trong đó một ảnh sát ngưỡng khác bảng V2 khoảng 3,1 × 10⁻¹⁵. Tất cả 112 đã được chuyển vào hàng đợi trước hợp nhất. Không được suy ra ảnh gốc đều rõ nét.

Đợt này kiểm tra lại kết quả nghiên cứu từ bảng đặc trưng, không chạy lại khâu hiệu chuẩn hay tạo lại toàn bộ biến thể. Xem [nguồn số liệu, lịch sử và cách khôi phục](m01/EXPERIMENTS.md), [giới hạn](m01/LIMITATIONS.md), [chấm mù](m01/ANNOTATION_GUIDELINE.md) và [106 câu vấn đáp](m01/VAN_DAP.md).

## Hiệu năng và bàn giao

Trên cùng 12 ảnh lặp bốn lượt, trung vị trước → sau theo ms/ảnh là 4,319 → 4,323 cho nhanh, 12,912 → 12,981 cho thích ứng và 54,049 → 53,488 cho nghiên cứu. Đỉnh bộ nhớ tiến trình đo giảm từ 147,17 xuống 93,08 MiB. Chạy lô 2.152 ảnh với hai luồng mất 42,487 giây, đỉnh lấy mẫu 128,24 MiB. Xem [phép đo và phạm vi so sánh](m01/PERFORMANCE.md).

Dùng [hướng dẫn tích hợp M2](m01/INTEGRATION_GUIDE.md) để đánh giá trước và sau với cùng mặt nạ, cấu hình, định danh và ảnh màu. Ưu tiên kiểm tra 116 mặt nạ, 112 ca bất đồng và nhiễu trước khi thử Gamma. Không tự động cân bằng trắng, làm nét hay xóa ảnh.

## Sơ đồ phụ thuộc và thay đổi tệp

Trước hợp nhất, M2 và sổ 00 đọc M1 cơ bản. Phiên bản nâng cao gọi M1 cơ bản và hàm kiểm tra ảnh của M2. Bản 2.1 còn nạp phụ thuộc hiệu chuẩn, lưu trữ và dữ liệu nghiên cứu khi đánh giá một ảnh. Các sổ và kiểm thử nhập trực tiếp từng mốc. Sau hợp nhất, quan hệ phụ thuộc chính là

```text
M2 V1, sổ 00/02, ứng dụng → modules.m01_quality → m01_core → _image
                                              ↘ configs/m01_quality.json
Sổ 01, kiểm thử → API và hàm nội bộ cần kiểm chứng
Thực nghiệm → API, m01_core và các bảng đối chứng cục bộ
```

Không còn phụ thuộc từ API vào M2 hoặc thư mục thực nghiệm. Chỉ giữ một lần tính bốn chỉ số và dùng lại biểu đồ trong mỗi ảnh. Các phép thử thay thế và bộ phân loại V2 đã ra khỏi đường chạy chính. Không loại thuật toán đã chọn. Các tập lệnh lịch sử dùng lại qua tag, tránh giữ thêm bản sao trong nhánh chính.

| Phạm vi Git | Trước | Sau |
|---|---:|---:|
| Tệp theo dõi | 74 | 64 |
| Tệp Python | 36 | 37 |
| Dòng Python gồm kiểm thử, chú thích, dòng trống | 4956 | 3799 |
| Dòng trong `modules/` | 3.675 | 1.627 |
| Dòng M1 trong `modules/` | 3.136 | 1.082 |
| Dòng thực nghiệm riêng | 0 | 1053 |
| Sổ trong `notebooks/` | 10 | 3 |
| Tài liệu Markdown trong `docs/` | 14 | 10 |

Đếm bằng `splitlines()` trên tệp Python trong Git. Không tính ảnh, môi trường hay đầu ra cục bộ. Giữ `modules/m01_quality.py`, `notebooks/01_image_quality.ipynb` và biên bản này làm đích hợp nhất. Hai thư mục dữ liệu `outputs/m01_v2` và `outputs/m01_v21` chuyển vào `outputs/research/m01/` với tên `v2` và `v21`. Bản cơ bản ở nguyên vị trí để M2 đọc, chỉ sao chép bảng nhỏ và chuyển sổ kiểm tra cũ vào `v1`.

### Danh sách đường dẫn cũ đã rời nhánh chính

Mỗi dòng dưới đây chỉ rõ nơi còn giữ chức năng. Với tập lệnh chỉ phục vụ tái tạo nghiên cứu, mã nguyên bản lấy từ tag `m01-v2.1-before-consolidation` bằng `experiments/m01/reproduce.py`. Các nội dung không còn bản riêng vẫn có trong lịch sử.

| Đường dẫn trước | Đích hoặc cách khôi phục |
|---|---|
| `configs/m01_v21.json` | configs/m01_quality.json |
| `docs/M01_ANNOTATION_GUIDELINE.md` | docs/m01/ANNOTATION_GUIDELINE.md |
| `docs/M01_QUALITY_METRICS.md` | docs/m01/THEORY.md |
| `docs/M01_V1_V2_COMPARISON.md` | docs/m01/EXPERIMENTS.md |
| `docs/M01_V1_V2_V21_COMPARISON.md` | docs/m01/EXPERIMENTS.md |
| `docs/M01_V21_ALGORITHMS.md` | docs/m01/ALGORITHMS.md |
| `docs/M01_V21_LIMITATIONS.md` | docs/m01/LIMITATIONS.md |
| `docs/M01_V21_M02_HANDOFF.md` | docs/m01/INTEGRATION_GUIDE.md |
| `docs/M01_V21_PERFORMANCE.md` | docs/m01/PERFORMANCE.md |
| `docs/M01_V21_VAN_DAP.md` | docs/m01/VAN_DAP.md |
| `docs/M01_V2_VAN_DAP.md` | docs/m01/VAN_DAP.md |
| `docs/MODULE_01_V21_ACCEPTANCE.md` | docs/m01/EXPERIMENTS.md và docs/MODULE_01_ACCEPTANCE.md |
| `docs/MODULE_01_V2_ACCEPTANCE.md` | docs/m01/EXPERIMENTS.md và docs/MODULE_01_ACCEPTANCE.md |
| `modules/m01_quality_calibration.py` | experiments/m01/calibration.py |
| `modules/m01_quality_metrics.py` | m01_core/advanced_metrics.py |
| `modules/m01_quality_policy.py` | m01_core/quality_policy.py, experiments/m01/reference.py |
| `modules/m01_quality_v2.py` | m01_core/mask_quality.py, experiments/m01/reference.py |
| `modules/m01_quality_v21.py` | modules/m01_quality.py, m01_core/sharpness.py |
| `modules/m01_v21_calibration.py` | m01_core/config.py, experiments/m01/calibration.py và tag |
| `modules/m01_v21_collect.py` | Tái lập từ tag, không dùng khi đánh giá một ảnh |
| `modules/m01_v21_data.py` | experiments/m01/variants.py |
| `modules/m01_v21_evaluation.py` | Tái lập từ tag, không dùng khi đánh giá một ảnh |
| `modules/m01_v21_experiment.py` | experiments/m01/run.py và tag |
| `modules/m01_v21_features.py` | m01_core/features.py, m01_core/sharpness.py |
| `modules/m01_v21_illumination.py` | m01_core/illumination.py |
| `modules/m01_v21_noise.py` | m01_core/noise.py |
| `modules/m01_v21_performance.py` | experiments/m01/benchmark.py và tag |
| `modules/m01_v21_policy.py` | m01_core/quality_policy.py |
| `modules/m01_v21_spatial.py` | Tái lập từ tag, không dùng khi đánh giá một ảnh |
| `modules/m01_v2_blur_study.py` | Tái lập từ tag, không dùng khi đánh giá một ảnh |
| `modules/m01_v2_evaluation.py` | experiments/m01/calibration.py và tag |
| `modules/m01_v2_experiment.py` | experiments/m01/baseline.py và tag |
| `modules/m01_v2_reports.py` | Tái lập từ tag, không dùng khi đánh giá một ảnh |
| `modules/m01_v2_review.py` | experiments/m01/review.py |
| `notebooks/01_v21_final_evaluation.ipynb` | notebooks/01_image_quality.ipynb |
| `notebooks/01_v21_illumination_optimization.ipynb` | notebooks/01_image_quality.ipynb |
| `notebooks/01_v21_mixed_degradation.ipynb` | notebooks/01_image_quality.ipynb |
| `notebooks/01_v21_noise_optimization.ipynb` | notebooks/01_image_quality.ipynb |
| `notebooks/01_v2_advanced_quality.ipynb` | notebooks/01_image_quality.ipynb |
| `notebooks/01_v2_manual_review.ipynb` | experiments/m01/review_widget.py |
| `notebooks/01_v2_quality_evaluation.ipynb` | notebooks/01_image_quality.ipynb |
| `tests/run_m01_v21_notebooks.py` | tests/run_notebooks.py m01 |
| `tests/run_m01_v2_notebooks.py` | tests/run_notebooks.py m01 |
| `tests/test_m01_quality_v2.py` | tests/test_m01_reference.py |
| `tests/test_m01_quality_v21.py` | tests/test_m01_detection.py |
| `tests/verify_m01_v2.py` | tests/verify_m01.py và tag |
| `tests/verify_m01_v21.py` | tests/verify_m01.py và tag |
