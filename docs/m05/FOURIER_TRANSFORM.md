# Biến đổi Fourier rời rạc

Với chỉ số từ 0, $W_N(u,x)=e^{-2\pi jux/N}$. DFT một chiều $F=W_N f$. Trên [1,2,3,4], các hàng hệ số lần lượt là [1,1,1,1], [1,−j,−1,j], [1,−1,1,−1], [1,j,−1,−j]. Tích vô hướng cho 10, −2+2j, −2 và −2−2j. Đổi dấu số mũ, chia 4 để khôi phục.

## Hai chiều

$$F(u,v)=\sum_{x=0}^{M-1}\sum_{y=0}^{N-1} f(x,y)e^{-2\pi j(ux/M+vy/N)}.$$

$$f(x,y)=\frac1{MN}\sum_{u,v} F(u,v)e^{2\pi j(ux/M+vy/N)}.$$

Ở đây x chỉ hàng và y chỉ cột theo công thức giáo trình. Mã tọa độ tâm chặn dùng `(fy,fx)` theo thứ tự hàng, cột của mảng ảnh. Ví dụ [[1,2],[3,4]] qua hai DFT hàng tạo [[3,−1],[7,−1]], qua DFT cột tạo [[10,−2],[−4,0]]. Biến đổi ngược từng hàng và cột cho [[4,8],[12,16]] trước chia 4.

[Triển khai NumPy](../../modules/m05_core/fourier.py) có tổng trực tiếp và tích $W_M f W_N^T$. Chi phí tương ứng $O(M^2N^2)$ và $O(MN(M+N))$. FFT cơ số hai tách các mẫu chẵn và lẻ rồi ghép $E_k\pm e^{-2\pi jk/N}O_k$ với chi phí $O(N\log N)$. FFT2 chạy trên các hàng rồi cột, chi phí $O(MN(\log M+\log N))$. Minh họa cơ số hai yêu cầu độ dài lũy thừa hai. SciPy xử lý được cả kích thước lẻ.

## Quy ước kiểm toán

- `fftshift` dịch từng trục thêm ⌊n/2⌋. `ifftshift` dịch ngược. Nhân $(-1)^{x+y}$ tương đương dịch nửa chu kỳ khi cả hai chiều chẵn.
- Theo Parseval, $\sum |f|^2=\sum |F|^2/(MN)$. Ảnh thực có $F(-u,-v)=\overline{F(u,v)}$ với chỉ số lấy theo môđun.
- `spectrum.png` là $255\log(1+|F|)/\max\log(1+|F|)$ làm tròn, ảnh đen trả 0. Tổng công suất ngoài DC được chuẩn hóa riêng cho biểu đồ bán kính và 180 hướng. Không chuẩn hóa F đưa vào phép ngược.
- Bỏ phần ảo chỉ khi cực đại trị tuyệt đối không vượt $10^{-8}\max(1,\max|\Re f|)$. Giữ dấu phần thực.
