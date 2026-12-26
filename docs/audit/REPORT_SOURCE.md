# Xử lý ảnh lá khoai tây
Bài tập lớn môn Xử lý ảnh • CSE456
%cover
!classes Ba ảnh đại diện trong tập đánh giá PlantVillage
**Từ đo chất lượng đến kiểm tra giải nén
Sản phẩm gồm một chuỗi xử lý ảnh xám, các phép đối chứng, công cụ điều chỉnh trực tiếp và bộ giải mã độc lập. Báo cáo trình bày số đo trên 30 ảnh thật cùng các ca kiểm thử có kiểm soát.
Nhãn thư mục mô tả nguồn dữ liệu. Hệ thống không đưa ra kết luận bệnh học.
# Phân công và phạm vi trách nhiệm
**Cách tổ chức nhóm
%members
**Điểm bàn giao
Vai trò 1 chuẩn bị ảnh, kiểm tra màu, histogram, thống nhất thang xám và vùng quan tâm. Vai trò 2 nhận ảnh chuẩn hóa, so sánh nhiễu trên cùng nguồn, kiểm tra tọa độ rồi chuyển ảnh lọc về đúng kích thước ban đầu. Vai trò 3 đo biên, kiểm tra làm nét, so từng mảng sau giải mã và tổng hợp số liệu.
Cả nhóm kiểm tra trên một ảnh được cung cấp khi bảo vệ. Mỗi người cần giải thích ít nhất một tình huống từ chối xử lý và chỉ ra số liệu trước, sau trong metrics.json.
# Mục lục
~Trang   Nội dung
%contents
# Danh mục hình
~Trang   Chú thích
%figures
# Danh mục bảng
~Trang   Chú thích
%tables
# 1. Câu hỏi thực nghiệm
**Tóm tắt
Một ảnh có thể sáng hơn nhưng mất gân mảnh sau lọc. Đếm nhiều điểm biên cũng có thể chỉ phản ánh nhiễu. Nhóm theo dõi đồng thời cường độ, độ biến thiên, entropy, gradient, cấu trúc đường biên và chi phí lưu trữ để quan sát các đánh đổi.
@stage Ảnh Early đại diện qua sáu bước biến đổi cường độ
**Mục tiêu
Kiểm tra ba vấn đề. Thứ nhất, tham số nào làm thay đổi dữ liệu chuyển tiếp và tham số nào chỉ thay đổi nhánh đối chứng? Thứ hai, lọc có giúp ổn định đường biên khi thêm nhiễu? Thứ ba, có thể phục hồi chính xác ba mảng cuối chỉ từ một tệp nhị phân hay không?
**Phạm vi suy luận
Thí nghiệm dùng ảnh từng lá, không có mặt nạ chuyên gia cho vùng bệnh. G giảm rõ sau M4 và M5 ở ví dụ trên. Đây có thể là cả suy giảm nhiễu lẫn mất chi tiết. Muốn kết luận về giá trị y học thực vật cần dữ liệu độc lập và tiêu chí khác.
# 2. Dữ liệu và tính toàn vẹn
**PlantVillage trong bản lưu cục bộ [6]
Hai cây thư mục chứa cùng 2.152 nội dung. Thêm 218 tệp trong val đã xuất hiện ở cây chính. Tổng cộng 4.522 tệp JPG có 2.370 bản dư theo SHA-256. Mỗi nội dung giữ một đại diện trong manifest, không xóa bản sao và không thấy xung đột nhãn.
**Phân tập trước khi đo
Tập hiệu chuẩn gồm 637 Early, 635 Late và 101 Healthy. Tập đánh giá gồm 363 Early, 365 Late và 51 Healthy. Chọn ngẫu nhiên 10 ảnh mỗi lớp trong phần đánh giá không thuộc nhóm tính ngưỡng M1, với bộ sinh NumPy và seed 45607. Giữ thứ tự trong sample.json.
!classes Mẫu đầu tiên của mỗi lớp, cùng tỷ lệ khung hình
**Giới hạn định danh
Phân nhóm theo khoảng cách Hamming tối đa 4 trên 64 bit DCT cho ba cặp gần nhau. Phương pháp này không chứng minh hai ảnh là hai lá khác nhau. Lấy mẫu cân bằng chỉ phục vụ kiểm tra kỹ thuật. Không thể dùng tần suất từ mẫu để suy ra tỷ lệ bệnh ngoài đồng.
# 3. Kiến trúc và luồng dữ liệu
!flow Nhánh chính đi từ trái sang phải rồi quay về M7
**Hợp đồng giữa các bước
Pillow giải mã RGB H×W×3, bỏ kênh alpha nếu có. M1 tạo xám H×W. M2 nhận xám và dùng thêm RGB để tính mặt nạ lá, vùng nghi tổn thương. Các mặt nạ nội bộ là bool. Khi ghi ảnh nhị phân, giá trị False và True đổi thành 0 và 255.
M3 nhận ảnh LUT Gamma. M4 tìm mẫu và lọc ảnh M3. M5 cắt đệm và trả lại H×W. M6 dùng mặt nạ từ M2 để hạn chế làm nét. Hộp M4 chỉ giới hạn phép đếm biên bổ sung khi có khớp. M7 nhận xám M6, ROI M2 và biên Canny M6 ở kiểu uint8.
**Hai cách chạy
CLI minh họa chọn bộ lọc và ghi từng bước. Các API nghiên cứu RGB có chính sách chấp nhận riêng, dùng khóa cấu hình và bằng chứng từ bước trước. Notebook nghiên cứu có thể cần hồ sơ cục bộ. Kết quả dưới đây thuộc CLI trừ khi ghi rõ khác.
# 4. M1 • Chất lượng ban đầu
**Từ RGB đến độ sáng
Với R, G, B là cường độ 8 bit, đặt Y = floor((299R + 587G + 114B + 500)/1000). Mở rộng kiểu trước khi nhân. Ví dụ đỏ, lục và lam bão hòa cho 76, 150 và 29. Theo quy ước trong dự án, dùng x = Y/255 để so ảnh trên cùng thang.
!gray Xám gốc và hai phép minh họa dùng chính xám đó
@qa Ba ảnh đại diện tại M1
=G = Σ √((Δhàng x)² + (Δcột x)²) / N
=µ = Σx/N     σ² = Σ(x − µ)²/N     E = −Σ p log₂(p)
N là số pixel. p là tần suất mức xám và bỏ các mức không xuất hiện. Sai phân tiến theo hàng, cột được đặt bằng 0 ở hướng thiếu láng giềng. G bằng trung bình độ dài vector hai sai phân. Đo lại đúng công thức này tại M6.
# 4.1. Ngưỡng tự kiểm tra
**Quy trình
Đếm 256 mức → chuẩn hóa → tính µ, σ², E và G → so với ngưỡng legacy → ghi qa_baseline.json. Các ngưỡng cố định dùng cho demo, không được ước lượng lại từ 30 ảnh.
=µ < 0,404855 hoặc µ > 0,590036     σ² < 0,013328
=E < 6,69476 bit     G < 0,052790
Các số in đã làm tròn. Khi so sánh, chương trình dùng giá trị đầy đủ trong configs/m03_histogram.json. G thấp chỉ gợi ý mờ vì lá ít họa tiết cũng có thể cho G thấp.
**Ví dụ tính tay
Ma trận hai hàng giống nhau [0, 255] có µ = 0,5, σ² = 0,25, E = 1 bit và G = 0,5. Hai điểm cột đầu có sai phân ngang bằng 1, hai điểm còn lại bằng 0. Nếu đo trực tiếp trên byte, trung bình tăng 255 lần và phương sai tăng 65.025 lần.
**Ca biên
Ảnh toàn đen và toàn trắng đều có phương sai, entropy và G bằng 0. Cờ tối hoặc sáng giúp phân biệt hai trường hợp. Tăng entropy bằng nhiễu ngẫu nhiên sẽ không tự tạo ra cấu trúc có ích.
# 5. M2 • Điều khiển cường độ
**Tạo bảng rồi tra cứu
Mỗi hàm biến đổi sinh 256 giá trị, làm tròn nửa lên sau khi chặn miền. Tra cứu T[Y] chỉ cần một chỉ số mỗi pixel. Với Gamma, khi không truyền cờ, ảnh tối dùng 0,8, ảnh sáng dùng 1,2, còn lại dùng 1.
=T[i] = 255(i/255)^γ     Âm bản = 255 − i     Log = 255 ln(1+i)/ln(256)
!gamma Cùng ảnh Early, thay đường cong biến đổi
Y và LUT tính theo mức xám 8 bit [1]. Stretch dùng P2 và P98, hai phân vị nội suy trên histogram. Giá trị trong khoảng được ánh xạ tuyến tính đến 0…255 và hai đuôi bị cắt. Nếu hai phân vị trùng, giữ ảnh. Gamma giữ thứ tự nhưng có thể gộp mức sau lượng tử hóa.
**Thử thay một biến
Giảm Gamma từ 1 còn 0,65 làm µ M2 tăng từ 0,4995 lên 0,6192. Đây là kết quả trước matching. M3 có thể thu hẹp khác biệt vì matching dựa trên thứ hạng.
# 5.1. Ba loại mặt nạ
=ROI = 255 nếu A ≤ Y₂ ≤ B, còn lại bằng 0. Diện tích (%) = 100 × số điểm ROI / N.
!roi Đối chiếu chọn mức xám với vùng nghi tổn thương
@roi Ngưỡng mặc định A = 33 và B = 78
**Cách đọc
Slicing loại 1 xóa nền, loại 2 để nguyên nền và nâng vùng chọn lên trắng. Mở rộng khoảng chỉ làm số điểm chọn tăng hoặc giữ nguyên với cùng ảnh đầu vào. Thay Gamma có thể dịch điểm qua cả hai ngưỡng.
Mặt nạ lá xác định vùng được xử lý. Vùng nghi tổn thương lấy từ RGB trước hiệu chỉnh để tránh đổi sắc giả. ROI có thể nằm cả trên nền. Không thay thế ba khái niệm này cho nhau khi tính diện tích.
# 6. M3 • Phân bố mức xám
**Từ tần số tới ánh xạ
Với h(k) điểm ở mức k, PDF rời rạc p(k) = h(k)/N và CDF F(k) = Σ p(j) với j ≤ k. Cân bằng dùng CDF đã trừ mức dương đầu tiên, đưa về 0…255. Matching tìm mức j nhỏ nhất có F tham chiếu đạt F đầu vào trên tập mức có khối lượng.
!match Cân bằng toàn cục và đối sánh PNG V1
!hist Phân bố xác suất và tích lũy ở ba bước
Ảnh tham chiếu e026e107e041cfa5 lấy sau Gamma M2 và kiểm tra SHA trước khi dùng. CLI dùng toàn khung PNG. API nghiên cứu dùng ngân hàng histogram. Mức rời rạc trùng nhau làm phân bố sau khớp chỉ xấp xỉ đích.
# 6.1. Tương phản cục bộ
!local Ảnh Early đã khớp và hai cách xử lý theo ô
@local Kết quả định lượng cùng đầu vào M3
**Chọn CLAHE
Theo nguyên lý CLAHE [3], chia ảnh thành lưới 8×8, lập bảng theo ô, nội suy giữa bảng lân cận. AHE dùng toàn bộ tần suất. CLAHE giới hạn đỉnh, phân phối lại phần dư trước ánh xạ. CLI chuyển CLAHE với clipLimit = 2 sang M4 để giảm ảnh hưởng của các đỉnh hẹp.
G và entropy cao hơn ở AHE không đủ chứng minh đường gân rõ hơn. Với ảnh hằng, giữ đầu vào để không tạo tương phản giả. Khi thiếu PNG, ghi missing_identity cho bước matching. Bộ nộp kèm đúng PNG lịch sử.
# 6.2. Bóng đổ và khuếch đại nhiễu
**Thiết kế đối chứng bổ sung
Giảm một nửa cường độ ở nửa trái ảnh Early sau matching. Tạo bản sao và cộng nhiễu Gaussian σ = 4 trên cùng nửa trái, seed 45607. Hai bản đi qua cùng thuật toán và cùng lưới. Chỉ đo trong vùng bóng nhân tạo.
@shadow Mức biến thiên và sai lệch do nhiễu, đơn vị xám 8 bit trừ G
=MAE = Σ |T(x + n) − T(x)| / số điểm ở nửa trái
T là phép xử lý, n là nhiễu đã lượng tử hóa. Độ lệch chuẩn tăng từ 16,23 lên 67,46 với AHE nhưng MAE tăng tới 28,70. CLAHE tăng tương phản ít hơn và có MAE khoảng 8,80. Chọn CLAHE là một đánh đổi, không loại hết nhiễu.
**Giới hạn
Bóng nhân tạo có biên thẳng đứng, khác biến thiên dần do ánh sáng thực. Đây là kiểm tra cơ chế trên một ảnh, không phải đánh giá toàn bộ PlantVillage.
# 7. M4 • Tìm mẫu có điều kiện
=Cosine = (x · t)/(‖x‖ ‖t‖)     ZNCC = Cosine(x − µx, t − µt)
Mỗi cửa sổ x và mẫu t được trải thành vector. Trừ trung bình giúp giảm ảnh hưởng của độ sáng cộng thêm. Mẫu hằng không có phương sai để so ZNCC. Nếu mẫu không vừa ở mọi tỷ lệ, không trả tọa độ.
!position Thử dương tính tại nguồn và phản ứng với ảnh biến đổi
**Quy tắc và kết quả
Dò các tỷ lệ 0,75, 1, 1,25 và 1,5. Giữ ứng viên có Cosine ít nhất 0,8 và ZNCC ít nhất 0,778087 theo ngưỡng làm tròn. Loại hộp chồng lấn. Góc trái trên (x, y) tính từ 0 theo cột và hàng.
Tìm đúng mẫu 24×24 ở (150,192) trên nguồn M3 mã 0ef10669364d0cca. Cả 30 ảnh độc lập với nguồn này đều không khớp. Bản làm nhòe lại có ZNCC 0,78025 tại (171,169). Khoảng cách nhỏ tới ngưỡng là lý do phải xem lại thay vì kết luận có bệnh.
# 7a. Kiểm soát sai số định vị
!boxes Hộp xanh đạt cả hai ngưỡng, hộp vàng chỉ là ứng viên
**Đổi đầu vào, giữ nguyên ngưỡng
Calibration.jpg là nguồn mẫu và nằm ngoài 30 ảnh. Chạy CLI trên ảnh này cho ZNCC 0,98285, cosine 0,99497 tại (150,192), tỷ lệ 1. Cùng vị trí trên xám gốc đạt 0,99992, sau matching đạt 0,97555. Ánh xạ phi tuyến làm thay đổi tương quan.
Mỗi ảnh đánh giá đều có một cực đại. ZNCC cao nhất trong 30 ảnh chỉ đạt 0,73347. Màu vàng đánh dấu cửa sổ tốt nhất theo ZNCC trước lọc. M6 chỉ đếm cục bộ trong hộp đã xác nhận.
**Kiểm soát hình học
Dán mẫu ở 18, 24 và 36 px đều cho IoU bằng 1. Dán ở 44 px chỉ đạt 0,6694 và lệch 6,40 px vì cửa sổ lớn nhất là 36 px. Xoay 90° bị từ chối. Hai nền âm đều không khớp. Không có nhãn vị trí trên tập đánh giá để ước lượng độ nhạy.
# 7.1. Bốn bộ lọc trên cùng nhiễu
!noise Hai biến thể sinh từ cùng ảnh M3
@psnr PSNR trung bình trên 30 ảnh theo dB, cửa sổ 5×5
=PSNR = 10 log₁₀(255²/MSE)     MSE = Σ (Y − Ŷ)²/N
Dùng số thực trước khi trừ, trường hợp khớp hoàn toàn có PSNR vô hạn. Mỗi ảnh dùng cùng seed để tái lập vị trí nhiễu. Mỗi hàng bộ lọc nhận cùng đầu vào cho từng cột. Đo từng ảnh rồi trung bình dB. Chuẩn Y là M3 chưa thêm nhiễu.
Gaussian σ = 1 cho trung bình cao nhất trong cả hai cột. Trung vị chống xung vì dựa trên thứ hạng nhưng cửa sổ lớn cũng làm mất chi tiết. Không chọn riêng nhiễu thuận lợi. Nhánh chính áp Gaussian lên Y.
# 7.2. Tách bộ lọc và chi phí
**Mô hình toán học
Với hạt K = u vᵀ, tích K trên cửa sổ m×n tốn mn phép nhân mỗi điểm. Lọc ngang với v rồi dọc với u cần m+n phép nhân. Giữ số thực giữa hai lượt để tránh làm tròn sớm.
=C = mn/(m+n)     Với 5×5, C = 25/10 = 2,5
@sep Trung vị bảy lượt đo sau khởi động trên ba ảnh đại diện
Bộ lọc trung bình dùng trọng số 1/k mỗi chiều. Nhị thức lấy hàng Pascal chuẩn hóa. Gaussian dùng exp(−i²/(2σ²)) rồi chia tổng trọng số. Trung vị phi tuyến không thuộc phép tách này.
**Thực tế
Tỷ số trung vị trên 30 ảnh là 1,98. Nhỏ nhất là 1,44. Chi phí đọc bộ nhớ, biên phản chiếu, lệnh vector và dao động lập lịch làm tỷ số thời gian khác tỷ số phép nhân. Không thay kết quả đo bằng giá trị lý thuyết.
# 8. M5 • Sáu bước Fourier
!fourier Thứ tự từ trái sang phải, trên xuống dưới, nhánh Gaussian
=F(u,v) = Σ x(r,c) exp[−2πi(ur/H + vc/W)]     F lọc = F × Hlọc
H và W là số hàng và cột sau đệm. Dịch tần số 0 về tâm để căn mặt nạ. Tính log(1 + |F|) chỉ để xem phổ. Sau nhân, dịch ngược, IFFT và cắt phần đệm. Phần ảo còn lại được đo trong metrics.json.
Với Hlọc bằng 1, FFT và biến đổi ngược phải khôi phục tín hiệu ban đầu trong sai số số thực. Kiểm tra cả chiều lẻ vì thao tác dịch tâm ngược có thể lệch một ô nếu dùng sai hàm.
# 8.1. Sáu họ đáp ứng thấp và cao
!filters Dòng trên thông thấp, dòng dưới thông cao cộng 128 để xem
Sau dịch phổ [8], [9], gọi D là khoảng cách từ tần số tới tâm theo chu kỳ/pixel. D0 mặc định 0,18. Bộ lý tưởng nhận D ≤ D0. Gaussian suy giảm liên tục. Butterworth dùng bậc n = 2 khi không chỉnh.
=H Gaussian = exp(−D²/(2D0²))     H Butterworth = 1/(1+(D/D0)^(2n))
=H cao = 1 − H thấp
Tăng D0 giữ lại nhiều tần số hơn ở nhánh thấp, thường giảm độ mượt. Tăng bậc làm vùng chuyển hẹp hơn. Chỉ họ được chọn bằng --family truyền đầu ra thấp sang M6. Cần xem ảnh thông cao trước khi quy mọi chi tiết nhỏ thành tổn thương.
# 8.2. Gợn quanh cạnh sắc
!ring Đáp ứng trên một hàng bước tổng hợp 0–255, không đệm
@ring Cực trị trên bước và RMS trên ảnh Early, đơn vị mức xám
Cắt phổ đột ngột tạo đáp ứng không gian dao động. Đo cực trị trên số thực trước khi chặn vào 0…255. Nếu chỉ xem PNG ta có thể bỏ sót phần vượt mức. Lý tưởng vượt khoảng 23 mức, Gaussian khoảng 0,12 mức ở D0 đã chọn.
RMS là căn trung bình bình phương đầu ra. Với bộ cao, phép đo dùng tín hiệu có dấu trước khi cộng 128. Giữ Gaussian để giảm gợn, chấp nhận suy giảm độ sắc. Thí nghiệm bước không có cùng phân bố tần số với một lá thật.
# 8.3. Đọc tín hiệu có dấu
!boost Đáp ứng cao tần của Early và lát cắt sai số quanh bước
**Tách phép đo và phép hiển thị
Hàng trên hiển thị clip(128 + 8h, 0, 255), h là đáp ứng thông cao trước làm tròn. Màu xám giữa biểu thị không. Đốm sáng và tối cho biết dấu của chi tiết. Dùng chung hệ số giúp so biên độ giữa các họ.
Hàng dưới hiển thị clip(128 + 4(y lọc − y bước), 0, 255) ở cột 104…151. Các dải đổi dấu hai bên bước tương ứng dao động trên đồ thị. Gaussian cho chuyển tiếp mềm hơn nhưng làm mờ cạnh.
Số đo RMS dùng mảng thực. Trong kho phát triển, figures/*_hp.npy giữ h. Trong gói, có thể tính lại bằng six_steps trên 04_spatial_clean.npy với high=True và lấy phần tử chỉ số 5.
# 9. M6 • Sáu toán tử biên
!edges Cùng ảnh sau quyết định làm nét, cùng kích thước
**Quy trình
Roberts dùng hai sai phân chéo 2×2. Sobel và Prewitt dùng độ lớn căn tổng bình phương hai đạo hàm, khác trọng số làm mượt. Kirsch chọn đáp ứng cực đại trong tám hướng, mỗi hướng có ba trọng số +5 và năm trọng số −3 quanh tâm. Laplace dùng trị tuyệt đối đạo hàm bậc hai.
Trừ trên float32, phản chiếu ở biên. Ngoài Canny, ngưỡng là max(1, phân vị 75). Canny OpenCV dùng ngưỡng kép 50 và 150 với nối biên theo điểm mạnh. Nhánh đầu vào đã được làm mượt ở M4, M5.
# 9.1. Độ liền mạch và độ ổn định
!edgeplot Trung bình số cụm trước và sau khi thêm Gaussian σ = 5
@edges Trung bình 30 ảnh, liên thông tám hướng
Tỷ lệ dài là phần điểm biên thuộc cụm ít nhất 20 pixel. Cụm nhiễu là tổng số cụm sau thêm nhiễu, không phải số cụm được gán nhãn sai. IoU bằng giao chia hợp hai mặt nạ trước và sau. Trong từng ảnh, mọi toán tử nhận cùng nhiễu.
Canny [2], [7] cho tỷ lệ dài khoảng 94,8% và ít cụm nhất nên phù hợp để xem đường bao. Prewitt có IoU cao hơn, khoảng 0,799 so với 0,469. Bản đồ dày có thể chịu dịch chuyển tốt hơn. Không suy ra độ chính xác từ số điểm hoặc IoU tự đối chiếu.
# 9.2. Làm nét có bảo vệ
=Y thử = clip(Y − a ΔY/4)     a = 0,5 mặc định
Chỉ thay đổi trong lá và ngoài vùng nghi tổn thương. Dùng Laplace OpenCV ksize 3. Kiểm tra tỷ lệ cắt mới, bảo toàn vùng cấm, ảnh hưởng đến độ lớn biên và cờ xem lại của M2. Nếu a bằng 0 thì tắt làm nét.
!sharp Ảnh Late bị chặn làm nét do yêu cầu xem lại từ M2
@sharp G dùng đúng công thức M1 trên [0,1]
Ảnh Late có G thử cao hơn nhưng G đầu ra vẫn giữ ở mức trước làm nét. Trên 30 ca, 29 ca áp dụng, một ca giữ nguyên. Thao tác giữ nguyên có lý do trong M6.decision. Ngay cả khi G tăng, nhiễu cũng có thể bị khuếch đại.
# 9.3. Gradient giảm ở đâu?
@grad G chuẩn hóa qua các bước, mỗi hàng là một ảnh
!retention Trung bình tỷ lệ G từng ảnh so với cùng vùng M3
Từ M1 đến M6, Early giảm khoảng 69,6%, Late 37,7% và Healthy 66,6%. M3 tăng tương phản cả nền. Bước giảm mạnh nhất sau M3 là Gaussian không gian. Thông thấp tiếp tục triệt tần số cao. Laplace chỉ phục hồi một phần ở vùng cho phép.
Trong Late, cờ upstream_review truyền từ M2 buộc giữ M5. Không có quy tắc theo nhãn lớp. G ở nền cũng giảm mạnh. Do đó cần xem thêm vùng trong lá và lát cắt, tránh dùng G toàn khung làm mục tiêu duy nhất.
# 9.4. Bỏ từng bước lọc
@abl Trung bình 30 ảnh. PSNR (dB) và SSIM trên nhánh thêm nhiễu
**Quy ước A–F
A giữ M3, B chỉ M4, C chỉ M5, D cả hai, E thêm M6 có bảo vệ, F giảm cạnh 5 xuống 3, σ từ 1 xuống 0,7, nâng D0 từ 0,18 lên 0,28 và giảm lượng nét còn 0,25. Thời gian đo phần xử lý sau M3, E và F gồm cả sáu bản đồ biên.
G, entropy và tỷ lệ giữ điểm Canny cùng tọa độ đo trên ảnh chưa thêm nhiễu. Với PSNR và SSIM [10], thêm Gaussian σ = 15 mức xám trên M3, dùng cùng hiện thực nhiễu cho sáu cấu hình và lấy M3 trước nhiễu làm chuẩn. SSIM là trung bình bản đồ kể cả biên.
**Kết quả bất lợi
A có PSNR cao nhất. Nhiều chi tiết M3 chính là tương phản cục bộ đã khuếch đại. Lọc làm mất phần tín hiệu này với chi phí lớn hơn mức nhiễu loại được. So với D, E giữ thêm khoảng 5,8 điểm phần trăm biên. F giữ nhiều hơn E nhưng đồng thời đổi nhiều biến. Chưa có căn cứ thay mặc định hoặc xem hai lần lọc là cần thiết.
# 9.5. Đối chiếu cùng một vùng
!crops Early, cột 75…170 và hàng 70…165, cùng thang 0…255
Ở A, cấu trúc mảnh lẫn các hạt tương phản cao. D làm mượt cả hai. F giữ được nhiều biến thiên hơn. Tỷ lệ giữ biên trong lá tăng từ 43,4% ở E lên 67,2% ở F. Trong mặt nạ nghi tổn thương, tỷ lệ tăng từ 31,0% lên 59,4% trên 20 ảnh có vùng này.
Mặt nạ lấy từ M2, vùng nghi tổn thương nằm trong lá. Không cộng hai diện tích. Điểm biên trùng không phân biệt gân với nhiễu. Cần thẩm định trên ảnh ngoài điều kiện nền đồng nhất trước khi chọn cấu hình mới.
# 10. M7 • Ba luồng không mất mát
!archive Ba mảng H×W uint8 được lưu trong cùng một tệp
**Xám
Huffman [4] xây cây từ tần suất, ghép hai nút nhẹ nhất và phá hòa theo ký hiệu nhỏ nhất. Ghi bit cao trước, đệm 0 byte cuối. Lưu bảng tần suất để dựng lại cây. Trường hợp một ký hiệu dùng mã 0 dài một bit.
LZW [5] bắt đầu bằng từ điển 256 byte. Khi chuỗi mở rộng chưa có trong bảng, xuất mã tiền tố và thêm chuỗi. Mã dài 16 bit, đóng băng từ điển ở 65.536 mục. Bộ giải mã xử lý cả trường hợp mã mới bằng kích thước bảng.
**Hai mặt nạ
RLE lưu cặp số đếm và giá trị, một byte mỗi trường. Tách chuỗi dài quá 255. Nén tốt trên nền dài đồng nhất, có thể tăng kích thước khi điểm 0 và 255 xen kẽ.
# 10.1. Dung lượng thực lưu
!size So sánh hai phương án archive và tổng ba PNG
@size Byte toàn tệp, kể cả siêu dữ liệu và hai luồng RLE
=Cr = 3HW / số byte archive      Dr = 1 − 1/Cr
Ba mảng 256×256 có tổng 196.608 byte trước nén. Chọn phương án nhỏ hơn giữa Huffman và LZW. Cả 30 ảnh đều chọn Huffman với Cr trung vị 2,131. Trên cả ba ảnh minh họa, PNG nhỏ hơn archive tự cài.
PNG chỉ là đối chứng. Không loại trường hợp Cr dưới 1 hoặc Dr âm trong kiểm thử. Không so tỷ lệ trực tiếp với JPEG chưa xử lý vì hai bên chứa thông tin khác nhau.
# 10.2. Kiểm chứng vòng giải mã
**Cấu trúc ALF2
Header 26 byte theo thứ tự big-endian. Bốn byte nhận dạng, hai uint32 cho H và W, một byte kiểu, một byte codec và ba uint32 độ dài. Sau ba payload là bốn byte CRC32 trên header và payload. Trình đọc còn hỗ trợ ALF1 không có CRC.
**Giải mã từ đĩa
Ghi 07_archive.bin → tiến trình mới chỉ nhận đường dẫn archive → đọc header và kiểm tra độ dài → giải từng luồng → trả ba mảng NPY qua stdout. Tiến trình cha so shape, dtype và np.array_equal. Trong phép thử lô, còn đọc lại các tệp đầu ra để đối chiếu.
@lossless Đối chiếu ba mảng trên từng đầu vào thành công
CRC phát hiện nhiều trường hợp dữ liệu bị thay đổi vô tình. Bằng chứng về khôi phục chính xác đến từ so sánh trực tiếp. Các bộ lọc, chuyển xám và lượng tử hóa trước M7 không đảo ngược được bằng giải nén.
# 10.3. Khi nào nén làm tăng dung lượng?
@payload Kích thước theo byte. Cột bảng chỉ tính từ điển lưu kèm
Tổng gồm dữ liệu xám, bảng tần suất, hai RLE có header và 30 byte bao ngoài. LZW dựng bảng khi đọc. Trên Early, Huffman tốn 1.072 byte bảng nhưng tiết kiệm 5.331 byte payload. Tổng ba PNG chỉ 53.615 byte. Tiêu chí chọn nội bộ so hai cách mã hóa xám trong ALF2.
**Đối chứng bất lợi
Với ba mặt phẳng một điểm, LZW cần 64 byte để lưu 3 byte. Mảng ngẫu nhiên 17×29 cũng có Cr dưới 1 vì ít chuỗi lặp và mặt nạ nhiều run ngắn. Dr âm biểu thị tăng dung lượng.
python verify_compression.py kiểm tra hai lựa chọn trên bốn ảnh thật và năm ca tổng hợp. Một tiến trình riêng đọc 18 archive, so đủ 54 mảng. Xem validation/Early_lzw.bin để kiểm tra mã 16 bit mà không đổi archive chính.
# 11. Kiểm chứng hộp trắng
**Cách thiết lập kỳ vọng
Các ví dụ dưới đây được tính tay hoặc kiểm tra qua đẳng thức. Chạy python verify_whitebox.py để xem sai số. Xem docs/results.csv và docs/WHITEBOX_VALIDATION.md trong gói. Đây là các ví dụ nhóm tự xây dựng.
@white Ma trận và chuỗi nhỏ, giá trị kiểm tra
Mảng uint8, bit và chuỗi byte phải bằng nhau chính xác. Phép DFT nhỏ dùng số phức float64 có sai số tích lũy do sin, cos và thứ tự tổng. Ngưỡng 10⁻¹⁰ đủ rộng cho các ví dụ biên độ vài trăm. Tương quan OpenCV float32 đối chiếu ở 10⁻⁶ trên cửa sổ nhỏ.
**Biên cần chú ý
Thử bộ lọc trên ảnh hằng, ảnh có bước sáng, kích thước lẻ, mặt nạ rỗng và mẫu lớn hơn ảnh. Thử archive với từ điển tăng, một ký hiệu, dữ liệu ngẫu nhiên, cắt cụt và đổi một bit. Không thay các kiểm tra lịch sử đang thiếu hồ sơ bằng các ca này.
# 11.1. Tính tay từ điểm ảnh đến bit
**M1 và M2
Hai hàng [0,255] cho bốn x bằng 0,1,0,1. Hai xác suất 1/2 nên E = 1. Hai sai phân dài 1 cho G = 2/4. Với Y = 51 và Gamma 2, x = 0,2 nên 255x² = 10,2, tra LUT được 10.
**M3 và M4
Với [0,0,1,2], histogram là [2,1,1], CDF là [0,5, 0,75, 1]. Trừ 0,5 rồi chia 0,5 và nhân 2 thu [0,1,2]. Trải ảnh 1…9 và hạt 0…8 theo hàng. Tổng i(i−1) bằng 240. Lật cả hai trục cho tổng i(9−i) bằng 120.
**M5 và M6
DFT hai chiều của hai hàng [1,2] và [3,4] lấy tổng, hiệu theo hàng được [3,−1], [7,−1]. Lặp theo cột thu [10,−2], [−4,0]. Trên bước 0 → 100, Sobel ngang cho (1+2+1) × 100 = 400. Hướng 0°, chỉ giữ cực đại trái khi hòa. Giá trị vượt 150 tạo hạt liên kết.
**M7
ABBA có hai ký hiệu đồng tần suất. A ở nhánh 0, B ở nhánh 1, ghép 0110 rồi đệm bốn số 0 thành byte 96. Với ABABABA, thêm AB=256, BA=257, ABA=258. Xuất A, B, AB, ABA. Mã cuối bằng kích thước bảng bên đọc nên ghép AB với chữ đầu A.
# 12. Hiệu năng trên 30 ảnh
!runtime Thời gian trên mỗi ảnh, gồm ghi kết quả của từng bước
@runtime Trung vị và phân vị 95, đơn vị mili giây
Chạy tuần tự bằng Python 3.11.9, OpenCV một luồng. Đo từ giải mã ảnh đến ghi metrics, không gồm khởi động trình thông dịch chính. M7 gồm tạo tiến trình giải mã. Không cộng các phân vị để suy ra tổng. RSS lớn nhất lấy mẫu trong lô thật xấp xỉ 201 MiB, gồm tiến trình con, có thể bỏ qua đỉnh ngắn hoặc đếm chung trang nhớ.
# 12.1. Các trường hợp bất thường
!cases Ba biến thể từ một JPG Early, tách khỏi thống kê ảnh thật
@cases Mười PNG kiểm tra đầu vào, gồm ảnh 9×8 và 1280×720
Tất cả biến thể đều giải mã lại đúng. Ảnh RGBA bỏ alpha khi chuyển RGB. Ảnh hằng kích hoạt bỏ qua chuẩn hóa. File hỏng và đường dẫn thiếu đều bị từ chối trước khi tạo thư mục đầu ra. Kiểm tra này không chứng minh giới hạn bộ nhớ với mọi ảnh lớn.
# 13. Điều chỉnh tại chỗ
@tuning Thay riêng từng biến trên Early với Gamma gốc bằng 1
Các giá trị thay lần lượt là 0,65 cho Gamma, 5 cho A, 130 cho B, cạnh 3, σ = 1,8, D0 = 0,09, bậc 8, họ Butterworth, lượng nét 0, Canny thấp 10, cao 70, seed 42. Các biến khác giữ nguyên tại mỗi lượt.
**Đọc thay đổi
Chỉ đổi bậc tác động đến ảnh Butterworth đối chứng nếu nhánh chính vẫn là Gaussian. Seed đổi nhiễu thử ở M4. Hai trường hợp này không làm đổi G cuối. Giảm D0 cho ít điểm Canny hơn trong ví dụ. Cần kiểm tra đường gân bị mất trước khi kết luận bộ lọc tốt.
# 13.1. Hướng dẫn tái lập
**Từ thư mục đã giải nén
Dùng Python 3.11 với môi trường riêng. Cài bằng python -m pip install -r requirements.txt. Chạy python main_pipeline.py --help hoặc mở Demo.bat. README ghi lệnh đầy đủ. Chọn ảnh JPEG hay PNG từ bên ngoài gói, thư mục đầu ra mới và seed cố định.
**Trình tự vấn đáp
Dự đoán trước tác động của Gamma. Chọn ảnh M2 rồi giảm Gamma từ 1 đến 0,65. Quan sát mặt nạ khi nới B. Chuyển sang M5 và đổi D0. Chọn Butterworth trước khi tăng bậc. Cuối cùng xem Canny và kiểm tra ba mặt phẳng đã giải nén. Mỗi lượt ghi bộ kết quả riêng.
**Tái lập và khóa dữ liệu
Đã xử lý lại ảnh đầu tiên ở thư mục khác. Mảng và báo cáo trùng khi loại trường thời gian. Cần cùng ảnh tham chiếu, thư viện, cấu hình và seed. Tên tệp nguồn không điều khiển phép biến đổi. Trong kho phát triển, sample.json xác định lô, runs.csv lưu thời gian, metrics.json và continuity.json lưu phép đo từng ảnh.
# 14. Hạn chế và kết luận
**Giới hạn thực nghiệm
Không có nhãn pixel độc lập. Không thể chuyển số hộp khớp thành tỷ lệ phát hiện bệnh. Một đối sánh trên chính ảnh hiệu chuẩn chỉ kiểm tra tọa độ. Bản làm nhòe vượt ngưỡng gần sát cho thấy cần xem lại bằng mắt.
Trong lần kiểm thử, sáu ca phụ thuộc hồ sơ nghiên cứu M4 và M5 không thực thi được. Chúng cần bảng nguồn đã khóa, ảnh V1 và kết quả lô thật. Các kiểm tra với dữ liệu tổng hợp chỉ bổ sung bằng chứng logic.
**Kết luận
Chuỗi xử lý lưu được các bước trung gian, phân biệt ảnh minh họa với ảnh dùng tiếp và giải nén chính xác trên lô thử. Giảm nhiễu không đồng nghĩa phục hồi đúng cấu trúc. Canny cho đường tương đối liền nhưng nhạy với nhiễu hơn một số bản đồ gradient dày. Huffman thắng LZW trong lô này, còn PNG vẫn tiết kiệm hơn ở ba ví dụ.
**Hướng phát triển
Cần tập ảnh độc lập theo cây và điều kiện chiếu sáng, quy trình chú thích vùng lá, kiểm tra lại phương án F trên lô độc lập và báo cáo cả ca bất lợi. Chỉ đánh giá khả năng nhận diện sau khi có bằng chứng phù hợp.

# Tài liệu tham khảo
**Sách và công trình
[1] R. C. Gonzalez và R. E. Woods, Digital Image Processing, Global Edition, ấn bản 4. Pearson, © 2018.
[2] J. Canny, “A Computational Approach to Edge Detection,” IEEE Transactions on Pattern Analysis and Machine Intelligence, 1986. PMID 21869365.
[3] K. Zuiderveld, “Contrast Limited Adaptive Histogram Equalization,” trong Graphics Gems IV, P. S. Heckbert biên tập. Morgan Kaufmann, 1994, tr. 474–485.
[4] D. A. Huffman, “A Method for the Construction of Minimum-Redundancy Codes,” Proceedings of the IRE, tập 40, số 9, tr. 1098–1101, 1952.
[5] T. A. Welch, “A Technique for High-Performance Data Compression,” Computer, 1984.
[6] D. P. Hughes và M. Salathé, “An open access repository of images on plant health to enable the development of mobile disease diagnostics,” arXiv:1511.08060, 2015.
**Tài liệu API
[7] OpenCV, Canny Edge Detection. docs.opencv.org/4.x/da/d22/tutorial_py_canny.html
[8] NumPy, numpy.fft.fftshift. numpy.org/doc/stable/reference/generated/numpy.fft.fftshift.html
[9] SciPy, scipy.fft.fft2. docs.scipy.org/doc/scipy/reference/generated/scipy.fft.fft2.html
[10] scikit-image, skimage.metrics. scikit-image.org/docs/stable/api/skimage.metrics.html
**Nguồn nội bộ
Trong ZIP, xem sources.json, configs, docs/runs.csv, docs/means.csv, docs/benchmark.json và outputs theo tên ảnh. Calibration chỉ dùng minh họa. Thư mục experiments, tests, manifest, sample.json, continuity.json và outputs/final_excellence/serial thuộc kho phát triển. Thư viện chạy theo requirements.txt trong gói.
