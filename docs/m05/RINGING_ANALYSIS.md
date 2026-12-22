# Dao động viền và ảnh hưởng của biên

Hàm truyền bị cắt đột ngột tạo đáp ứng xung có các thùy đổi dấu. Với ảnh bậc, tích lũy các thùy này gây mức vượt trên vùng sáng và hụt dưới vùng tối. Đo trên ảnh thực có dấu trước chặn 0–255.

Trên lát cắt giữa ảnh 256², lấy cột 32 đến 223 để tránh lẫn biên lặp. Tính vượt = max(0, max z − max nguồn), hụt = max(0, min nguồn − min z), biên độ = max(vượt, hụt). Độ rộng đếm số mẫu lệch ngoài miền quá 1% bước, độ rộng chuyển tiếp đếm số mẫu trong 10–90%. Quầng là trung bình phần vượt và hụt cộng lại. Đếm tổng số mẫu, không suy ra độ rộng của từng gợn riêng.

| Bậc dọc 0→255, D₀=0,12 | Vượt | Hụt | Số mẫu gợn | Chuyển tiếp |
|---|---:|---:|---:|---:|
| Ideal | 23,020 | 23,020 | 48 | 4 |
| Gaussian | 0,00045 | 0,00045 | 0 | 4 |
| Butterworth bậc 2 | 8,704 | 8,704 | 8 | 4 |

`ringing_comparison.csv` chứa 378 tổ hợp trên bậc ngang, dọc, chéo, xung, hình vuông và đĩa, bảy tần số cắt và chín cấu hình. Có bậc 1, 2, 3, 4, 6, 8, 10. Không suy rộng kết quả một lát cắt cho mọi biên ảnh lá.

## Đệm

Không đệm tương ứng tích chập vòng. Mép phải của ảnh có vật sáng sát mép trái sai trung bình 39,45 mức ở năm cột cuối khi lọc Gauss 0,08. Đệm 0 trên ảnh hằng 120 gây sai số cực đại 76,76. Phản chiếu, lặp biên và đối xứng giữ hằng trong sai số tính toán. Nhân Hann trực tiếp làm sai trung bình 90,53. Vì vậy chỉ dùng cửa sổ để phân tích. `padding_comparison.csv` còn thử kích thước nhanh của FFT, ảnh lẻ không vuông và dốc sáng.
