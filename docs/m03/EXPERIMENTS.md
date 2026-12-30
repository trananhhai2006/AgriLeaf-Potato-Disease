# Thiết kế và kết quả thực nghiệm

[Chuyển tới đợt nâng cấp M3](#m3-optimization). Các bảng trước phần này là đối chứng V1, lưu tại `outputs/research/m03/v1/`.

## Kết quả lịch sử V1 tại thẻ m03-v1-before-optimization

Bước đầu kiểm 7 tệp mỗi ảnh, tái tạo RGB theo Gamma đã ghi, xác minh NPY, màu, mặt nạ, mã ảnh, giao thức, khóa M2 và các tổng bàn giao. Ảnh chồng lớp chỉ được đọc để kiểm tra kiểu và hình học. Kế thừa mã nguồn M2 cho cả ba dạng ảnh, kiểm tra băm RGB và ba cặp gần trùng đã biết không vượt ranh giới tập. Mỗi biến thể kế thừa mã trước khi gây suy giảm. Không dùng nhãn lớp để chọn tham số.

| Tập M2 | Tổng | Hậu kiểm | Giữ | Khớp | CLAHE toàn khung | CLAHE lá | Cảnh báo cũ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hiệu chuẩn |1373|327|1035|332|4|2|196 → 165|
| Xác thực |347|68|244|101|1|1|53 → 38|
| Giữ riêng |432|88|332|99|1|0|58 → 47|

Các nguồn đã được dùng ở M1 hoặc M2. Tập giữ riêng đánh giá cấu hình M3 sau khóa, chưa có tập ảnh hiện trường độc lập. Đọc bảng cũ để đối chiếu hợp đồng trước khi chọn cấu hình. Không tính kết quả M3 giữ riêng khi hiệu chuẩn.

## Khóa tham số

Hạt giống 45603. Sau [chọn tham chiếu](REFERENCE_SELECTION.md), lấy 32 ảnh hiệu chuẩn khác bằng hạt giống cố định. Trên 12 ảnh đầu × năm suy giảm vừa, so 5 cách khớp và tích 6 giới hạn (0,5 đến 4) với 4 lưới (2, 4, 8, 16). Thử cửa sổ 3, 5, 7, 15, 31 trên 4 ảnh đầu × năm. Mỗi họ chọn hạng trung bình tốt nhất của sai số tuyệt đối và bình phương vùng lá. Khớp ảnh đơn đạt 22,14 và 755,32. CLAHE 2×2 giới hạn 4 đạt 22,35 và 807,19. Cửa sổ 31 đạt 23,51 và 869,69 trên mẫu nhỏ hơn. Cửa sổ chỉ giữ cho đối chứng. Tỷ lệ trộn 25% và vành 6 điểm đặt trước nhằm giới hạn mức can thiệp, chưa xác nhận là tối ưu.

Lấy phân vị 10, 50, 90 của 999 ảnh đủ điều kiện cho độ sáng, tương phản và của 32 mẫu cho chênh sáng theo ô. Kích hoạt khi sáng ngoài [94,56, 136,62], độ lệch chuẩn dưới 29,00 hoặc chênh sáng trên 68,42 mức, cùng các điều kiện [điều phối](ALGORITHMS.md). Tâm tương ứng 113,97, 37,12 và 46,84. Đây là chuẩn nội bộ theo phân bố lá. Không thay ngưỡng M1.

Trong 64 lượt khớp và CLAHE nhẹ, dùng phân vị 95 cho sai lệch và phân vị 5 cho giữ biên, có trần bảo toàn đặt trước để một số mẫu xấu không đẩy ngưỡng quá rộng. Khóa Δab ≤ 0,3293, tăng tỷ lệ chạm biên kênh ≤ 0,005, hai tỷ số nhiễu ≤ 1,32, sai lệch Sobel vành ≤ 25, tỷ số biên mạnh ≥ 0,9070 và biên ứng viên ≥ 0,9041 khi có phép đo. Xem `search.csv`, `guard_fit.csv` trong `outputs/research/m03`. Cấu hình đóng gói từ đó được kiểm mã băm trước khi áp dụng.

## Đối chứng cùng 24 ảnh

Lấy 12 nguồn không hậu kiểm mỗi tập xác thực và giữ riêng. Mỗi nguồn chạy 26 phương án. Trích trung bình 12 ảnh giữ riêng từ `outputs/m03/ablation_results.csv`. Chỉ báo nhiễu đo tần số cao trên cùng điểm trơn, 1 là bằng trước. Độ lệch chuẩn tính trên lá ở thang 255.

| Phép biến đổi | Độ lệch chuẩn | Tỷ số nhiễu | Δab |
|---|---:|---:|---:|
| Giữ nguyên |38,47|1,000|0|
| Cân bằng toàn ảnh |57,43|1,726|0,799|
| Khớp ảnh đơn |36,45|1,023|0,598|
| Khớp trung bình ngân hàng |34,77|0,977|0,523|
| Cục bộ 31 |66,58|2,676|1,223|
| Cân bằng thích ứng 8×8 |66,49|2,413|1,148|
| CLAHE mặc định OpenCV |66,46|2,412|1,147|
| CLAHE 8×8 giới hạn 2 |57,33|1,843|0,820|
| CLAHE 2×2 giới hạn 4 |59,78|1,799|0,860|
| CLAHE riêng lá, chuyển mềm |67,91|2,074|1,045|
| CLAHE 25%, giảm giới hạn khi cần |43,44|1,192|0,247|
| Thêm điều kiện nhiễu |43,44|1,192|0,247|
| Chính sách đầy đủ |38,25|1,002|0,067|

Các phép riêng đầu bảng dùng toàn cường độ để thấy rủi ro. Hai hàng CLAHE nhẹ trùng kết quả trên mẫu này, chưa chứng minh ích lợi riêng của bước giảm giới hạn. Xử lý cục bộ và AHE bị loại khỏi danh sách tự động do tăng tần số cao. Cân bằng toàn ảnh vẫn là ứng viên khi tương phản thấp nhưng không được chọn trong lô. Có 2/12 ảnh qua chính sách giảm tỷ số tương phản ứng viên. Trên cùng phép CLAHE 25%, Δab của ảnh xám, tách kênh RGB, Y, L*, V và dịch chung có chặn lần lượt 26,565, 4,222, 0,327, 0,538, 1,563 và 0,247. Dịch chung được giữ vì bảo toàn hiệu kênh. Bảng `method_comparison.csv` lưu cả các phương án áp bảng riêng lá, toàn ảnh, vùng ngoài ứng viên và chuyển biên mềm.

## Phục hồi giả lập

Mười nguồn sau M2, năm xác thực và năm giữ riêng. Mỗi nguồn có ba mức của thiếu sáng, thừa sáng, tương phản thấp, chiếu sáng không đều, bóng, đốm sáng, Gamma và chiếu sáng kết hợp lần lượt nhiễu Gaussian, muối tiêu, nén JPEG hoặc mờ. Cố định mặt nạ M2. `synthetic_evaluation.csv` có 330 biến thể × 5 phương án. Tham chiếu là ảnh xám trước gây suy giảm. Bảng dưới lấy trung bình từng ảnh trên 165 biến thể giữ riêng. Sai lệch chênh sáng so sánh biên độ sáng theo ô với ảnh nguồn.

| Phương án | Sai số tuyệt đối | PSNR (dB) | SSIM | Sai lệch chênh sáng |
|---|---:|---:|---:|---:|
| Giữ nguyên |26,766|19,285|0,8303|18,553|
| Khớp 25% |23,991|20,097|0,8593|15,255|
| CLAHE 25% |24,366|19,627|0,8444|17,424|
| CLAHE lá 25% |26,073|19,163|0,8413|18,976|
| Tự động |26,886|19,227|0,8297|18,286|

Tự động chọn giữ 140, khớp 20, CLAHE 3, cân bằng 1 và CLAHE lá 1. Thiếu sáng tăng từ 14,835 lên 15,391 dB. Bóng cục bộ giảm từ 25,533 xuống 24,944 dB, chiếu sáng không đều giảm từ 19,263 xuống 19,150 dB. Trên xác thực, giữ nguyên đạt 19,113 dB và 0,82495, tự động đạt 19,173 dB và 0,82487. Lợi ích phục hồi trung bình của bộ tự động chưa được chứng minh. Khớp cố định tốt hơn trung bình trên giả lập nhưng không kiểm soát từng ca rủi ro. Không đổi lựa chọn sau khi xem kết quả.

## Đối chiếu ảnh thật V1

Xem biên bản tại thẻ V1 để đối chiếu. Trên 541 ảnh thay đổi, khoảng cách phân bố lá tới tham chiếu giảm 21,107 → 15,918 mức, độ lệch chuẩn lá 36,745 → 36,689, biên độ sáng theo ô 49,880 → 49,389. Đây là dịch chuyển phân bố, chưa phải bằng chứng cải thiện quan sát. Chạy lại M2 riêng trên 32 ảnh đầu thay đổi và 4 ảnh giữ nguyên trong bảng để đo độ nhạy. Trên 32 ca thay đổi, giao trên hợp trung bình của lá 0,9953, ứng viên 0,9221 và đường biên lá 0,8442. Tỷ lệ diện tích ước tính đổi trung bình +0,033 điểm phần trăm khi có đủ hai phép đo. Mẫu thuận tiện, không đại diện toàn bộ. Không dùng mặt nạ tính lại để ghi đè M2.

<a id="m3-optimization"></a>

## Thử nghiệm nâng cấp M3 · thuật toán 2.0

### Từ thất bại V1 đến thiết kế đối chứng

Đã chạy lại mã tại `1da590a` trên 165 ca giữ riêng cũ. Phương pháp và PSNR từng ca khớp hồ sơ. Trong 140 ca giữ nguyên, 115 có một phép khác đạt PSNR cao hơn. Nếu được nhìn ảnh nguồn và chọn riêng cực trị từng thước đo trong năm nhánh cũ, giới hạn đạt MAE 22,442, PSNR 20,530 dB và SSIM 0,86910. Ba cực trị có thể thuộc ba phép khác nhau. Bộ chọn thực tế chỉ quan sát ảnh suy giảm, hai mặt nạ và trạng thái M2.

Đợt mới lấy 100 mã từ PlantVillage theo tập M2 đã dùng trong dự án. Loại 10 nguồn giả lập cũ, 32 nguồn đầu bảng tham chiếu, các nguồn hiệu chuẩn chuyên sâu cũ, các cặp gần trùng đã biết và danh sách hậu kiểm M2. Khử trùng bằng SHA-256 RGB. Lấy 40 ảnh đốm vòng, 40 mốc sương, 20 khỏe nhằm có đủ đại diện. Chỉ dùng lớp khi lấy mẫu và báo cáo. Việc loại ảnh hậu kiểm khiến mẫu thiên về đầu vào có mặt nạ khả dụng. Giữ mặt nạ khi gây suy giảm nên phép đo không bao gồm sai số do chạy lại M2 trên ảnh xấu.

Chia trước biến đổi thành 50/25/25 nguồn, mỗi nguồn 11 dạng × 3 mức trong [mã tạo suy giảm](../../experiments/m03/synthetic.py). Hạt giống 60317 ghép mã ảnh, giữ quy tắc gây suy giảm của V1. Không dùng chẩn đoán M1 từ ảnh trước suy giảm khi ra quyết định. Tham chiếu phục hồi là ảnh M2 trước suy giảm, có thể còn khuyết điểm. Nguồn mới đối với thực nghiệm giả lập này vẫn thuộc kho dữ liệu đã dùng cho M1, M2 và lô M3 trước.

### Chọn cấu hình trước khi đánh giá giữ riêng

- Trên 12 nguồn hiệu chuẩn × 6 suy giảm vừa, thử 25 cấu hình tham chiếu và 24 cấu hình CLAHE. Chọn [trung vị 32 nguồn](REFERENCE_SELECTION.md) và lưới 2×2, giới hạn 4. CLAHE đạt MAE 24,222. Đo riêng bốn cách tái tạo màu. Δab trung bình trên lá khi dùng Y, L*, V và dịch đều các kênh có chặn lần lượt 0,592, 0,476, 1,363 và 0,246.
- Thử α bằng 0, 0,10, 0,15, 0,25, 0,35, 0,50, 0,65, 0,75 và 1 trên toàn ảnh, trong lá, theo ô và thay đổi theo không gian. Khớp mềm với ảnh vàng trên toàn ảnh cho MAE 27,053 ở 0, 24,257 ở 0,25 và 20,521 ở 0,75. Trong lá, tốt nhất đạt 24,205 ở 0,75. Theo ô, tốt nhất đạt 26,785 ở 0,50. Giới hạn vận hành 0,65 đặt trước bước xác thực để giảm rủi ro đổi quá mức. Các giá trị này thuộc phép thử riêng, không phải kết quả bộ chọn.
- Trên 825 biến thể xác thực, phương án giới hạn mức pha ở 0,25 đạt MAE 28,140, PSNR 19,158, SSIM 0,83090. Cho phép điều chỉnh tới 0,65 đạt 28,114, 19,176 và 0,83084. Thêm ứng viên theo vùng đạt 28,063, 19,201 và 0,83107. Chọn theo hạng trung bình của ba chỉ số, khóa phương án theo vùng rồi mới chạy 25 nguồn giữ riêng. Không chọn ngưỡng theo kết quả cuối.

### So sánh trên cùng đầu vào

MAE là sai số tuyệt đối trung bình theo mức xám, càng nhỏ càng tốt. PSNR là tỷ số tín hiệu đỉnh trên nhiễu theo dB và SSIM là độ tương đồng cấu trúc, càng cao càng tốt khi so với ảnh trước suy giảm. Đo toàn khung từng ảnh rồi lấy trung bình, ghi thêm MAE trong lá. Màu, biên và tần số cao so với chính ảnh suy giảm trước M3 để tách tác động của phép biến đổi.

| Tập | N biến thể | Giữ nguyên · MAE / PSNR / SSIM | V1 | V2 |
|---|---:|---:|---:|---:|
| Hiệu chuẩn | 1.650 | 28,484 / 19,043 / 0,83197 | 28,475 / 19,118 / 0,83237 | 28,339 / 19,168 / 0,83280 |
| Xác thực | 825 | 28,172 / 19,077 / 0,83021 | 28,187 / 19,175 / 0,83050 | 28,063 / 19,201 / 0,83107 |
| Giữ riêng | 825 | 28,257 / 19,025 / 0,83104 | 28,275 / 19,086 / 0,83113 | 28,146 / 19,151 / 0,83193 |

Lấy mẫu lại 2.000 lần theo 25 mã nguồn giữ riêng, giữ trọn 33 biến thể mỗi mã. Khoảng 95% cho V2 trừ V1 là [−0,238, −0,028] MAE, [+0,014, +0,121] dB và [+0,00052, +0,00108] SSIM. So với giữ nguyên, các khoảng là [−0,232, +0,012], [+0,065, +0,187] và [+0,00046, +0,00125]. Cải thiện MAE so với giữ nguyên còn bất định. Chọn V2 vì cả ba trung bình đều tốt hơn hai đối chứng, kết quả ghép cặp với V1 cùng hướng, số ca giảm PSNR ít hơn và có điều kiện bảo vệ tối.

### Phân tích giới hạn lựa chọn và sai quyết định

Trên 825 ca giữ riêng, cả hai bản giữ 573 ca vì yêu cầu rà soát và 85 ca không có nhu cầu. V1 bác hết ứng viên trên 64 ca, V2 còn 8. Số ca tăng / giảm / ngang PSNR so với giữ nguyên là 62 / 41 / 722 ở V1 và 120 / 39 / 666 ở V2. V2 dùng 75 khớp, 48 theo vùng, 31 CLAHE lá, 4 CLAHE toàn ảnh và 1 cân bằng. Trong 16 nhánh, giới hạn nếu biết đáp án là 21,225 MAE, 21,322 dB và 0,87544 SSIM. Khoảng cách PSNR giảm từ 2,235 xuống 2,170 dB. Có 705 rồi 653 ca giữ nguyên trong khi có nhánh đạt PSNR cao hơn. Nhiều nhánh vi phạm điều kiện an toàn, nên số này không đồng nghĩa lỗi quyết định đã xác minh.

Đối với V1, 19 ca chọn khớp khi CLAHE toàn ảnh đạt PSNR cao hơn và 7 ca chọn một dạng CLAHE khi khớp vượt CLAHE toàn ảnh. Phép đếm sau dùng đối chứng toàn khung, không đại diện riêng cho CLAHE lá. Giữ phép khớp V1 và chỉ đổi α từ 0,25 sang 0,10 hoặc 0,50 cho PSNR 19,981 → 19,449 hoặc 20,744. Giảm α thắng trên 241 ca, tăng α thắng trên 489 ca. Đổi sang trung vị hoặc tham chiếu gần nhất trong ngân hàng V1 ở 0,25 cho 19,967 hoặc 19,806 dB. Không có một tham chiếu hay mức pha tốt nhất cho mọi ảnh. Xem `alternatives.csv` và `policy_comparison.csv`, gồm cả lý do bác, phép tốt nhất từng chỉ số và chỉ số M1 trước/sau.

### Đối chứng từng thành phần trên 825 biến thể giữ riêng

Các nhánh đo riêng hoặc bổ sung theo cụm. Không diễn giải mọi cặp dòng liền kề như chỉ khác đúng một biến. Cột cuối là tỷ lệ PSNR giảm so với giữ nguyên. Tỷ số tần số cao đo trên vùng có độ lớn đạo hàm thấp trước biến đổi.

| Nhánh | MAE | PSNR | SSIM | Δab | Tần số cao | Giảm |
|---|---:|---:|---:|---:|---:|---:|
| V1 |28,275|19,086|0,83113|0,024|1,006|4,97%|
| Chọn đơn giản theo vấn đề |27,943|19,285|0,83236|0,057|1,016|5,70%|
| Cân bằng toàn ảnh |26,508|19,295|0,85187|0,279|1,246|62,06%|
| Khớp V1 |24,863|19,981|0,86075|0,276|1,046|24,73%|
| Khớp mềm cố định |24,921|19,905|0,85184|0,274|1,007|25,09%|
| Trộn thích ứng với ảnh vàng |24,813|20,026|0,85466|0,297|1,029|27,03%|
| Khớp trung vị 32 |25,007|19,962|0,85296|0,270|1,016|22,42%|
| CLAHE V1 |25,114|19,599|0,84723|0,270|1,241|32,85%|
| CLAHE thích ứng |26,342|19,527|0,84797|0,143|1,124|22,42%|
| CLAHE lá V1 |27,391|18,991|0,84264|0,317|1,304|54,06%|
| Dịch theo vùng |27,879|19,192|0,83245|0,116|1,000|26,42%|
| Chọn theo chiếu sáng |24,966|19,990|0,85297|0,250|1,029|19,64%|
| Thêm chặn nhiễu |26,166|19,760|0,84742|0,158|1,031|12,48%|
| Thêm bảo vệ tối |27,525|19,365|0,84146|0,072|1,054|13,58%|
| V2 đầy đủ |28,146|19,151|0,83193|0,028|1,017|4,73%|

Trộn thích ứng riêng đạt PSNR trung bình cao nhất nhưng giảm trên 223 ca, tệ nhất −9,33 dB. Khớp V1 cố định cho SSIM cao nhất nhưng giảm trên 204 ca. Khớp trung vị có ca giảm 11,81 dB. Không đưa các nhánh thiếu kiểm tra an toàn vào sử dụng độc lập. Bảo vệ tối giảm đổi sắc, đổi lại có thể cản phục hồi thiếu sáng. CLAHE thích ứng giảm chỉ báo tần số cao so với CLAHE V1 nhưng chưa cải thiện PSNR trung bình.

### Tái lập

Dùng bản làm việc riêng với đủ lịch sử Git, bộ dữ liệu, M1, M2 và ảnh vàng đúng mã băm. Đối chứng lấy từ thẻ `m03-v1-before-optimization`. Nếu chưa có đối chứng cục bộ, chạy theo tài liệu tại thẻ trong bản làm việc riêng, kiểm tra và sao lưu trước khi đặt toàn bộ kết quả M3 cũ tại `outputs/research/m03/v1/`. Giữ các bảng nghiên cứu V1 tại `outputs/research/m03/`. Không chạy lại trên thư mục kết quả duy nhất chưa sao lưu. Từ gốc dự án, môi trường `agrileaf`, chạy theo thứ tự sau.

```powershell
$env:OPENBLAS_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
python -m experiments.m03.data
python -m experiments.m03.cohort development
python -m experiments.m03.search
python -m experiments.m03.tune
python -m experiments.m03.freeze
python -m experiments.m03.cohort held
python -m experiments.m03.evaluate held
python -m experiments.m03.evaluate development
python -m experiments.m03.run
python -m experiments.m03.report
python -m experiments.m03.colors
python -m experiments.m03.diagnostics
python -m experiments.m03.analysis
python tests/verify_m03.py
python -m experiments.m03.experiments
python tests/run_notebooks.py m03
python -m pytest -q
python -m pip check
```

Kết quả toàn lô tại `outputs/m03/`. Thống kê theo loại, mức, nguồn, lớp và quyết định nằm trong `outputs/research/m03/optimization/by_*.csv`. Tại cùng thư mục, `distributions.csv` lưu trung vị, độ lệch chuẩn, phân vị 5 và 95, `worst.csv` lưu năm ca bất lợi nhất theo nhánh và tập, `confidence.csv` lưu khoảng lấy mẫu lại. Ảnh giả lập tạo trong bộ nhớ. Mã so sánh V1 chỉ nạp từ Git khi chạy nghiên cứu.
