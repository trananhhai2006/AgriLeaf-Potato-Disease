# Phân tách mặt nạ và kiểm tra tốc độ

## Phạm vi kiểm chứng

Công thức, mã hộp trắng và phép đo dưới đây được giữ từ V1. Các kiểm thử tương đương được chạy lại trong 2.0. Số liệu thời gian 180 cặp là đối chứng lịch sử từ `outputs/research/m04/v1/separable_benchmark.csv`. Không gộp với thời gian khớp mẫu và kiểm tra M1.

Với ma trận khác 0, điều kiện tách chính xác là hạng 1. Viết $K=uv^T$. Khi phân rã $K=U\Sigma V^T$, lấy hai vectơ đầu nhân $\sqrt{\sigma_1}$. Hàm `factor` kiểm tra hạng số trước khi trả kết quả. Không thay một ma trận hạng cao bằng xấp xỉ hạng một.

Áp dụng phương ngang với v rồi phương dọc với u. Ví dụ hàng Pascal [1,2,1]/4 cho mặt nạ 3×3 có hệ số giữa 4/16. Trên ma trận 1…9, ba tổng ngang tại cột giữa là 2, 5, 8. Tổng dọc có trọng số là (2+10+8)/4 = 5. Trung vị không thỏa tính tuyến tính này. Trong ma trận [[0,0,9],[0,0,9],[9,9,9]], trung vị hai chiều bằng 9, trung vị theo hai lượt bằng 0.

## Chi phí

Ảnh H×W và mặt nạ m×n cần khoảng HWmn phép nhân. Hai lượt cần HW(m+n), nên tỷ số theo [đề cương](https://drive.google.com/file/d/1syymwY2lAI--56JtrBDTkfwoUuhKSQj5/view) là $C=mn/(m+n)$. Với cạnh 3, 5, 7, 9, 15, C lần lượt là 1,5 / 2,5 / 3,5 / 4,5 / 7,5. Tỷ số này chưa tính bộ nhớ, đệm biên và tối ưu riêng của thư viện.

## Kết quả 180 cặp

`python -m experiments.m04.speed` dùng cùng ảnh đổi kích thước 256, 512, 1.024 và 2.048 mỗi chiều, cùng float64, phản chiếu không lặp biên, một luồng OpenCV. Ba họ trung bình, nhị thức và Gaussian với σ=k/5. Mỗi cặp đo ba lần, đảo thứ tự lượt thứ hai. Lấy trung vị thời gian trực tiếp chia trung vị hai lượt, rồi tổng hợp 60 tỷ số mỗi nhóm.

| Triển khai | Tăng tốc trung vị | Khoảng | Nhanh hơn | Sai số tuyệt đối lớn nhất | MAE lớn nhất |
|---|---:|---:|---:|---:|---:|
| NumPy cộng lát theo độ lệch | 2,911× | 0,694–8,053 | 57/60 | 1,052e−12 | 9,033e−14 |
| NumPy nhân cửa sổ bằng einsum | 3,018× | 0,870–7,760 | 59/60 | 1,706e−13 | 1,226e−14 |
| OpenCV filter2D và sepFilter2D | 2,029× | 0,772–6,417 | 57/60 | 3,127e−13 | 2,595e−14 |

Bảy cặp chậm hơn. Việc ghi ảnh trung gian có chi phí và OpenCV có thể đổi thuật toán nội bộ theo kích thước. Không quy toàn bộ chênh lệch cho phép đếm nhân. Tệp `separable_benchmark.csv` chứa thời gian, độ lệch chuẩn ba lần đo, sai số và đỉnh bộ nhớ tích lũy của tiến trình. Đỉnh cả bài đo là 300,805 MiB.
