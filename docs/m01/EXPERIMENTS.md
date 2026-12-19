# Nhật ký thực nghiệm và khôi phục M1

| Giai đoạn | Commit | Phép đo hoặc thay đổi | Cờ mờ trên 2.152 ảnh | Kiểm thử tại mốc |
|---|---|---|---:|---:|
| V1 | `ea2c855` | Bốn phép đo toàn khung và ngưỡng phân vị | 104 | 17 |
| M2 V1 | `c1b5af7` | Cung cấp mặt nạ để M1 đo bổ sung | Không áp dụng | 59 |
| V2 | `514e2ed` | Mặt nạ, lưới cục bộ và quy tắc E | 111 | 113 |
| V2.1 | `e4ec202` | Đa tỷ lệ, bù nhiễu, ba chế độ, đối chiếu E | 0 từ bộ dò chính | 152 |
| Hợp nhất | 19/12/2026 | Một API, cùng tham số 2.1, tách nghiên cứu | 0 từ bộ dò chính | 158 |

## Tái lập theo nhu cầu

- **Sử dụng M1 trên một ảnh.** Chỉ cần mã nguồn và `configs/m01_quality.json` trong Git. Không cần tải dữ liệu nghiên cứu.
- **Tại máy đã có dữ liệu.** Chạy `python -m experiments.m01.run` rồi `python tests/verify_m01.py`. Chương trình kiểm tra cần các bảng cục bộ đã lưu. Nó đọc lại cả 2.152 báo cáo, tính lại nhãn từ công thức can thiệp, điểm và 58 dòng kết quả thích ứng/nghiên cứu trên sáu loại suy giảm. 5.616 dòng giữ riêng gồm 2.304 cũ và 3.312 mới. Dùng `python -m experiments.m01.benchmark` để so cả ba chế độ với mã trong tag.
- **Khôi phục kho cũ.** Kết quả M1 cơ bản cho M2 còn nguyên ở `outputs/m01/`. Bảng V1 tại `outputs/research/m01/v1/` dùng chung ảnh xám, biểu đồ và JSON tại đường dẫn đó. Các kho `outputs/research/m01/v2/` và `outputs/research/m01/v21/` giữ nguyên từng byte. Không chạy lệnh ghi vào kho đối chứng.
- **Khôi phục lịch sử Git.** Tải tag rồi tạo cây làm việc biệt lập. Thay tag bằng `m01-v1` hoặc `m01-v2` để về đúng mốc tương ứng. Đọc các biên bản nguyên văn bằng `git show m01-v2.1-before-consolidation:docs/MODULE_01_V21_ACCEPTANCE.md` hoặc thay tên bằng `MODULE_01_ACCEPTANCE.md` và `../MODULE_01_ACCEPTANCE.md`.

```powershell
git fetch origin --tags
git worktree add --detach ../AgriLeaf-history m01-v2.1-before-consolidation
```

**Tái chạy từ ảnh nguồn.** Trên một bản sao mới có bộ ảnh gốc, tạo bảng tương thích bằng `python -m experiments.m01.baseline` nếu chưa có đầu vào M2. Khi cần khôi phục cả M2, thực hiện theo [biên bản M2](../MODULE_02_ACCEPTANCE.md) trong bản sao riêng. Lệnh sau cần dữ liệu gốc và đầu ra M2. Chọn thư mục mới ngoài dự án, đủ chỗ cho bản sao và các kết quả tái tạo.

```powershell
python -m experiments.m01.reproduce ../AgriLeaf-replay --full
```

[Chương trình](../../experiments/m01/reproduce.py) kiểm tra commit của tag, giải nén mã gốc, sao chép dữ liệu và kết quả M2 vào cây mới, chạy lại V1, trích đặc trưng, hiệu chuẩn và kiểm chứng V2 rồi V2.1. Bỏ `--full` để chỉ giải nén mã. Dữ liệu cục bộ không nằm trong tag. Để dùng sổ hợp nhất ở một bản sao mới, đặt kết quả tái tạo `outputs/research/m01/v2` và `outputs/research/m01/v21` của cây riêng lần lượt ở `outputs/research/m01/v2` và `outputs/research/m01/v21` khi các đích chưa tồn tại. Giữ bản khóa gốc để so sánh. Khác phiên bản thư viện, quy tắc xuống dòng hoặc máy có thể làm đổi mã băm. Không nới dung sai hoặc đổi ngưỡng khi gặp khác biệt.

**Bằng chứng đợt hợp nhất.** Đã giải nén mã từ tag cho phép đo ghép cặp, đánh giá lại toàn bộ ảnh màu, kiểm tra ảnh và mặt nạ M2, tính lại chỉ số từ đặc trưng và đối chiếu SHA-256. Không tạo lại toàn bộ 11.232 biến thể hay hiệu chuẩn lại trong đợt này. Các số liệu nghiên cứu bên dưới được ghi theo từng giai đoạn. Không dùng kết quả giả lập làm độ chính xác trên ảnh thật.

## V1 · Đối chứng công thức

| Chỉ số | Nhỏ nhất | Trung bình | Trung vị | Lớn nhất | Sai số tuyệt đối lớn nhất so với thư viện |
| --- | ---: | ---: | ---: | ---: | ---: |
| Độ sáng μ | 0,325220 | 0,498429 | 0,500446 | 0,651990 | 0 |
| Phương sai σ² | 0,007417 | 0,029583 | 0,029338 | 0,074499 | 2,429 × 10⁻¹⁶ |
| Lượng thông tin E (bit) | 6,375551 | 7,216335 | 7,266918 | 7,687392 | 2,665 × 10⁻¹⁵ |
| Độ sắc nét G | 0,027261 | 0,098921 | 0,101484 | 0,170968 | 2,776 × 10⁻¹⁷ |

Đối chiếu trên cùng Y với `numpy.mean`, `numpy.var`, `scipy.stats.entropy` và `cv2.filter2D` kết hợp `cv2.magnitude`. Mọi sai số dưới 10⁻¹². Phép đổi RGB sang xám so với `cv2.cvtColor` lệch 1 mức tại 110/141.033.472 điểm ảnh, còn lại trùng khớp. Sai khác phù hợp với làm tròn khi dùng hệ số gần đúng.

Trên hai ma trận 4 × 4 và 8 × 8 của bài thực hành, μ = 0,4375, σ² = 0,10109375, E ≈ 2,483459 bit. G lần lượt là 0,486394 và 0,543128 do các đường nối mới. Sổ 01 trình bày từng bước thay số. Các câu vấn đáp đã chuyển sang [tài liệu chung](VAN_DAP.md).


## V2 · Hồ sơ theo vùng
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

Trong 104 ca nghi mờ V1, 103 thuộc lớp mốc sương. V2 vẫn có 103 trong 111 ca, nhưng chỉ 63 ảnh được cả hai phiên bản đánh dấu. Giữ quy tắc E cho thử nghiệm vì đạt độ chính xác cân bằng cao nhất khi hiệu chuẩn mờ giả lập. Trên biến thể đơn giữ riêng, chỉ số này tăng từ 85,32% lên 90,77%. Kết quả này không xác minh nguyên nhân mất nét trên ảnh thật. Các bảng tiếp theo trình bày ngưỡng, phép loại bỏ và những ca bỏ sót.



## V1 và V2 trên cùng dữ liệu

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

Nguồn số liệu cục bộ gồm `blur_groups.csv`, `blur_matched.csv`, `correlation.csv`, `mask_sensitivity.csv`, `synthetic_classification.csv`, `synthetic_validation.csv`, `monotonicity.csv`, `threshold_sensitivity.csv`, `ablation_results.csv` và `score_correlation.csv`. Xem [biên bản và cách chạy lại](../MODULE_01_ACCEPTANCE.md).


## V2.1 · Các mục tiêu và phần chưa đạt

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

Giữ nguyên phương pháp E của V2 làm đối chứng. Chọn MAD cục bộ cho xung, dải cosin kết hợp Haar và khối phẳng cho hạt, xu thế giữa vùng cho chiếu sáng, bù nhiễu kết hợp nhiều tỷ lệ và đặc trưng biên cho mờ. Xem [thuật toán và ngưỡng](ALGORITHMS.md), [hiệu năng](PERFORMANCE.md) và [các thất bại](LIMITATIONS.md).




**Hai câu hỏi khác nhau.** Đánh giá giả lập hỏi phép nào đã được thêm vào. Rà soát ảnh thật hỏi liệu chi tiết quan trọng có còn dùng được. Hiện chỉ có nhãn cho câu hỏi thứ nhất.

## Thiết kế

Duy trì 1.721/431 ảnh nguồn M1. V2 đã dùng 64 nguồn mỗi bên, 12 kịch bản × 3 mức, tổng 4.608 biến thể. Kiểm tra lại cả bốn chỉ số mỗi biến thể, sau đó tái lập ma trận nhầm lẫn V1 và V2 trên 2.112 ca đơn giữ riêng. Đã xác nhận đúng 128 ca hỗn hợp V2 bỏ sót dấu hiệu mờ ở hai mức cuối.

Loại toàn bộ các nguồn đó và cả mã của 104 cặp nghiên cứu phụ. Chọn theo thứ tự SHA-256 của hạt giống 4562107 và mã ảnh trong từng phần. Có 48 nguồn mới mỗi bên × 23 kịch bản × 3 mức, tổng 6.624 biến thể. Ở mỗi bên có 2.016 ca đơn gồm bốn dạng chiếu sáng và 1.296 ca hỗn hợp. Hướng chuyển động chéo hoặc dọc, lệch màu theo hai hướng, bóng, điểm sáng, dốc và nhiều hướng. Giữ cùng trường ngẫu nhiên giữa các mức trên một nguồn để so sánh có cặp. Các mức chi tiết nằm trong [thiết kế](../../experiments/m01/variants.py).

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

V1 và V2 cùng có 103 ca mốc sương nghi mờ, trùng nhau 62 ca. V2.1 không bật tín hiệu mờ nào trên ảnh nguồn. Trong 103 ca mốc sương V1, 95 ảnh được chuyển xem lại theo bộ điều phối, 5 ảnh giữ nguyên và 3 ảnh chỉ có đề xuất thử xử lý. Giữ cả 103 mã trong `late_blight_blur.csv`. Vẫn cần đối chiếu 260 phiếu gốc. Đọc [giới hạn](LIMITATIONS.md) trước khi dùng kết quả.
