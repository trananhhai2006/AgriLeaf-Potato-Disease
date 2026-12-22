# Sáu bước và sáu bộ lọc

1. Đổi sang số thực. Nếu đệm, lưu chỉ số khung ban đầu.
2. Tính FFT2 và chuyển DC về tâm.
3. Xây hàm truyền H cùng lưới.
4. Nhân từng phần tử G = H × F.
5. Dịch ngược và biến đổi ngược, kiểm tra phần ảo.
6. Cắt đệm, đo trước khi làm tròn và chỉ chặn miền ở đầu ra ảnh.

Đặt D = hypot(fy,fx), t = D/D₀. `fftfreq` trả chu kỳ/điểm theo từng chiều, tần số cao nhất theo một trục là 0,5. Đường chéo có thể đạt √0,5. 32 ô trên chiều 256 tương đương 64 ô trên 512. Đếm ô trực tiếp tạo sai lệch khi đổi cỡ hoặc đệm.

| Họ | Thông thấp LPF | Thông cao HPF | Hạn chế |
|---|---|---|---|
| Ideal · lý tưởng | 1 khi t ≤ 1, còn lại 0 | 1 khi t > 1 | Dao động viền |
| Gaussian · Gauss | exp(−t²/2) | 1−exp(−t²/2) | Mất kết cấu |
| Butterworth | 1/(1+t²ⁿ) | 1−1/(1+t²ⁿ) | Bậc lớn cắt gắt |

Tại t = 1, LPF lần lượt cho 1, 0,60653 và 0,5. HPF loại DC, có giá trị âm và dương. Trung bình của căn bậc hai công suất của đáp ứng cao tần có dấu ở D₀=0,18 trên 560 ca tuần hoàn lần lượt là 17,91, 15,15 và 16,37 mức xám. Xem `highpass.csv` trong kho nghiên cứu. Không xếp hạng phục hồi bằng ảnh chỉ có biên. Minh họa nhấn cao tần H = 1 + 0,15 HPF giữ DC nhưng cũng tăng nhiễu.

## So sánh miền không gian

Một Gauss liên tục có σ không gian = 1/(2πD₀). Trên cùng ảnh ngẫu nhiên, đệm phản chiếu, M4 lấy nhân hữu hạn bán kính ⌈4σ⌉ rồi lượng tử hóa. M5 dùng hàm truyền lấy mẫu và đo trước làm tròn. MAE là 0,2502 ở 0,12 nhưng 2,7538 ở 0,25. Khi σ nhỏ, xấp xỉ liên tục kém chính xác gần Nyquist.

`band` tạo dải thông hình Gauss quanh bán kính chọn, có thể giới hạn hướng bằng cos⁸ của lệch góc, hoặc lấy phần bù chặn dải. Chặn cả vành có thể làm mất chi tiết ở hướng vô can. Xem [so sánh](EXPERIMENTS.md).
