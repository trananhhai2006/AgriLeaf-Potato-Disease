# Đối chứng M1 V1, V2 và V2.1

**Hai câu hỏi khác nhau.** Đánh giá giả lập hỏi phép nào đã được thêm vào. Rà soát ảnh thật hỏi liệu chi tiết quan trọng có còn dùng được. Hiện chỉ có nhãn cho câu hỏi thứ nhất.

## Thiết kế

Duy trì 1.721/431 ảnh nguồn M1. V2 đã dùng 64 nguồn mỗi bên, 12 kịch bản × 3 mức, tổng 4.608 biến thể. Kiểm tra lại cả bốn chỉ số mỗi biến thể, sau đó tái lập ma trận nhầm lẫn V1 và V2 trên 2.112 ca đơn giữ riêng. Đã xác nhận đúng 128 ca hỗn hợp V2 bỏ sót dấu hiệu mờ ở hai mức cuối.

Loại toàn bộ các nguồn đó và cả mã của 104 cặp nghiên cứu phụ. Chọn theo thứ tự SHA-256 của hạt giống 4562107 và mã ảnh trong từng phần. Có 48 nguồn mới mỗi bên × 23 kịch bản × 3 mức, tổng 6.624 biến thể. Ở mỗi bên có 2.016 ca đơn gồm bốn dạng chiếu sáng và 1.296 ca hỗn hợp. Hướng chuyển động chéo hoặc dọc, lệch màu theo hai hướng, bóng, điểm sáng, dốc và nhiều hướng. Giữ cùng trường ngẫu nhiên giữa các mức trên một nguồn để so sánh có cặp. Các mức chi tiết nằm trong [thiết kế](../modules/m01_v21_data.py).

Hiệu chuẩn các điểm tuyến tính bằng 5.616 biến thể hiệu chuẩn thuộc 112 nguồn. Khóa trước khi sinh phần giữ riêng. Đánh giá trên 5.616 biến thể giữ riêng theo hai họ riêng biệt. Bộ mới độc lập về mã nguồn với các biến thể cũ, vẫn thuộc cùng kho và cách chia từng nghiên cứu. Đặt tên bảng `held_source_evaluation.csv`. Không công bố tập kiểm tra bên ngoài.

## Mờ đơn trên 2.112 biến thể V2 giữ riêng

| Chỉ số | V1 | V2 | V2.1 thích ứng |
|---|---:|---:|---:|
| Đúng dương / sai dương / sai âm / đúng âm | 504 / 259 / 72 / 1.277 | 554 / 225 / 22 / 1.311 | 558 / 14 / 18 / 1.522 |
| Độ chính xác | 84,33% | 88,30% | 98,48% |
| Độ chuẩn xác | 66,06% | 71,12% | 97,55% |
| Độ nhạy | 87,50% | 96,18% | 96,88% |
| F1 | 0,7528 | 0,8177 | 0,9721 |
| Độ chính xác cân bằng | 85,32% | 90,77% | 97,98% |
| Diện tích ROC | 0,9333 | 0,9702 | 0,9989 |
| Diện tích chuẩn xác và độ nhạy theo bậc thang | 0,8380 | 0,9213 | 0,9972 |

F1 V2.1 có khoảng 95% từ 0,9531 đến 0,9874 khi lấy mẫu lại 500 lần theo nguồn. Không giả định mỗi biến thể độc lập. Trên 2.016 ca đơn của họ mới, F1 mờ của V1, V2 và V2.1 lần lượt là 0,8181, 0,7586 và 0,9920. Không dùng số này để suy ra tỷ lệ mờ thật.

## Từng can thiệp trên 3.312 biến thể mới giữ riêng

| Loại | F1 V2 | Chuẩn xác V2.1 | Độ nhạy V2.1 | F1 V2.1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|---:|
| Mờ | 0,8081 | 98,15% | 99,72% | 0,9893 | 0,9998 | 0,9997 |
| Hạt Gaussian | 0,3978 | 94,43% | 60,88% | 0,7403 | 0,9555 | 0,9078 |
| Muối tiêu | 0,4448 | 100% | 100% | 1,0000 | 1,0000 | 1,0000 |
| Thiếu sáng | 0,6939 | 58,43% | 85,42% | 0,6939 | 0,9569 | 0,8667 |
| Thừa sáng | 0,6050 | 47,27% | 84,03% | 0,6050 | 0,9464 | 0,8326 |
| Tương phản thấp | 0,3015 | 19,20% | 70,14% | 0,3015 | 0,9008 | 0,2806 |
| Ánh sáng không đều | 0,5192 | 65,57% | 58,19% | 0,6166 | 0,8711 | 0,7472 |
| Nén JPEG | 0,7273 | 92,70% | 96,99% | 0,9480 | 0,9984 | 0,9911 |
| Lệch màu | 0,8046 | 100% | 70,14% | 0,8245 | 0,9895 | 0,9513 |

Các cột V2.1 dùng chế độ thích ứng. Diện tích ROC mô tả xếp hạng theo độ nhạy và tỷ lệ sai dương. Diện tích PR dùng tổng độ chuẩn xác theo bước tăng độ nhạy. Với V2, điểm xếp hạng của một số cờ là đại lượng đại diện theo chương trình gốc. Với thích ứng, nhánh nhiễu dùng hai điểm tuyến tính đã trừ ngưỡng, chưa hiệu chuẩn chung thành xác suất. Bảng `synthetic_validation.csv` có ma trận nhầm lẫn, độ chính xác, độ chính xác cân bằng, tỷ lệ sai dương và sai âm theo từng tập.

## Loại bỏ thành phần trên cùng 3.312 biến thể mới

| Cấu hình | F1 gộp | F1 trung bình nhãn | Sai từng nhãn | F1 mờ |
|---|---:|---:|---:|---:|
| V1 | 0,4844 | 0,2702 | 13,34% | 0,8314 |
| V2 | 0,6173 | 0,5891 | 12,49% | 0,8081 |
| Đổi bộ dò xung | 0,6665 | 0,6508 | 10,08% | 0,8081 |
| Thêm đo hạt đầy đủ | 0,7208 | 0,6964 | 8,81% | 0,8081 |
| Thêm chiếu sáng | 0,7272 | 0,7073 | 8,92% | 0,8081 |
| Mờ bù nhiễu | 0,7597 | 0,7197 | 7,84% | 0,9199 |
| Thay bằng mờ đa tỷ lệ | 0,7412 | 0,7132 | 8,34% | 0,8619 |
| Mờ kết hợp | 0,7812 | 0,7274 | 7,18% | 0,9893 |
| Nghiên cứu đầy đủ | 0,8002 | 0,7541 | 6,67% | 0,9893 |
| Thích ứng | 0,7904 | 0,7466 | 6,94% | 0,9893 |
| Nhanh | 0,6165 | 0,4582 | 11,04% | Như V2 trên miền thường |

Gộp đếm tổng TP, FP, FN trước khi tính F1. Trung bình nhãn lấy trung bình F1 dương chín loại. Sai từng nhãn là tỷ lệ phần tử khác giữa hai ma trận nhị phân. V1 hỗ trợ 4/9 và nhanh hỗ trợ 6/9, các nhãn chưa hỗ trợ chỉ tính như tắt trong bảng bao phủ chung. Chỉ số riêng không tính trên nhãn chưa đo. Không có nhãn hợp lệ riêng cho mất chi tiết bão hòa và lượng tin thấp.

## Kết quả trên ảnh gốc

| Nhóm | Ảnh | Có cờ V1 | Có cờ V2 | Có tín hiệu V2.1 | Có cờ điều phối V2.1 | Rà soát | Giữ nguyên |
|---|---:|---:|---:|---:|---:|---:|---:|
| Đốm vòng | 1.000 | 99 | 187 | 955 | 159 | 68 | 821 |
| Mốc sương | 1.000 | 246 | 312 | 974 | 270 | 248 | 637 |
| Khỏe | 152 | 8 | 48 | 151 | 10 | 10 | 137 |
| Tổng | 2.152 | 353 | 547 | 2.080 | 439 | 326 | 1.595 |

2.073 ảnh có ít nhất một tín hiệu khác V2. Tín hiệu nén lại chi phối con số này. Tổng 406 ảnh có nhiều tín hiệu thô, 110 ảnh có nhiều cờ chất lượng theo điều phối. Kiểm tra mặt nạ và bất đồng mờ là lý do rà soát bổ sung. Các nhóm này không cộng trực tiếp.

V1 và V2 cùng có 103 ca mốc sương nghi mờ, trùng nhau 62 ca. V2.1 không bật tín hiệu mờ nào trên ảnh nguồn. Trong 103 ca mốc sương V1, 95 ảnh được chuyển xem lại theo bộ điều phối, 5 ảnh giữ nguyên và 3 ảnh chỉ có đề xuất thử xử lý. Giữ cả 103 mã trong `late_blight_blur.csv`. Vẫn cần đối chiếu 260 phiếu gốc. Đọc [giới hạn](M01_V21_LIMITATIONS.md) trước khi dùng kết quả.
