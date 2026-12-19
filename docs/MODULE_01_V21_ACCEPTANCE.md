# Nghiệm thu M1 V2.1 · Phát hiện suy giảm và hiệu năng

Lượt chạy ngày 19/12/2026 trong môi trường `agrileaf` trên máy dự án. Mốc bảo toàn là M1 V1 `ea2c855`, M2 V1 `c1b5af7` và M1 V2 `514e2ed`.

| Hạng mục | Kết luận |
|---|---|
| Nghiệm thu kỹ thuật | **PASS** · 152/152 kiểm thử, 2.152 ảnh, 4 sổ mới, đối chiếu băm và đọc lại đầu ra |
| Kiểm chứng giả lập | Đã tái tạo 4.608 biến thể V2 và tạo 6.624 biến thể mới. Đo riêng hai họ giữ riêng |
| Mục tiêu nghiên cứu | Đạt một phần. Xung và mờ đạt trên biến thể mới. Nhiễu nhẹ và chiếu sáng chưa đạt đồng đều |
| Kiểm chứng ảnh thật | **PENDING HUMAN REVIEW** · 0/260 phiếu. Các chỉ số xác nhận đúng sai trên ảnh thật chưa có |
| Tích hợp | Có API và quy tắc đề xuất. Chưa triển khai M2 V2, M3–M7 hoặc học sâu |

## Kết quả chính

| Mục tiêu | Đo trên phần giữ riêng | Kết luận |
|---|---|---|
| Xung, chuẩn xác ≥80% và nhạy ≥90% | 100% và 100% trên 3.312 biến thể mới, có 288 ca xung | Đạt với mô hình xung thử nghiệm |
| Gaussian, nhạy ≥85%, chuẩn xác ≥80% | Trên ca đơn mới, thích ứng 68,06% và 82,35%. Nghiên cứu 93,75% và 86,54% | Chỉ nghiên cứu đạt trên ca đơn. Khi gộp các tổ hợp, độ nhạy còn 60,88% và 70,25% |
| Chiếu sáng, nhạy ≥80%, chuẩn xác ≥75% | 58,19% và 65,57% trên toàn bộ họ mới | Chưa đạt |
| Mờ đơn, F1 ≥0,85, diện tích ROC khoảng 0,97 | Kịch bản V2 đạt 0,9721 và 0,9989. Kịch bản mới đạt 0,9920 và 1,0000 | Đạt đối với can thiệp giả lập |
| Mờ hỗn hợp, nhạy ≥80% | 123/128 ca từng bị bỏ sót. Trên tổ hợp mới, nhạy 99,60%, chuẩn xác 98,05%, F1 0,9882 | Đạt đối với can thiệp giả lập |
| Thích ứng giảm thời gian ít nhất 50% so với API V2 | Từ 89,065 xuống 19,366 ms, giảm 78,26% trên cùng ảnh | Đạt trong lần đo |
| Chênh F1 trung bình thích ứng và nghiên cứu ≤0,02 | 0,7466 và 0,7541 trên chín nhãn mới, chênh 0,00755 | Đạt trung bình nhưng nhánh rút gọn bỏ thêm 81 nhãn nhiễu đúng |
| Trung vị tính thuần nhanh / thích ứng / nghiên cứu | 6,418 / 19,366 / 76,219 ms | Đạt các mốc 10 / 40 / 80 ms. Nhanh kèm đọc ghi là 10,595 ms |

Giữ nguyên phương pháp E của V2 làm đối chứng. Chọn MAD cục bộ cho xung, dải cosin kết hợp Haar và khối phẳng cho hạt, xu thế giữa vùng cho chiếu sáng, bù nhiễu kết hợp nhiều tỷ lệ và đặc trưng biên cho mờ. Xem [thuật toán và ngưỡng](M01_V21_ALGORITHMS.md), [phép loại bỏ và hai họ đánh giá](M01_V1_V2_V21_COMPARISON.md), [hiệu năng](M01_V21_PERFORMANCE.md) và [các thất bại](M01_V21_LIMITATIONS.md).

## Ảnh nguồn và điều phối

Đã xử lý 2.152 ảnh màu bằng chế độ thích ứng trong 46,254 giây ở hai luồng, đỉnh bộ nhớ tiến trình 180,88 MiB. Bốn chỉ số toàn khung trùng tuyệt đối với V1 từng ảnh. Có 112 ảnh tối, 106 sáng, 102 tương phản thấp, 100 ít thông tin, 41 có dấu bão hòa, 87 có dấu chiếu sáng không đều, 6 có dấu lệch màu, 1 có dấu nhiễu hạt, không ảnh nào vượt ngưỡng xung hoặc mờ mới.

Có 2.041 tín hiệu JPEG trên các ảnh vốn đã nén. Lượt thử đầu chuyển 2.116 ảnh đi xem lại. Sau khi quan sát điểm bất hợp lý này, tách tín hiệu khỏi hành động và giữ P99 khối V2 cho điều phối. Không đổi bộ dò hoặc điểm cắt đã khóa. Vẫn có 2.080 ảnh với tín hiệu thô, trong đó 406 ảnh nhiều tín hiệu. Khi chỉ xét các cờ điều phối, 439 ảnh có cờ, trong đó 110 ảnh nhiều cờ. Quyết định còn xét mặt nạ, vùng sát ngưỡng và bất đồng mờ.

- 1.595 ảnh đề xuất giữ nguyên, 326 cần rà soát và 231 chỉ có đề xuất thử xử lý.
- Có 386 đề xuất M2, 189 M3, 1 M4, 0 M5, 0 M6 tính theo ảnh. Các đích có giao nhau. Không gọi bộ lọc.
- Nhánh theo dải tần, biên, màu và phân tích vùng chạy 2.152 lần. Kiểm tra xung tại cực trị chạy 1.001 lần. Không có ảnh gốc thỏa đường tắt riêng cho nhiễu Gaussian. Thích ứng bỏ các bản đồ dày và nhóm trường sáng đối chứng.
- 116 mặt nạ cần kiểm tra, gồm ba trường hợp dưới 10% diện tích và hai mặt nạ kín khung. Không sửa mặt nạ V1. Phân tích tiếp 103 ca mốc sương V1 bằng bảng riêng. Không kết luận chúng là báo nhầm.

## Kiểm tra tái lập

Trước khi lập trình, 113 kiểm thử cũ đạt, môi trường không có phụ thuộc hỏng. Đã đọc và đối chiếu tài liệu, các sổ V1, V2 và đầu ra cũ. Mã đo mới không thay đổi các mô-đun trước đó. Không cần thêm thư viện. Các bản ghi JSON dùng giá trị trống rõ ràng cho đại lượng không tính được. Chế độ nhanh có ba nhãn chưa đo trong chín loại can thiệp.

- Mã SHA-256 của `parameters.json` đã khóa là `00138afff2e93b758a1288b70bf273b181ff2c1beff2996462305cb1a74455e8`. Khớp lại trên phần hiệu chuẩn trong bộ nhớ cho kết quả trùng cấu hình. Bản chạy gọn ở [configs/m01_v21.json](../configs/m01_v21.json).
- Không có mã nguồn chung giữa hiệu chuẩn và giữ riêng. Có 1.721 ảnh hiệu chuẩn và 431 ảnh giữ riêng cũ, chưa có kho ảnh ngoài độc lập. Tên bảng đánh giá mới là `held_source_evaluation.csv`.
- Đã xác minh lại 2.152 dòng JSON, số bước và lý do ở bảng đề xuất, chỉ số V1, ma trận nhầm lẫn, 105 biến thể tái tạo theo họ, loại và mức, 315 lượt gọi API từ cấu hình đóng gói. So sánh từng tệp theo SHA-256 đạt 6.457 tệp gốc gồm 6.456 ảnh và một tệp giữ thư mục, 6.461 tệp M1 V1, 9.062 tệp M1 V2 và 13.036 tệp M2 V1. Tổng 35.016 tệp giữ nguyên.
- 152 kiểm thử đạt gồm 113 cũ và 39 bổ sung. Đã sửa lỗi hiển thị dấu tiếng Việt ở chuỗi giải thích JPEG, kiểm tra lại lý do giữa CSV và JSON. Kiểm tra phụ thuộc đạt.

| Sổ chạy từ nhân mới | Ô mã | Thời gian cả phiên |
|---|---:|---:|
| [Nhiễu](../notebooks/01_v21_noise_optimization.ipynb) | 5/5 | 10,988 giây |
| [Chiếu sáng](../notebooks/01_v21_illumination_optimization.ipynb) | 5/5 | 15,153 giây |
| [Hỗn hợp và điều chỉnh trực tiếp](../notebooks/01_v21_mixed_degradation.ipynb) | 6/6 | 156,861 giây |
| [Đánh giá cuối](../notebooks/01_v21_final_evaluation.ipynb) | 6/6 | 21,608 giây |

Không có lỗi ô mã hoặc đầu ra điều khiển. Phiên hỗn hợp có độ trễ lớn ở bước đóng nhân trên Windows. Jupyter thông báo kết nối TCP với nhân không mã hóa, chỉ sử dụng trên máy cục bộ tin cậy. Các sổ trên Git không có đầu ra hoặc ảnh nhúng. Bản đầy đủ lưu cục bộ.

## Lệnh tái lập

Từ thư mục gốc với dữ liệu và ba bộ kết quả đã nghiệm thu. Không chạy lại lệnh xuất của phiên bản cũ. Muốn bảo toàn một lần thí nghiệm V2.1 đã có, lưu riêng thư mục V2.1 trước khi tái lập. Các lệnh sau ghi lại kết quả V2.1. Danh mục băm đã có được kiểm tra thay vì tạo lại.

```powershell
conda activate agrileaf
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -m pip check
python -m pytest -q
python tests/verify_m01_v21.py --snapshot
python -m modules.m01_v21_collect fit
python -m modules.m01_v21_spatial fit
python -m modules.m01_v21_calibration
python -m modules.m01_v21_collect hold
python -m modules.m01_v21_spatial hold
python -m modules.m01_v21_evaluation
python -m modules.m01_v21_experiment
python -m modules.m01_v21_performance
python tests/run_m01_v21_notebooks.py
python tests/verify_m01_v21.py
```

Dùng nhân `agrileaf` đã đăng ký. Không bật chế độ bỏ qua `assert`. Để kiểm tra kết quả hiện có chỉ cần kiểm thử, chạy sổ và xác minh. Mã băm khóa phụ thuộc biểu diễn JSON, phiên bản thư viện và sai số phép tối ưu. Khi chuyển môi trường, dùng cấu hình đóng gói để đối chiếu trước. Thời gian và RSS có thể thay đổi.

## Bàn giao

Đầu ra tại `outputs/m01_v21/` gồm các bảng đã yêu cầu, cấu hình, dấu khóa, danh mục băm, nhật ký, báo cáo theo ảnh dạng `reports.jsonl`, hồ sơ nghiên cứu năm ảnh, ma trận dự đoán và bốn sổ đã thực thi. Không lưu toàn bộ biến thể ảnh. Không đưa các tệp dữ liệu này lên Git.

- [Hướng dẫn tích hợp và danh sách cần kiểm tra dành cho M2 V2](M01_V21_M02_HANDOFF.md)
- [42 câu vấn đáp bổ sung](M01_V21_VAN_DAP.md)
- [Hướng dẫn chấm độc lập](M01_ANNOTATION_GUIDELINE.md)

Chưa có bằng chứng để tự động thay cờ mờ V2 trên ảnh thật. Khuyến nghị tích hợp V2.1 ở chế độ tư vấn, giữ thông tin V2 và kiểm tra nhiễu bằng chế độ nghiên cứu trước khi chấp nhận hiệu chỉnh.
