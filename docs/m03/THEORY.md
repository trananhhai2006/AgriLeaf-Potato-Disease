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

## Khớp lượng tử và pha trộn thích ứng

Ký hiệu $Q_p(t)=\min\{k:F_p(k)\ge t\}$, với p là phân bố của lá nguồn. Đặt $x_i=Q_p(i/20)$ và $z_i=Q_q(i/20)$ với i từ 1 tới 19, q là phân bố tham chiếu. Nếu một mức nguồn lặp lại, giữ mốc đầu tiên. Nội suy tuyến tính hiệu $z_i-x_i$ trên trục xám, giữ dịch hằng ngoài hai mốc cuối. Chặn sai phân của bảng ở [0,6, 1,6] và tích lũy lại quanh mốc giữa. Việc chặn được áp trước lượng tử hóa, nên một số bước nguyên cuối vẫn có thể bằng 0 hoặc 2.

Với ảnh xám I, ứng viên T và hệ số pha $\alpha$, $J=I+\alpha(T-I)$. Đặt $V=\max(R,G,B)$, $u=\operatorname{clip}((V-50)/65,0,1)$. Trọng số tối $w=u^2(3-2u)$ có đạo hàm bằng 0 tại hai đầu. Lượng dịch chung là $\operatorname{round}(w\alpha(T-I))$, giới hạn theo miền màu. Ví dụ $\alpha=0,5$, $T-I=20$, tại V=50 không đổi, tại V=115 tăng tối đa 10. Cơ chế này bảo toàn cả vùng bóng tối thật. Giới hạn 50 kế thừa phép quan sát màu V1. Độ rộng 65 mức là lựa chọn kỹ thuật để hoàn tất chuyển tiếp gần trung vị sáng lá, chưa có xác nhận thị giác.

## Ánh sáng và cấu trúc

Mô hình gần đúng $I=RL$ với R là phản xạ và L là độ chiếu sáng không xác định duy nhất từ một ảnh. M3 thử dịch trung vị theo ô thay vì chia cho giá trị nhỏ của L. Phần khung không đủ điểm lá ngoài ứng viên nhận dịch bằng 0 tại tâm ô. Nội suy tuyến tính theo hai trục làm nhẹ ranh giới. Mô lá có màu đậm tự nhiên vẫn có thể kéo lệch trung vị. Phép dịch có thể lan ra nền, nên cần kiểm cả vành lá.

Trên khối $[a,b;c,d]$, hệ số Haar chéo $h=(a-b-c+d)/2$. Ước lượng $\operatorname{median}|h|/0,6745$ giả thiết nhiễu Gaussian và phần lớn hệ số ít cấu trúc. Dùng cùng các khối đủ bốn điểm lá. Tỷ số sau/trước cộng 1 ở hai vế để tránh chia cho 0. Tần số cao của gân và đốm nhỏ có thể đóng góp vào h. Luôn báo cáo cùng MAD (độ lệch tuyệt đối trung vị), DCT (biến đổi cosin rời rạc) và đáp ứng biên.

## Giới hạn lựa chọn lý tưởng

Với $P_{ij}$ là PSNR phương án j trên biến thể i, độ hụt $R_i=\max_j P_{ij}-P_{i,\pi(i)}$ đo khoảng cách của bộ chọn $\pi$ đến phương án tốt nhất đã thử. Với MAE đảo dấu hiệu, còn SSIM dùng cực đại. Từng chỉ số có thể chọn phương án khác. Phép này cần ảnh đối chứng và chỉ thực thi sau dự đoán. Không thể coi nó là độ chính xác mô hình hoặc phương án triển khai.
