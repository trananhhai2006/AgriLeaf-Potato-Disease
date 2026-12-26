# Bảo toàn chi tiết

Trong kho phát triển, experiments/detail.py dùng cùng M3 của 30 ảnh, xác nhận E trùng 30 đầu ra thật. Kiểm tra giao SHA với 1.373 ảnh hiệu chuẩn bằng rỗng. Không dùng nhãn bệnh khi chọn tham số. Cấu hình F là phương án thăm dò, không phải kết quả tối ưu hóa. Trong ZIP xem docs/detail.csv theo ảnh, means.csv theo vùng và groups.csv theo lớp. Mỗi ảnh có cùng trọng số.

| Phương án | G | Giữ biên % | PSNR dB | SSIM |
|---|---:|---:|---:|---:|
| A M3 |0,1810|100|24,63|0,852|
| B chỉ Gaussian 5, σ1 |0,0427|41,1|19,94|0,560|
| C chỉ Gaussian D0 0,18 |0,0483|50,2|20,33|0,605|
| D B rồi C |0,0310|20,9|19,17|0,454|
| E D rồi nét 0,5 có bảo vệ |0,0361|26,8|19,45|0,489|
| F cạnh 3, σ0,7, D0 0,28, nét 0,25 |0,0566|55,4|20,76|0,644|

Trên x=Y/255, contrast là trung bình độ lệch chuẩn cửa sổ 5×5. texture là trung bình |x−mean5(x)|. clip là tỷ lệ điểm ở 0 hoặc 255. G_ret và texture_ret chia cho cùng đại lượng M3, edge_ret đếm phần biên Canny M3 còn hiện diện đúng pixel. H đo bit. Các tỷ lệ không xác định để trống. Vùng lá, ngoài lá và vùng nghi tổn thương lấy từ M2. Vùng sau chỉ có trên 20 ảnh. Cửa sổ có thể đi qua biên vùng. ms là thời gian cả ảnh, không được cộng các hàng vùng.

Chỉ PSNR và SSIM dùng ảnh M3 thêm Gaussian σ15 với seed 45607 + chỉ số ảnh tính từ 0, giữ cùng mẫu nhiễu cho A–F. Chuẩn là M3 chưa thêm nhiễu, SSIM lấy trung bình bản đồ 7×7. E mất nhiều biến thiên hơn F cả ở nền. Trong vùng nghi tổn thương, E giữ 20,7% texture, F giữ 35,6%. D thấp hơn B và C về cả PSNR lẫn giữ biên. A vẫn tốt nhất theo khoảng cách tới chuẩn M3. Lọc có thể xóa cả kết cấu có ích và nhiễu vốn có của chuẩn. Chưa đủ căn cứ đổi mặc định phục vụ minh họa hai miền. Khi cần xem gân, đối chiếu A với F trước khi biện luận.
