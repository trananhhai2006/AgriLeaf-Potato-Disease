# Nhận diện và ước lượng nhiễu

## Kiểm tra mới trên nguồn giữ riêng

Trên 270 ảnh thêm Gaussian chung ba kênh, sai số tuyệt đối trung bình σ của DCT vùng phẳng là 0,785, DCT toàn ảnh 1,423 và Haar 5,010 mức. DCT vùng phẳng chọn 25% khối 8×8 có độ lệch chuẩn thấp sau gộp 2×2. Ở σ 1, 2, 3, 5, 7, 10, 15, 25, 40 thì MAE tương ứng 0,140 / 0,169 / 0,196 / 0,245 / 0,412 / 0,468 / 0,592 / 1,633 / 3,208. Với 30 đối chứng, trung bình vẫn là 0,318. Đây là sai số so với nhiễu thêm, ảnh nguồn không bảo đảm sạch.

Phân loại trên 480 ca đơn gồm 30 đối chứng, 270 Gaussian và 180 xung. Quy ước nhãn hỗn hợp dự đoán thuộc cả hai nhóm. Loại các tổ hợp nhân tạo khỏi phép tính này.

| Đầu dò | Đúng trong cảnh báo | Tìm được trong ca dương | F1 | Báo sai trên ca âm | Bỏ sót |
|---|---:|---:|---:|---:|---:|
| Gaussian cũ | 97,24% | 52,22% | 0,680 | 1,90% | 47,78% |
| Gaussian mới | 99,07% | 78,52% | 0,876 | 0,95% | 21,48% |
| Xung cũ | 100% | 83,33% | 0,909 | 0% | 16,67% |
| Xung mới | 75,63% | 100% | 0,861 | 19,33% | 0% |

Gaussian nhẹ σ 1–7 tăng từ 21/150 lên 150/150. Ở σ 25 và 40 chỉ nhận ra 3/30 và 0/30. Độ lệch mạnh và cắt ngưỡng có thể tạo nhiều điểm cực trị giống xung. Vì vậy chẩn đoán mới được trả về riêng. Xem `light_noise_evaluation.csv` và `noise_estimation.csv` cho từng mức và sai số căn quân phương.

## Đối chứng lịch sử V1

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
