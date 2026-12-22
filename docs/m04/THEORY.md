# Lọc trong miền không gian

## Cách đọc kết quả 2.0

Với hai tín hiệu cùng mặt nạ, đo sai số phục hồi so với ảnh trước suy giảm và đo thay đổi màu so với ảnh đã suy giảm. Không trộn hai mốc. Khoảng cách lý tưởng tính riêng từng ảnh bằng PSNR lớn nhất trong tập ứng viên trừ PSNR của phương pháp. Báo cáo theo nguồn vì các mức nhiễu chung ảnh không độc lập. [Bảng thực nghiệm](EXPERIMENTS.md) và [điều kiện phủ quyết](SAFETY_POLICY.md) giải thích vì sao giữ nguyên có thể là quyết định phù hợp dù còn khoảng cách.

Xét ảnh xám $I$ và ma trận trọng số $W$ có tâm ở giữa. Với độ lệch nguyên $d$, tương quan cho $\sum_d W_d I(p+d)$, tích chập cho $\sum_d W_d I(p-d)$. OpenCV `filter2D` thực hiện tương quan. Lật ma trận trên cả hai trục để tích chập. Khi $W_d=W_{-d}$, hai kết quả bằng nhau.

## Kiểm tra bằng tay

```text
I              W             K nhị thức
1 2 3          0 1 2         1 2 1
4 5 6          3 4 5         2 4 2  × 1/16
7 8 9          6 7 8         1 2 1
```

Tại tâm, tổng tích với W là 240. Đảo thứ tự 8 đến 0 cho 120. Với mặt nạ toàn 1, tổng tại góc trái trên là 12 khi đệm 0, 21 khi lặp biên, 33 khi phản chiếu không lặp biên. Chỉ lấy cửa sổ đủ dữ liệu cho một giá trị 45 tại tâm ảnh gốc. Với kích thước 4, 5, 8, kiểm thử dựng dãy từ 1 đến n², đối chiếu SciPy và OpenCV. Đây là ma trận minh họa tự dựng. Đề cương không kèm trang ma trận của giáo trình.

## Bộ lọc bắt buộc

| Bộ lọc | Cách tính ở cửa sổ k × k | Đánh đổi |
|---|---|---|
| Trung bình | Tổng chia k². Ảnh tích phân lấy tổng qua bốn góc | Giảm dao động trên nền phẳng, nhòe qua biên |
| Nhị thức | $v_i=\binom{k-1}{i}/2^{k-1}$ với $i=0..k-1$. Lấy $vv^T$ | Phương sai một chiều $(k-1)/4$, không chọn độc lập với k |
| Gaussian | $G(x,y)=\exp(-(x^2+y^2)/(2\sigma^2))/(2\pi\sigma^2)$, chuẩn hóa lại sau cắt | Sigma lớn làm mất các đốm nhỏ. Cửa sổ hữu hạn cắt đuôi phân bố |
| Trung vị | Phần tử giữa dãy đã sắp xếp | Ít nhạy cực trị đơn lẻ nhưng có thể mất điểm thật |

Ba bộ tuyến tính đối xứng chuẩn hóa cho tâm bằng 5 trên I. Với nền 0 và xung 255 ở tâm, trung bình 3×3 cho 28,33, nhị thức cho 63,75, Gaussian σ=1 cho khoảng 52,06, trung vị cho 0. Tích lũy bằng float64 rồi giới hạn 0–255 và làm tròn nửa lên. Phép trộn độ sáng dùng làm tròn gần nhất, hòa chọn số chẵn. Tránh trừ trực tiếp hai mảng uint8.

## Đo phục hồi

Với sai số xám $e=I_{ra}-I_{trước\ suy\ giảm}$ trên N điểm, MAE là trung bình $|e|$, MSE là trung bình $e^2$, RMSE là căn MSE. $PSNR=10\log_{10}(255^2/MSE)$ dB. Sai số 1 đều cho 48,13 dB. Khi MSE bằng 0, PSNR vô hạn, các đối chứng không thêm nhiễu được báo cáo riêng.

SSIM so sánh độ sáng, tương phản và cấu trúc qua trung bình, phương sai và hiệp phương sai trong cửa sổ 7×7. Công thức dùng $(2\mu_x\mu_y+C_1)(2\sigma_{xy}+C_2)$ chia cho $(\mu_x^2+\mu_y^2+C_1)(\sigma_x^2+\sigma_y^2+C_2)$ với $C_i=(K_i·255)^2$, $K_1=0,01$, $K_2=0,03$. Đối chiếu scikit-image trong kiểm thử. Các thước đo này cần ảnh tham chiếu phục hồi và không xác nhận chẩn đoán bệnh.
