# Nhận diện và ước lượng nhiễu

Không dùng nhãn bệnh. Chỉ báo tần số cao 1,066 sau M3 còn chịu ảnh hưởng của biên và kết cấu. JPEG, nhòe và nhiễu xung có thể làm sai ước lượng Gaussian.

## Dấu hiệu

1. Tính trung vị 3×3 và phần dư d. Gọi t là trung vị cục bộ của |d|. Điểm 0 hoặc 255 cần |d| > max(30,4t). Điểm cô lập khác cần |d| > max(35,5t) và nằm ngoài dải tám láng giềng hơn 13 mức.
2. Tạm thay điểm nghi xung trên bản sao dùng để đo. Với ô đủ 8×8, lấy các tích vô hướng DCT ở (6,7), (7,6), (7,7). Không lọc phổ. Tính thêm chi tiết Haar (a−b−c+d)/2 trên nhóm 2×2, độ lệch so với trung vị, phân vị 90 của độ lớn Sobel và độ biến thiên cục bộ. Nhóm phẳng lấy các ô có độ lệch chuẩn sau lấy trung bình 2×2 thuộc tứ phân vị thấp nhất.
3. Ước lượng σ bằng trung vị độ lệch tuyệt đối quanh trung vị chia 0,6745. Hệ số này giả định chi tiết nhiễu chuẩn, đối xứng và phép chiếu chuẩn hóa. Nền tự nhiên và bão hòa có thể vi phạm giả định.
4. Dựa trên 50 nguồn hiệu chuẩn chưa thêm nhiễu, dùng cực đại σ cộng một mức cho ngưỡng 8,185338. Tỷ lệ cực trị và điểm cô lập lấy cực đại cộng 8/65.536, chặn dưới lần lượt ở 0,0003 và 0,002. Kết quả 0,0003 và 0,0168457. Khi σ cao, ngưỡng cực trị hỗn hợp 0,00615593 nằm giữa phân vị 99 của Gaussian và phân vị 1 của hỗn hợp. Chi tiết thứ tự quyết định nằm trong `noise_analysis.classify`.

## Kiểm chứng giữ riêng

150 biến thể Gaussian với σ thêm vào từ 2 đến 40. So sánh với mức thêm, không có phép đo tổng nhiễu thực của ảnh gốc.

| Ước lượng | MAE | RMSE | Độ lệch có dấu | Tương quan Pearson |
|---|---:|---:|---:|---:|
| DCT toàn ảnh | 1,713 | 2,120 | +1,238 | 0,9924 |
| DCT ô phẳng | 1,032 | 1,663 | −0,306 | 0,9935 |
| DCT ô còn lại | 2,290 | 2,811 | +1,917 | 0,9886 |
| Haar | 4,734 | 5,796 | +4,108 | 0,9696 |

σ trung bình đo được là 3,27 / 6,71 / 12,05 / 17,14 / 26,27 / 38,99 ứng với mức thêm 2 / 5 / 10 / 15 / 25 / 40. Ở 150 biến thể muối tiêu, tỷ lệ cực trị có MAE 0,353 điểm phần trăm, RMSE 0,615 điểm, thiên lệch −0,351 điểm và tương quan 0,9965. Tỷ lệ thêm 10% chỉ đo được khoảng 8,72%. Vùng phẳng tốt hơn ở phép đo σ trên tập này. Không thay ngưỡng đã khóa theo kết quả giữ riêng.
