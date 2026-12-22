# M5 · Từ ảnh lá đến phổ

Trong miền không gian, một điểm ảnh cho biết cường độ tại một vị trí. Trong miền tần số, mỗi hệ số phức cho biết đóng góp của một sóng trên toàn khung. Dạng $a+jb$ dùng $j^2=-1$. Độ lớn $A=\sqrt{a^2+b^2}$ và pha $\phi=\operatorname{atan2}(b,a)$ cho phép viết hệ số dưới dạng $Ae^{j\phi}$. Pha không xác định khi A bằng 0.

Độ sáng thay đổi chậm tập trung gần tâm phổ. Biên, gân và chi tiết nhỏ góp vào cao tần. Nhiễu cũng có thể ở tần số thấp. Một đường biên tạo dải phổ rộng theo pháp tuyến. Một sóng đều tạo hai đỉnh tập trung. Họa tiết lặp tự nhiên cũng tạo đỉnh hẹp, nên cần đối chiếu theo vị trí.

## Quan sát có kiểm soát

| Tín hiệu | Dự đoán có thể kiểm tra |
|---|---|
| Hằng 3 trên 4×4 | Tổng DC bằng 48, mọi hệ số còn lại bằng 0 |
| Sọc ngang cách 16 hàng trên 256² | Đỉnh cách tâm ±16 ô theo hàng |
| Bàn cờ xen kẽ | Thành phần ở Nyquist theo cả hai trục |
| Dịch vòng ảnh sang phải | Biên độ giữ nguyên, pha đổi tuyến tính theo tần số cột |
| Lá có sọc | Cặp đỉnh nằm trên nền phổ của lá |

Trong [sổ thực hành](../../notebooks/05_frequency.ipynb), thay biên độ trong khi giữ pha rồi làm ngược lại. Pha quyết định quan hệ vị trí giữa sóng. Hai ảnh cùng biên độ có thể có cấu trúc khác hẳn nhau.

Đọc tiếp [công thức](FOURIER_TRANSFORM.md), [lọc](FREQUENCY_FILTERS.md), [dao động viền](RINGING_ANALYSIS.md) và [vấn đáp](VAN_DAP.md).
