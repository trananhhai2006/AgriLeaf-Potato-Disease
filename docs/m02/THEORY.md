# M2 · Biến đổi điểm và vùng quan tâm

Với $r\in\{0,\ldots,255\}$, chặn kết quả vào [0,255] rồi lấy phần nguyên của $s+0,5$. Ảnh xám theo quy ước M1. Với ma trận $[[0,51],[102,255]]$ ta có các kết quả sau.

| Phép | Quy tắc trước làm tròn | Ví dụ |
|---|---|---|
| Âm bản | $255-r$ | $[[255,204],[153,0]]$ |
| Lôgarit tự nhiên | $255\ln(1+r)/\ln256$ | 51 thành 182 |
| Gamma | $255(r/255)^\gamma$, $\gamma>0$ | Gamma 2 biến 51 thành 10 |
| Tuyến tính từng đoạn | 0 dưới p, $255(r-p)/(q-p)$ trong dải, 255 trên q | p=51, q=153 biến 102 thành 128 |
| Cắt mức | $255$ nếu $A\le r\le B$, ngoài dải trả 0 hoặc r | [51,102] loại 1 cho $[[0,255],[255,0]]$ |

Giãn cực trị lấy min và max. Với phân vị 2–98%, nội suy hai vị trí kề của chỉ số $(n-1)p/100$ trong dãy tăng. Bốn giá trị trên cho cận 3,06 và 245,82. Trùng cận thì giữ ảnh gốc. Bảng tra 256 phần tử $T[k]=f(k)$ dùng $T[r]$, cùng quy tắc làm tròn. Tách thời gian tạo bảng khỏi thời gian tra.

## Phân vùng

Otsu chọn ngưỡng t cực đại hóa $w_0w_1(\mu_0-\mu_1)^2$. Trọng số là tổng xác suất $p_i=h_i/N$ hai bên t. Trung bình dùng tổng tích lũy $ip_i$ chia trọng số tương ứng. Bỏ lớp rỗng, lấy ngưỡng đầu khi hòa. Với 0,0,100,100, mọi t từ 0 đến 99 cho 2.500 nên chọn 0. Đối chiếu OpenCV trong [sổ thực hành](../../notebooks/02_point_piecewise.ipynb).

Khoảng cách màu đến trung vị vành là chuẩn Euclid trên a,b. Chênh 3,4 cho khoảng cách 5. Đánh giá riêng $|\Delta L|$, $\sqrt{\Delta a^2+\Delta b^2}$ và $\Delta E_{76}$ là chuẩn ba chiều trong Lab thực. Khoảng cách sắc độ dùng cung ngắn trên vòng tròn. Ngưỡng phân vùng dùng mã Lab 8 bit của OpenCV, khác miền đo sai màu.

Co lấy cực tiểu, giãn lấy cực đại trong nhân nhị phân. Mở co rồi giãn, đóng theo thứ tự ngược. Lấp miền bù không nối bốn hướng ra ngoài. Đếm miền tiền cảnh theo tám hướng. Mở có thể xóa chấm nhỏ nên có bước phục hồi hạt màu mạnh.

Với A là lá, C là ứng viên, tỷ lệ $100|A\cap C|/|A|$ có đơn vị phần trăm diện tích chiếu lên ảnh. Nếu mẫu số rỗng hoặc A chưa đủ tin cậy, trả `None`. Hai vùng lá A và B có IoU bằng giao chia hợp và Dice bằng hai lần giao chia tổng diện tích. F1 biên dùng trung bình điều hòa hai tỷ lệ điểm biên nằm trong bán kính 2 điểm của biên kia. Độ lệch diện tích có dấu khác diện tích hiệu đối xứng.
