# Nghiệm thu Module 2 · Hiệu chỉnh quang học và phân vùng nghi tổn thương

**20/12/2026 · Thuật toán 2.0 · AgriLeaf**. Lượt xử lý bắt đầu ngày 19/12 trên máy dự án. Nguồn trước nâng cấp và biên bản V1 có thể đọc bằng `git show m02-v1-before-upgrade:docs/MODULE_02_ACCEPTANCE.md`. Thẻ trỏ đến `5864c383d2db0d0f9d76776a8e3c0ed325067861`.

| Hạng mục | Kết luận |
|---|---|
| Nghiệm thu kỹ thuật | **PASS**. Đủ 2.152 bộ kết quả, 182 kiểm thử đạt, sổ chạy từ nhân mới |
| Đối chiếu mặt nạ lá | Đã đo trên 248 cặp. Điểm chung tăng, cả ba chỉ số giảm trên 47 cặp giữ riêng |
| Kiểm chứng tổn thương | **PENDING HUMAN ANNOTATION**. 0/150 ảnh có nhãn độc lập |
| Mục tiêu nghiên cứu | Đạt mục tiêu thăm dò ở nhóm khỏe và hình học. Chưa chứng minh khả năng giữ tổn thương thật hoặc ưu thế trên nguồn mới |

## Phạm vi, kiến trúc và bảo toàn

Một hàm [process_image](../modules/m02_point_piecewise.py), [lõi nội bộ](../modules/m02_core/), [cấu hình](../configs/m02_processing.json), [thực nghiệm](../experiments/m02/) và [một sổ M2](../notebooks/02_point_piecewise.ipynb). Các phép điểm, Otsu, cắt lớp, bảng tra và kiểm thử V1 được giữ. Phần thực nghiệm trong `modules/m02_experiment.py` được tách sang `experiments/m02`, gồm đối chứng V1 và lệnh chạy lô mới. Đổi đường dẫn trong các chương trình tái lập M1 để tiếp tục đọc đúng mặt nạ V1. Thuật toán, ngưỡng và đầu ra M1 không đổi. Không có M3 hay mô hình học sâu trong lần bàn giao này.

Trước nâng cấp đã lưu mã nguồn và bản ZIP kết quả V1 bên ngoài dự án, đối chiếu rồi chuyển bản làm việc sang `outputs/research/m02/v1`. Bản kê trước và sau trùng khớp 35.102 tệp gồm 6.457 tệp gốc (6.456 ảnh và tệp giữ thư mục), 6.474 tệp M1, 9.135 tệp nghiên cứu M1 và 13.036 tệp M2 V1. Mã SHA-256 bản kê là `a3045bf489b266f04ea6ea49343bb267a20bb2d4025592ddd267a7caaefc5054`. Mã tham số M2 là `005aaf0265a44cc4c4404e4703bfb943f6cf14e37899f7be99b8f9248f853c38`. Đã khóa trước đánh giá tập giữ riêng.

## Lá và 116 ảnh bàn giao

Điều kiện M1 cũ gồm hình học, độ nhạy đường biên và bất đồng với tham khảo. Theo cùng phép đếm, số ảnh bị đánh dấu giảm **116 → 99**. Có 40 ảnh thoát danh sách, 76 ảnh còn lại và 23 ảnh mới. Các nhóm giao nhau. Hình học cực đoan 5 → 0, nhạy đường biên 105 → 87, bất đồng cao 11 → 14. API vận hành không có ảnh tham khảo, kiểm tra thêm thay đổi theo ngưỡng màu. API đánh dấu **95** mặt nạ chưa tin cậy, gồm 74 cũ và 21 mới. Không so trực tiếp 95 với 116.

| Mã | Diện tích lá V1 → mới (% khung) | Ghi nhận |
|---|---:|---|
| `acde4bcdaa2005ff` | 9,61 → 64,74 | Thu thêm phiến xanh lam |
| `1d51dc59d8eaf925` | 8,03 → 71,57 | V1 chủ yếu giữ gân và một phần đáy |
| `8bb7961f4c265334` | 2,75 → 63,93 | Thu thêm phần lớn phiến lá |
| `d99cef41e7a65724` | 100 → 43,00 | Đã loại nhiều nền, vẫn có thể lẫn bóng |
| `8944da37d4c3b560` | 100 → 40,93 | Nhạy ngưỡng, IoU tham khảo 0,694, tỷ lệ để trống |

Cả năm hết cực đoan về hình học. Chưa xác nhận cả năm đường bao đúng. IoU trên toàn bộ cặp tăng 0,9524 → 0,9560, trên tập giữ riêng giảm 0,9533 → 0,9480. [Bảng Dice, F1 biên, phân tích lựa chọn và loại bỏ thành phần](m02/EXPERIMENTS.md) trình bày cả phần lá bỏ sót và nền lẫn vào.

## Hiệu chỉnh và bảo toàn màu

Mốc V1 dùng ảnh xám và ngưỡng M1 cũ, các ảnh có ít nhất một cờ giảm 353 → 163, tối 112 → 11, sáng 106 → 1. Đánh giá cùng thước đo trên ảnh xám từ RGB M2 cho 353 → 307, tối 112 → 64, sáng 106 → 105. Có 46 ảnh hết toàn bộ cờ cũ và không ảnh nào từ không cờ chuyển sang có cờ. Trung bình độ sáng 0,498429 → 0,502451, phương sai 0,029583 → 0,029562, lượng tin 7,216335 → 7,210428 bit, độ nét 0,098921 → 0,098871.

Trong 203 đề xuất, 120 bị từ chối, gồm 94 vượt giới hạn tăng cắt kênh màu. Nhận 83 ảnh qua đủ điều kiện, với Gamma 0,5 / 0,7 / 0,9 / 1,2 / 1,5 tương ứng 2 / 71 / 7 / 2 / 1 ảnh. Giữ 2.069 ảnh. Trên 83 ảnh, sai lệch sáng trung bình tới đích trong lá giảm 0,13644 → 0,02621 và toàn ảnh 0,10501 → 0,02236. Trung vị ΔE76 là 12,797 gồm thay đổi sáng, Δab 0,952, dịch góc 0,102°, dịch bão hòa 31,75/255, tỷ số độ dốc 1,016, biên 1,005 và chỉ báo nhiễu 1,029. Mức tăng cắt kênh lớn nhất 0,419 điểm phần trăm. Quy tắc bảo toàn rất thận trọng với ảnh sáng. Không khẳng định chất lượng cảm nhận tăng.

## Ứng viên theo nhóm

Tỷ lệ chỉ tính trên mặt nạ tạm dùng được. Cột có ứng viên đếm mọi mặt nạ có điểm, kể cả ảnh chưa công bố tỷ lệ. Thống kê lá dùng toàn bộ nguồn. Đơn vị diện tích là phần trăm.

| Nhóm | N | Lá trung bình | Hợp lệ | TB V1 cùng mẫu → mới | Trung vị | Độ lệch chuẩn | P05–P95 | Có ứng viên V1 → mới |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Đốm vòng | 1.000 | 56,88 | 982 | 12,963 → 9,410 | 6,220 | 10,090 | 0,925–30,111 | 997 → 994 |
| Mốc sương | 1.000 | 47,20 | 930 | 13,431 → 10,571 | 6,940 | 11,499 | 0,064–33,741 | 987 → 954 |
| Khỏe | 152 | 50,77 | 145 | 0,1523 → 0,00965 | 0 | 0,0408 | 0–0,0798 | 89 → 9 |
| Tất cả | 2.152 | 51,95 | 2.057 | 12,271 → 9,272 | 5,705 | 10,731 | 0–31,091 | 2.073 → 1.957 |

| Nhóm | Mặt nạ chưa tin cậy | Rà soát API | Hiệu chỉnh | Giữ nguyên | Hết cờ cũ |
|---|---:|---:|---:|---:|---:|
| Đốm vòng | 18 | 153 | 5 | 995 | 3 |
| Mốc sương | 70 | 226 | 76 | 924 | 43 |
| Khỏe | 7 | 11 | 2 | 150 | 0 |
| Tất cả | 95 | 390 | 83 | 2.069 | 46 |

Trên toàn bộ V1, tỷ lệ trung bình 12,2973%, nhóm khỏe 0,1476%. Riêng 31 ảnh khỏe giữ lại, số ảnh có ứng viên giảm 16 → 3. Hai lớp bệnh còn 1.948/2.000 ảnh có ứng viên và giữ 69,64% số điểm V1. Có 39 ảnh mất toàn bộ điểm cũ. Không dùng nhãn cấp ảnh thay cho nhãn điểm ảnh. Chưa báo cáo độ chính xác phân vùng bệnh.

## Kiểm tra và bàn giao

- Trước sửa 158 kiểm thử đạt. Sau hợp nhất 182/182 đạt, `pip check` không phát hiện lỗi. Nhân mới `agrileaf` chạy 35 ô mã trong 82,042 giây, có kiểm tra nhánh tương tác. Git chỉ chứa sổ sạch.
- [Kiểm tra độc lập](../tests/verify_m02.py) đọc 15.064 tệp trong 236,60 giây. Không thiếu ảnh, không có điểm ứng viên ngoài lá. Bốn sai số cực đại M1 bằng 0. Dữ liệu cục bộ ghi trong `outputs/m02/verification.json`, `outputs/research/m02/integrity.json` và `notebook_checks.json`.
- Lượt lô 481,46 giây, 4,47 ảnh/giây, đỉnh 113,96 MiB. Xem [hiệu năng](m02/PERFORMANCE.md), [lý thuyết](m02/THEORY.md), [thuật toán](m02/ALGORITHMS.md) và [66 câu hỏi](m02/VAN_DAP.md).
- [Hướng dẫn M3](m02/INTEGRATION_GUIDE.md) quy định đọc thêm hậu kiểm 483 ảnh. Xem [hạn chế](m02/LIMITATIONS.md) và [quy trình gán nhãn](m02/ANNOTATION_GUIDELINE.md) trước khi dùng tỷ lệ. Có thể tích hợp kỹ thuật với M3. Chưa đủ bằng chứng tự động chẩn đoán.
