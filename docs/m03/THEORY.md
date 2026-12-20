# Từ tần số đến chuẩn hóa độ sáng

M3 dùng ảnh xám sau Gamma, RGB và mặt nạ M2. [Đề cương CSE456](https://drive.google.com/file/d/1syymwY2lAI--56JtrBDTkfwoUuhKSQj5/view) yêu cầu cân bằng, khớp ảnh chuẩn, xử lý cục bộ và đối chiếu CLAHE. [Sổ thực hành](../../notebooks/03_histogram.ipynb) trình bày đầy đủ các bước thay số trên ảnh 4×4 và 8×8.

## Histogram (biểu đồ mức xám)

Trong miền A gồm N điểm, $n_k=\sum_{i\in A}[I_i=k]$, $p_k=n_k/N$ và $F(k)=\sum_{j=0}^k p_j$. F là hàm phân phối tích lũy (CDF). Kiểm tra $\sum n_k=N$, $\sum p_k=1$ và F không giảm. Nếu A trống, tần số bằng 0 nhưng xác suất và CDF không xác định. Việc thay nền bằng 0 trước khi đếm đưa thêm điểm tối giả vào phân bố. Dùng chỉ số logic cho lá, ứng viên và phần còn lại. Phần còn lại có thể chứa tổn thương chưa phát hiện.

Đảo vị trí các điểm không đổi biểu đồ. Hai ảnh cùng phân bố có thể có bóng ở các vị trí khác nhau. Vì vậy cần đo theo ô, đường biên và miền cố định.

## Hai cách cân bằng

Với L mức ra, ánh xạ trực tiếp là $s=\lfloor (L-1)F+0,5\rfloor$. Mức thấp nhất có điểm thường không về 0. Quy ước thứ hai thay F bằng $\max(0,F-F_{min})/(1-F_{min})$ với $F_{min}$ là giá trị dương đầu tiên. Với một mức duy nhất, quy ước sau giữ nguyên khi miền vào và ra giống nhau. Công thức trực tiếp đưa mức hiện diện lên cực đại. Quy tắc nửa lên có thể lệch một mức so với quy tắc làm tròn của thư viện.

Với ví dụ 3 bit, $L=2^3=8$. Tần số [3,3,0,3,4,0,1,2] cho tích lũy [3,6,6,9,13,13,14,16] chia 16. Bảng trực tiếp [1,3,3,4,6,6,6,7], bảng trừ mức đầu [0,2,2,3,5,5,6,7]. Nhân bốn mọi tần số cho ảnh ghép 8×8 không làm đổi bảng tra. [Phiếu thực hành gốc](https://drive.google.com/file/d/1e0al78PAd5idjJDQONq6LFI_I4Z0UsPO/view) còn dùng ảnh 8 bit ra 4 mức. Với các mức vào cách nhau 51, kết quả theo quy ước thứ hai là [0,1,1,2,3,3].

## Khớp và khoảng cách

Với F nguồn, G đích, lấy $T(k)=\min\{z:G(z)\ge F(k)\}$ trên các mức có tần số dương. T không giảm. Một mức nguồn không thể tách thành nhiều mức đích bằng cùng một bảng tra. Nội suy giữa các lượng tử liên tiếp cho cách gần với scikit-image. Chỉ dùng khớp độ sáng trong vận hành.

Với p,q chuẩn hóa, hệ số giao là $\sum\min(p_k,q_k)$. Đặt $B=\sum\sqrt{p_kq_k}$, khoảng cách Hellinger là $\sqrt{1-B}$ và Bhattacharyya là $-\ln B$ (để trống khi B=0). Độ phân kỳ Jensen–Shannon lấy trung bình hai phân kỳ KL đến $(p+q)/2$ theo logarit cơ số 2. Wasserstein một chiều trên trục mức xám bước 1 là $\sum_k |F(k)-G(k)|$. Độ lệch CDF lớn nhất dùng cực đại thay cho tổng. Dịch toàn bộ một khối từ 0 đến 3 cho khoảng cách Wasserstein bằng 3.

## Phép đo có đối chứng

MAE là trung bình trị tuyệt đối sai số. $MSE=N^{-1}\sum(I-J)^2$ và $PSNR=10\log_{10}(255^2/MSE)$, trả vô hạn dương khi MSE bằng 0. SSIM đo tương đồng sáng, tương phản và cấu trúc theo cửa sổ. Chỉ dùng cho biến thể có đối chứng trước khi thêm suy giảm. Trên ảnh thật không có ảnh lý tưởng, so sai khác màu, biên, kết cấu và tín hiệu chất lượng. Không suy ra độ chính xác tổn thương.
