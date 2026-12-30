# Đối chứng M4 ngày 22/12/2026

## Chọn nguồn và khóa

120 nguồn khác nhau theo SHA-256 RGB và mã M3. Giữ nhóm nguồn M2, bỏ cặp gần trùng đã biết, nguồn giả lập M1, M3 và 100 nguồn M4 cũ, cùng 520 ảnh chờ xem lại. 90 nguồn từng tham gia hiệu chuẩn M1, 60 từng dùng hiệu chuẩn quang học M2. Không phát hiện trùng trong các danh sách đã lưu. Không bảo đảm phát hiện hết ảnh chụp gần nhau. Tất cả vẫn thuộc PlantVillage.

Dùng 60 nguồn hiệu chuẩn, 30 xác thực và 30 giữ riêng. Mỗi nguồn có một đối chứng, chín mức Gaussian, bốn mức muối tiêu, hai mức xung ngẫu nhiên, mười trường hợp kết hợp hoặc biến đổi khác. Tổng 3.120 đầu vào. Đo đặc trưng trên 2.340 đầu vào đầu tiên. So các nhánh phục hồi trên 750 suy giảm giữ riêng và 30 đối chứng. Các mặt nạ cố định. Bộ chọn chỉ thấy ảnh đã suy giảm. Mã nguồn, thứ tự và mức ở `protocol.CASES` và `noise.degrade`. Miền hạt 45642 tách khỏi hạt lịch sử 45604.

Hiệu chuẩn đặt sàn đồng thuận bằng cực đại đối chứng cộng biên. Hai cấu hình trên xác thực có F1 cho nhóm Gaussian mở rộng lần lượt 0,8845 và 0,9219. Đích này loại các trường hợp sau JPEG hoặc làm mờ khỏi nhóm dương. Dùng xếp hạng trung bình MSE, MAE và SSIM để so bảy mức trộn tại σ 2, 5, 10, 25, 40 trên 30 nguồn xác thực. Chọn dẫn hướng dưới 8 và song phương từ 8 với α cơ sở 1, giảm theo vùng. Đã khóa trước đánh giá. Đây là nhánh nghiên cứu.

## So sánh cùng 750 suy giảm

| Nhánh | PSNR dB | SSIM | MAE | Tốt hơn / bằng / kém hơn giữ nguyên |
|---|---:|---:|---:|---:|
| Giữ nguyên | 26,197 | 0,74219 | 10,263 | 0 / 750 / 0 |
| V1 | 28,899 | 0,81021 | 8,566 | 389 / 354 / 7 |
| Thử nghiệm đã khóa | 28,837 | 0,80208 | 9,302 | 481 / 213 / 56 |
| Phát hành sau phủ quyết, chạy lại | 26,702 | 0,75668 | 9,447 | 211 / 535 / 4 |

So MSE xám toàn khung với ảnh trước suy giảm. MSE bằng 0 cho PSNR vô hạn, tách đối chứng ra ngoài trung bình. Ba nhánh giữ đủ 30 đối chứng. Với 2.000 lần lấy lại 30 nguồn có hoàn lại, chênh PSNR thử nghiệm trừ V1 có khoảng bách phân vị 95% từ −0,252 đến +0,083 dB. SSIM từ −0,01251 đến −0,00384, MAE từ +0,652 đến +0,819. Không đủ bằng chứng thay bộ chọn cũ. Phương án dự phòng được chạy lại sau quyết định này trên cùng nguồn, không phải kiểm tra độc lập. Không đổi ngưỡng và không điều chỉnh tiếp theo kết quả chạy lại.

Bộ chọn thử nghiệm làm xấu 30/30 ca ánh sáng không đều và 26 ca Gaussian, gồm 18/30 ở σ=25. Ca tăng MSE nhiều nhất là `cc456783b719ad8c` với ánh sáng không đều, tăng 12,304. Với nhánh phát hành, cả bốn ca xấu đều từ `d6326147af4401e3` khi thêm Gaussian 5, 7, 10 hoặc xung ngẫu nhiên 4%. Cả bốn đều dùng song phương. Kiểm tra xung nghiêm ngặt cũng khiến 90/90 biến thể muối tiêu 1–10% giữ nguyên. Nhánh phát hành chỉ sửa được 1/30 ca Gaussian kèm muối tiêu và cải thiện 30/30 ca Gaussian kèm xung ngẫu nhiên. Tỷ lệ bất lợi thấp phải đọc cùng số lần bỏ qua xử lý.

## Giới hạn lựa chọn và đóng góp thành phần

Giới hạn lý tưởng lấy cực đại từng biến thể trên 12 nhánh cùng phạm vi. PSNR 29,815 dB, SSIM 0,83725. Với sai lệch biên ≤0,15 hoặc Δab ≤2 riêng rẽ, luôn cho phép giữ nguyên, PSNR lần lượt 29,688 và 29,653. Các ngưỡng này chỉ dùng phân tích. Khoảng cách V1 là 0,916 dB, thử nghiệm 0,978 và phát hành 3,112. Có 63 trường hợp thử nghiệm giữ nguyên dù có lựa chọn PSNR tốt hơn, gồm 20 chưa đủ giảm nhiễu, 18 do màu, 15 có cờ mới, 9 mờ và 1 nhiều lý do. Phát hành bỏ lỡ 366/750. Giới hạn phụ thuộc danh sách ứng viên, không phải mức tối đa tuyệt đối.

| Đối chứng thành phần | PSNR | SSIM | MAE | Xấu đi |
|---|---:|---:|---:|---:|
| Ước lượng vùng phẳng và lọc đơn giản | 29,113 | 0,8191 | 8,511 | 1,20% |
| Thêm phát hiện nhẹ | 27,849 | 0,8172 | 8,766 | 23,47% |
| Nhận diện xung mới | 27,911 | 0,8148 | 9,271 | 25,87% |
| Chọn họ lọc, chưa bảo vệ | 29,424 | 0,8257 | 8,815 | 6,27% |
| Bảo vệ theo vùng | 29,350 | 0,8228 | 8,919 | 7,73% |
| Ứng viên đầu qua kiểm tra ảnh | 28,984 | 0,8056 | 9,258 | 7,47% |
| Thêm đối chiếu M1, chưa thử lại | 28,793 | 0,8006 | 9,350 | 6,00% |
| Thử lại nửa cường độ khi phù hợp | 28,837 | 0,8021 | 9,302 | 7,47% |

Nhánh trộn trùng nhánh bảo vệ vì cả hai mức α xác thực đều bằng 1. Đây là các đối chứng dùng chung phép tính, thời gian từng dòng không đại diện thời gian API độc lập. Trên bảy nhóm kết hợp chung, trung vị rồi song phương đạt 22,166 dB, thứ tự ngược 22,039, trung vị chọn lọc rồi dẫn hướng 23,659, bộ chọn thử nghiệm 23,214. Không đưa kết quả chọn sau so sánh này vào luồng chính.

Hồi quy 600 suy giảm cũ cho V1 29,975 dB, SSIM 0,82479, MAE 6,462 và 11 ca xấu. Nhánh thử nghiệm đạt 29,850 dB, 0,81554, 7,216 và 22 ca xấu. MSE V1 khớp từng dòng lưu trữ kể cả 25 đối chứng. Không so sánh điểm tuyệt đối giữa hai tập.

## Tái lập trong cây đầu ra riêng

Giữ hồ sơ M1–M3, các bảng nghiên cứu V1 và mẫu cục bộ. `outputs/research/m04/v1` chứa đầu ra V1 nguyên trạng. Khôi phục mã V1 bằng `git worktree add --detach ../agrileaf-m04-history m04-v1-before-optimization`. Chỉ chạy lệnh lịch sử tại cây đó. Các tệp ảnh và đầu ra không lưu trên Git. Khi tái lập ở máy khác, tạo lại đối chứng V1 trước, đặt kết quả vào đường dẫn trên và giữ các bảng nguồn nghiên cứu ở `outputs/research/m04`.

```powershell
python -m experiments.m04.restore_template
python -m experiments.m04.manifest record ../m04-protected.json
python -m experiments.m04.data
python -m experiments.m04.forensics
python -m experiments.m04.protocol
python -m experiments.m04.measure
python -m experiments.m04.select
python -m experiments.m04.pose
python -m experiments.m04.select lock
python -m experiments.m04.pose held
python -m experiments.m04.paired
python -m experiments.m04.results
python -m experiments.m04.fallback
python -m experiments.m04.diagnostics
python -m experiments.m04.benchmark
python -m experiments.m04.run
python tests/verify_m04.py
python -m experiments.m04.manifest verify ../m04-protected.json
python -m experiments.m04.finish
python tests/run_notebooks.py m04
python -m pytest -q
python -m pip check
```

Trước `finish` bắt buộc xác minh tệp gốc và M1–M3 bằng danh mục SHA-256 lập trước khi chạy, ghi kết quả `study/protected.json` trên chính máy thực nghiệm. Mã `run` từ chối ghi đè cây xử lý cũ. Các bảng `policy` và `official` trong thí nghiệm lần lượt là bộ lọc thử nghiệm và bộ khớp xoay đã khóa. `guarded` mới là nhánh xuất ảnh. Số đo lô thử ban đầu được lưu ở `study/trial`. Tệp `v1_v2_comparison.csv` tách `held`, `historical` và `replay`. Xem `study/losses.csv` và `study/release_failures.csv` để tra ca xấu.

---

## Lịch sử V1 ngày 21/12/2026

## Chia nguồn và khóa

Dùng 100 mã ảnh duy nhất, 40 đốm vòng, 40 mốc sương và 20 lá khỏe. Giữ phân nhóm nguồn của M2 với 50 hiệu chuẩn, 25 xác thực và 25 giữ riêng, cùng tỷ lệ lớp. Loại cả hai đầu cặp gần trùng từng được phát hiện tại M2, nguồn trùng mã băm RGB, nguồn từng dùng cho giả lập M1 và M3, ngân hàng và danh sách hiệu chuẩn được ghi tại M3, cùng ảnh đang chờ rà soát. Kiểm tra lại 100 mã băm RGB sau M3. Nhãn chỉ dùng lấy mẫu và thống kê.

Có 75 nguồn thuộc hiệu chuẩn M1 cũ và 50 nguồn từng dùng hiệu chuẩn quang học M2. Các mặt nạ M2 được giữ cố định khi thêm nhiễu ở đầu vào M4. Ảnh tham chiếu trước suy giảm chỉ dùng sinh biến thể và chấm sau dự đoán. Đây là kiểm tra phục hồi có điều kiện trong PlantVillage. Chưa kiểm tra ảnh ngoài hiện trường hoặc nhiễu đã có trước khi tạo mặt nạ.

Mỗi nguồn dùng 25 điều kiện, hạt giống 45604 kết hợp mã ảnh và bộ tham số theo SHA-256. Mỗi biến thể được chấm trên cùng 17 nhánh. Bảng kết quả có 42.500 dòng cho 2.500 đầu vào.

- Không thêm nhiễu. Ảnh nguồn có thể vốn có nhiễu.
- Gaussian cùng độ lệch cộng trên RGB tại mỗi điểm, σ = 2, 5, 10, 15, 25, 40 mức xám. Làm tròn và chặn 0–255.
- Muối tiêu tổng tỷ lệ 0,1 / 0,5 / 1 / 3 / 5 / 10%. Muối riêng, tiêu riêng và xung mức ngẫu nhiên mỗi loại 1 và 5%.
- Gaussian rồi muối tiêu theo cặp (10, 1%) và (25, 5%). Gaussian 15 rồi JPEG chất lượng 55 hoặc mờ Gaussian 5×5 σ=1,2. Muối tiêu 3% rồi mờ cùng cấu hình. CLAHE trên Y giới hạn 2 lưới 4×4 rồi Gaussian 10. Khi phối hợp, đích khôi phục là ảnh trước cả hai phép.

Đo 1.250 ca hiệu chuẩn. Quét 97 cấu hình trên 6 nguồn × 17 điều kiện, 9.894 lượt. Bao gồm trung bình, nhị thức và trung vị cạnh 3/5/7/9, Gaussian thêm cạnh 11 với 8 mức σ từ 0,3 tới 3, song phương 24 cấu hình, dẫn hướng 12, trung vị thích ứng 5/7/9, NLM bốn cường độ, Wiener và trung vị trọng số. Hai phương pháp cuối chỉ là đối chứng nhỏ, chưa đủ dữ liệu để kết luận ưu thế ngoài mẫu. Đánh giá ba phương án ưu tiên trên 25 nguồn xác thực, chọn theo hạng trung bình của MAE, MSE và SSIM trên 600 ca có suy giảm.

| Ưu tiên và α tối đa | MAE | MSE | SSIM |
|---|---:|---:|---:|
| Song phương 1 | 6,307 | 197,56 | 0,82683 |
| Gaussian 0,5 | 6,630 | 209,95 | 0,82175 |
| Dẫn hướng 0,75 | 6,777 | 222,52 | 0,81932 |

Khóa phương án song phương, các ngưỡng, hạt giống và mẫu trước khi chạy tập giữ riêng. Xác thực chọn họ dùng M1 thích ứng, lượt đánh giá chính thức gọi M1 nghiên cứu khi nghi nhiễu. Không dùng kết quả giữ riêng để chọn lại. Mã băm tham số `1d2b90d2ddd530d6e7fff17018cc7a8c518b3f4b6634dba0a3e3405e5c916db4`. Quy tắc cố định trong mã đi kèm cùng phiên bản Git.

## So sánh ghép cặp

Từng ô PSNR là trung bình số dB từng biến thể. Chỉ tính 24 ca có suy giảm mỗi nguồn. Tất cả 100 đối chứng không thêm nhiễu đều được giữ nguyên, kể cả 25 đối chứng giữ riêng.

| Tập | n | PSNR giữ → lọc | SSIM giữ → lọc | MAE giữ → lọc |
|---|---:|---:|---:|---:|
| Hiệu chuẩn | 1.200 | 24,151 → 30,040 | 0,69210 → 0,82522 | 8,939 → 6,369 |
| Xác thực | 600 | 24,170 → 30,204 | 0,68916 → 0,82683 | 8,966 → 6,307 |
| Giữ riêng | 600 | 24,168 → 29,975 | 0,69736 → 0,82479 | 9,001 → 6,462 |

Lấy mẫu lại 2.000 lần theo 25 mã nguồn giữ riêng, giữ toàn bộ biến thể cùng nguồn trong mỗi lần lấy. Khoảng phân vị 95% của chênh lệch ghép cặp với giữ nguyên là +5,377 đến +6,264 dB, SSIM +0,11461 đến +0,13958 và MAE −2,709 đến −2,364. Đây là bất định theo nguồn trong thiết kế hiện tại.

| Đại lượng M4 giữ riêng | Trung bình | Độ lệch chuẩn | P5 | Trung vị | P95 |
|---|---:|---:|---:|---:|---:|
| PSNR | 29,975 | 8,129 | 19,320 | 28,958 | 43,555 |
| SSIM | 0,82479 | 0,18772 | 0,44323 | 0,90509 | 0,99752 |
| MAE | 6,462 | 6,840 | 0,070 | 3,800 | 20,070 |

### Bảng PSNR bắt buộc và bộ lọc mở rộng

Cột Gaussian và muối tiêu mỗi cột có 150 biến thể giữ riêng. Cột chung gồm đủ 600 ca. Bộ lọc cố định tác động lên độ sáng, tái tạo RGB có chặn miền. Chính sách có thêm nhánh thay xung từng kênh. Chênh lệch phản ánh cả cơ chế bảo toàn màu và chọn vùng.

| Phương pháp | Gaussian dB | Muối tiêu dB | Chung dB | SSIM | MAE | Tỷ lệ MSE tăng |
|---|---:|---:|---:|---:|---:|---:|
| Giữ nguyên | 27,600 | 24,072 | 24,168 | 0,69736 | 9,001 | 0% |
| Trung bình 3 | 23,015 | 22,719 | 22,668 | 0,52441 | 13,838 | 57,17% |
| Nhị thức 3 | 24,173 | 23,715 | 23,623 | 0,62396 | 12,364 | 47,33% |
| Gaussian 5 σ=1 | 23,650 | 23,359 | 23,239 | 0,57498 | 12,938 | 52,33% |
| Trung vị 3 | 22,727 | 23,574 | 23,012 | 0,55779 | 12,556 | 57,50% |
| Trung vị thích ứng tối đa 7 | 23,347 | 26,230 | 24,513 | 0,71219 | 9,138 | 47,83% |
| Song phương 5 | 25,676 | 21,948 | 23,053 | 0,63274 | 11,548 | 67,50% |
| Dẫn hướng 5 | 27,329 | 24,016 | 24,279 | 0,69497 | 9,502 | 20,50% |
| Trung bình phi cục bộ | 26,174 | 22,800 | 23,417 | 0,65435 | 10,594 | 65,00% |
| M4 | 29,083 | 35,374 | 29,975 | 0,82479 | 6,462 | 1,83% |

Chọn trung vị thích ứng làm đối chứng cố định theo PSNR xác thực. M4 hơn 5,462 dB, khoảng 95% theo nguồn từ 5,325 đến 5,594 dB. Trung vị toàn ảnh có thể giảm xung nhưng chi phí làm mờ ở phần còn lại rất lớn khi xung thưa. Vì thế giữ cách thay chọn lọc. NLM cố định có thời gian tạo ảnh trung bình 34,01 ms và suy giảm ở 65% trường hợp. Không đưa NLM vào luồng mặc định.

### Đóng góp thành phần

| Nhánh tích lũy | PSNR | SSIM | MAE | Δab | Tỷ lệ suy giảm |
|---|---:|---:|---:|---:|---:|
| Nhận diện loại | 29,992 | 0,82160 | 6,506 | 0,550 | 7,67% |
| Mức nhiễu | 30,134 | 0,82765 | 6,344 | 0,542 | 5,17% |
| Cạnh thích ứng | 30,152 | 0,82687 | 6,286 | 0,544 | 5,17% |
| Bảo toàn biên | 30,528 | 0,84536 | 5,845 | 0,548 | 2,83% |
| Trộn thích ứng | 30,552 | 0,84585 | 5,786 | 0,539 | 2,83% |
| Bảo vệ theo vùng | 30,301 | 0,84039 | 6,197 | 0,474 | 2,00% |
| Điều kiện an toàn | 30,032 | 0,82648 | 6,424 | 0,402 | 1,83% |
| M4 có chặn của M1 | 29,975 | 0,82479 | 6,462 | 0,396 | 1,83% |

Tỷ lệ suy giảm tính theo MSE so với giữ nguyên. Cạnh thích ứng tăng PSNR ít và SSIM giảm nhẹ. Phần bảo vệ theo vùng giảm sai lệch biên tuyệt đối từ 0,1304 xuống 0,0956 nhưng hy sinh 0,251 dB. Chính sách đầy đủ ưu tiên an toàn, kém nhánh trộn 0,577 dB. Khi đổi từ nhánh chọn cạnh sang bảo toàn biên, cách xử lý hỗn hợp cũng thay đổi. Không thể quy toàn bộ lợi ích cho riêng bộ lọc song phương.

Trên 600 ca giữ riêng có 247 lượt chuyển mạch, 185 lượt song phương và 168 giữ nguyên. 421 cải thiện, 11 giảm, 168 hòa. 5 ca giảm thuộc Gaussian và 6 ca thuộc xung ngẫu nhiên. Ca xấu nhất `6e72ec15215fb524` ở σ=10 giảm 0,649 dB. Kết hợp Gaussian với JPEG hoặc mờ và xung với mờ đều giữ nguyên. Với nhiễu hỗn hợp Gaussian và muối tiêu, PSNR tăng từ 20,032 lên 24,491 dB.

Giới hạn lựa chọn lý tưởng trong 17 nhánh đạt 30,807 dB, cách M4 0,832 dB. Có 80 ca giữ nguyên dù một nhánh khác có PSNR cao hơn. Cực trị độc lập cho SSIM đạt 0,85519 và MAE thấp nhất 5,392. Các cực trị không nhất thiết đến từ cùng một phương pháp. `oracle.csv` có lựa chọn riêng cho sai lệch biên. Các chỉ số lý tưởng chỉ có sau khi đối chiếu tham chiếu.

### Ảnh hưởng của lớp, màu và kết cấu

| Nhóm giữ riêng | Số biến thể | PSNR M4 | SSIM M4 | MAE M4 | Số giảm |
|---|---:|---:|---:|---:|---:|
| Đốm vòng | 240 | 29,668 | 0,82486 | 6,419 | 3 |
| Mốc sương | 240 | 30,817 | 0,82833 | 6,187 | 1 |
| Khỏe | 120 | 28,906 | 0,81757 | 7,097 | 7 |

MSE toàn khung giảm từ 506,468 xuống 216,444, trung bình RMSE giảm từ 19,549 xuống 11,588. MAE lá từ 9,271 xuống 7,085. MAE trên vùng ứng viên khả dụng từ 9,504 xuống 7,775. MAE vùng phẳng giảm 2,499 mức. Tỷ số biên mạnh trung bình so với tham chiếu là 0,953 và tỷ số độ lớn gradient trên vùng ứng viên là 1,040. Sai lệch biên tuyệt đối trung bình tăng từ 0,0943 lên 0,0966. Tỷ lệ kênh chạm biên toàn ảnh giảm từ 2,325% xuống 1,031%. ΔE76 và Δab trung bình vùng lá so với ảnh bị suy giảm là 1,489 và 0,396. Thay đổi màu và sai số phục hồi là hai phép đo khác nhau.

Thử thêm trên 10 nguồn hiệu chuẩn, song phương cạnh 5, σ màu 30, σ vị trí 2. Quét α 0 / 0,15 / 0,25 / 0,50 / 0,75 / 1 cho các cách dịch sáng. Tại α=1 với nhiễu cộng chung σ=15, Δab từng kênh RGB 0,737, RGB liên kênh 0,697, Y 0,379, L* 0,505, dịch sáng 0,352, riêng lá 0,332, bảo vệ theo vùng 0,201. Bảo vệ theo vùng giữ tỷ số kết cấu ứng viên 0,893 thay vì 0,714 khi dịch đều, nhưng MAE RGB tăng từ 8,896 lên 9,285. Khi nhiễu độc lập từng kênh, lọc RGB riêng cho MAE 8,900 tốt hơn 12,106 của phương án bảo vệ theo vùng. Cần thận trọng khi áp dụng cho nhiễu màu.
