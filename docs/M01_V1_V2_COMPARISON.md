# So sánh M1 V1 và V2 trên cùng dữ liệu

**Kết luận có điều kiện.** V2 phân biệt tốt hơn ba phép làm mờ đơn lẻ trong thí nghiệm giả lập. Khi cộng thêm nhiễu và giảm sáng, cả hai phiên bản bỏ sót toàn bộ 128 trường hợp mức vừa và mạnh. Chưa có nhãn để kết luận phiên bản nào phát hiện đúng hơn trên ảnh thật.

## Ảnh gốc

| Tiêu chí | V1 | V2 |
|---|---:|---:|
| Phép đo | 4 | 30 trường toàn khung gồm cả biến dẫn xuất và kênh màu |
| Phạm vi | Toàn khung | Toàn khung, lá, cục bộ |
| Tối / sáng / tương phản kém / ít thông tin | 112 / 106 / 102 / 100 | 112 / 106 / 102 / 100 |
| Nghi mờ | 104 | 111, gồm 23 ca mức cao |
| Có ít nhất một trong năm cờ chung | 353 | 389 |
| Có nhiều cờ chung | 110 | 108 |
| Có ít nhất một cờ khi tính tất cả loại ảnh | 353 | 547, trong đó 153 có nhiều cờ |
| Nhiễu / xung / chiếu sáng không đều | Chưa đo riêng | 77 / 8 / 26 |
| Bão hòa / dấu lệch màu / khối nén | Chưa đo riêng | 41 / 46 / 25 |
| Kiểm tra phụ thuộc mặt nạ | Không dùng mặt nạ | 116 cần xem lại |
| Giải thích | Ngưỡng trên bốn chỉ số | Hồ sơ, mức độ, lý do, thứ tự và điều kiện chấp nhận |
| Trung vị thời gian đo mỗi ảnh | 3,825 ms | 95,490 ms |
| Bộ nhớ tiến trình khi đo | 144,86 MiB | 156,87 MiB |
| Báo nhầm hoặc bỏ sót đã xác minh trên ảnh thật | Chưa biết | Chưa biết |

Thời gian trên 12 ảnh hiệu chuẩn, lặp năm lần sau khởi động. Độ trải tứ phân vị tương ứng 1,669 và 28,350 ms. V2 làm nhiều phép đo hơn và tốn thời gian hơn. Hai số bộ nhớ lấy trong cùng tiến trình, không suy ra mức cấp phát độc lập. Cờ mặt nạ và mức mờ cao không cộng như hai loại chất lượng ảnh mới.

| Nhóm | Số ảnh | Mờ V1 | Mờ V2 | Có cờ V2 mở rộng |
|---|---:|---:|---:|---:|
| Bệnh cháy sớm | 1.000 | 0 | 6 | 187 |
| Bệnh mốc sương | 1.000 | 103 | 103 | 312 |
| Lá khỏe | 152 | 1 | 2 | 48 |

Cả hai phiên bản cùng đánh dấu 63 ảnh. Có 41 ca riêng V1 và 48 ca riêng V2. Số ca mốc sương bằng nhau che khuất thay đổi ở cấp ảnh. Không dùng lớp bệnh để đặt ngưỡng hoặc cân bằng số cờ.

## Điều tra 104 ảnh V1 nghi mờ

| Trung vị | 104 nghi mờ | 1.799 không cờ V1 |
|---|---:|---:|
| G toàn khung | 0,045497 | 0,105473 |
| G trong lá | 0,058966 | 0,128657 |
| G cục bộ | 0,056506 | 0,124117 |
| Phương sai Laplacian | 0,014526 | 0,092695 |
| Tenengrad | 0,058918 | 0,229735 |
| Độ tương phản hiệu dụng | 0,113663 | 0,175381 |
| G chia độ tương phản | 0,378731 | 0,589032 |
| Diện tích lá | 47,40% | 53,83% |
| Biến động G khi thay mặt nạ | 2,11% | 1,20% |
| Nhiễu ước lượng vùng ít biến thiên | 0,006500 | 0,013001 |
| Dấu lưới nén | 0,007030 | 0,002786 |

Chênh lệch G toàn khung có sẵn do chọn nhóm theo G. Trên 2.152 ảnh, tương quan hạng của G với Laplacian, Tenengrad, phương sai, diện tích lá, nhiễu vùng phẳng và dấu lưới nén lần lượt xấp xỉ 0,988, 0,907, 0,589, 0,420, 0,719 và −0,900. Tương quan của G đã chia độ tương phản với phương sai còn khoảng −0,020. Độ tương phản có thể giải thích một phần chênh lệch.

- **Nền và mặt nạ.** G trong lá vẫn khác nhau. Có 41/104 mặt nạ cần xem lại. Năm trường hợp hình học cực đoan gồm ba lá dưới 10% và hai mặt nạ kín khung. Có 105 ca nhạy với co, giãn hoặc dịch và 11 ca bất đồng cao so với ảnh tham khảo. Hợp của ba nhóm là 116. Trong 2.152 cặp, chỉ 248 cặp đủ điều kiện tên, kích thước và tương quan nội vùng từ 0,90. Chỉ dùng tham khảo tách nền.
- **Ghép đối chứng.** Ghép tối ưu 1–1 trong cùng lớp và cùng phần chia dữ liệu, theo diện tích lá và độ tương phản chuẩn hóa bằng độ lệch chuẩn hiệu chuẩn. Trung bình diện tích là 46,98% và 47,22%, độ tương phản là 0,11987 và 0,13106. Chưa cân bằng hoàn toàn. G trung bình toàn khung là 0,04474 và 0,07489, trong lá là 0,05905 và 0,09637.
- **Kết cấu và tổn thương.** Tương quan G với tỷ lệ ứng viên M2 chỉ khoảng 0,070. Đốm, gân và vùng đồng màu làm thay đổi năng lượng cạnh. Mặt nạ ứng viên chưa có xác nhận độc lập, không suy ra bệnh gây mờ.
- **Nhiễu, nén và điều kiện chụp.** Phần dư thấp có thể do làm trơn, nén hoặc lá ít kết cấu. Không có thông tin chụp đủ để tách rung máy, quang học và xử lý trước. Đây là các giả thuyết cần kiểm tra trên ảnh gốc có thông tin chụp. Xem thêm [nghiên cứu của Pertuz và cộng sự về phép đo độ nét](https://www.sciencedirect.com/science/article/pii/S0031320312004736).
- **Thử làm mờ bổ sung.** Trên 104 ca ban đầu, V1 đã báo đủ 104 nên không còn khả năng tăng số cờ. V2 từ 63 lên 104 ở mức Gaussian nhẹ. Trong 104 đối chứng, V1 từ 0 và V2 từ 1 lên cùng 101 ở mức nhẹ, rồi 104 ở hai mức sau. 624 biến thể bổ sung không độc lập với thí nghiệm chính.

## Chọn phương pháp và khóa ngưỡng

Giữ cách chia 1.721 ảnh hiệu chuẩn và 431 ảnh giữ riêng của V1. Tập 431 đã dùng trong nghiên cứu trước. Trước khi tạo biến thể, lấy 64 mã băm nhỏ nhất ở mỗi tập riêng biệt. Mỗi ảnh sinh 12 loại × 3 mức theo hạt giống 45601. Tạo trong bộ nhớ, cùng trường ngẫu nhiên cho các mức tương ứng. Lưu mức và định danh trong `parameters.json`. Không có ảnh nguồn chung giữa hai tập.

| Quy tắc | Điều kiện nghi mờ | Độ chính xác cân bằng khi hiệu chuẩn |
|---|---|---:|
| A | G dưới 0,05279017 theo V1 | 85,12% |
| B | Trung vị G trừ G vượt 2 MAD, tức 0,03648550 | 86,31% |
| C | Điểm chuẩn hóa bền vững âm của G vượt 2 | 83,29% |
| D | Trung vị các điểm âm của G, L, T vượt 1,548467 | 87,80% |
| D kèm vùng lá | Trung bình bằng chứng D và G trong lá khi tin cậy | 87,97% |
| D kèm cục bộ | Trung bình bằng chứng D và G cục bộ khi tin cậy | 86,92% |
| D kèm cả hai | Trung bình các bằng chứng khả dụng | 87,33% |
| E | Trung vị các điểm âm của G/σ, L/σ², T/σ² vượt 1,509192 | **91,93%** |

Chọn E theo độ chính xác cân bằng hiệu chuẩn. Ngưỡng là P95 của rủi ro trên ảnh hiệu chuẩn gốc. Trên P99 là 1,965199 chuyển rà soát mức cao. Sau khóa, thử giảm 10%, giữ nguyên và tăng 10% cho kết quả giữ riêng lần lượt 90,30%, 90,77%, 90,51%. Không dùng các lần thử này để đổi ngưỡng.

## Kiểm chứng giả lập sau khóa

Mỗi tập có 2.304 biến thể, gồm 2.112 can thiệp đơn và 192 hỗn hợp. Với mỗi loại, ca dương là ảnh được thêm can thiệp đó. Ca âm là các can thiệp đơn khác. Ba loại mờ gộp chung. Ảnh nguồn không được coi là ảnh tốt chuẩn. Các biến thể cùng nguồn có phụ thuộc thống kê. Đây là bài toán nhận biết **loại can thiệp**, nên báo nhầm có thể phản ánh một vấn đề đồng thời thật sự trên ảnh.

| Nhận biết mờ đơn | V1 | V2 |
|---|---:|---:|
| Đúng dương / sai dương / sai âm / đúng âm | 504 / 259 / 72 / 1.277 | 554 / 225 / 22 / 1.311 |
| Độ chính xác | 84,33% | 88,30% |
| Độ chuẩn xác / độ nhạy | 66,06% / 87,50% | 71,12% / 96,18% |
| F1 dương / F1 trung bình hai lớp | 0,7528 / 0,8190 | 0,8177 / 0,8658 |
| Độ chính xác cân bằng | 85,32% | 90,77% |
| Tỷ lệ sai dương / sai âm | 16,86% / 12,50% | 14,65% / 3,82% |
| Diện tích dưới đường ROC / độ chuẩn xác trung bình theo độ nhạy | 0,9333 / 0,8380 | 0,9702 / 0,9213 |

Loại các cặp đã có cờ mờ ở ảnh nguồn, số mới bật là 486/558 và 518/540. Mẫu số khác nhau. Ở mức nhẹ, V2 phát hiện 60/64 mờ Gaussian, 49/64 mờ chuyển động ngang và 61/64 mờ mất nét. Hai mức sau đều 64/64. Với từng loại đơn, G, L và T giảm nghiêm ngặt trên bốn điểm gồm gốc và ba mức, hệ số Spearman trung bình −1.

| Loại can thiệp | Số V2 phát hiện trên 192 | Độ chuẩn xác | Độ nhạy |
|---|---:|---:|---:|
| Thiếu sáng | 149 | 61,57% | 77,60% |
| Thừa sáng | 158 | 80,20% | 82,29% |
| Tương phản thấp | 135 | 43,69% | 70,31% |
| Nhiễu Gaussian | 120 | 72,73% | 62,50% |
| Nhiễu muối tiêu | 192 | 29,81% | 100% |
| Chiếu sáng không đều | 81 | 68,07% | 42,19% |
| Nén JPEG | 128 | 90,14% | 66,67% |
| Lệch màu | 132 | 81,99% | 68,75% |

Cờ xung có 452 lần quy sai loại can thiệp. Cờ chiếu sáng bỏ sót 111 ca. Chưa có nhãn riêng về mất chi tiết do bão hòa, do đó không suy diễn từ nhãn thừa sáng. Với mờ kèm thiếu sáng và nhiễu, V2 phát hiện mờ 47 / 0 / 0 trên 64 ảnh mỗi mức, V1 là 33 / 0 / 0. Spearman trung bình của G, L và T lần lượt 0,478, 0,441 và −0,122. Nhiễu có thể tạo cạnh giả lấn át mất nét. Không tự làm nét các ca này.

## Loại bỏ thành phần

| Cấu hình tích lũy | Độ chính xác cân bằng mờ | F1 dương trung bình 9 cảnh báo | Tỷ lệ sai từng nhãn |
|---|---:|---:|---:|
| V1 | 85,32% | 0,3101 | 9,11% |
| Thêm Laplacian và Tenengrad | 87,19% | 0,3116 | 9,09% |
| Thêm lá | 87,45% | 0,3123 | 9,02% |
| Thêm cục bộ | 87,03% | 0,3119 | 9,02% |
| Thêm nhiễu | 87,03% | 0,4377 | 10,00% |
| Thêm chiếu sáng | 87,03% | 0,4956 | 9,77% |
| Thêm màu và nén | 87,03% | 0,6638 | 8,63% |
| Dùng E cho mờ, giữ các cờ bổ sung | 90,77% | 0,6692 | 8,27% |

Cảnh báo chưa triển khai được coi là luôn tắt trong bảng loại bỏ. F1 tăng một phần do mở rộng loại cảnh báo. Thêm nhiễu làm tăng tỷ lệ sai từng nhãn ở bước đó. Cục bộ không cải thiện quy tắc mờ sau bước thêm lá. Giữ bản đồ để giải thích, dùng E toàn khung cho quyết định mờ. Ba cách tính điểm có tương quan hạng từ 0,9801 đến 0,9903. Điểm có trọng số theo tương quan trung bình 82,768, trung vị 83,870. Vẫn có 94 ảnh trên 80 điểm cần rà soát.

Nguồn số liệu cục bộ gồm `blur_groups.csv`, `blur_matched.csv`, `correlation.csv`, `mask_sensitivity.csv`, `synthetic_classification.csv`, `synthetic_validation.csv`, `monotonicity.csv`, `threshold_sensitivity.csv`, `ablation_results.csv` và `score_correlation.csv`. Xem [biên bản và cách chạy lại](MODULE_01_V2_ACCEPTANCE.md).
