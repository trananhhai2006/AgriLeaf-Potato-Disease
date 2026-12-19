# Đo chất lượng toàn khung, trong lá và cục bộ

Dùng [hàm đánh giá](../../modules/m01_quality.py) trên RGB 8 bit. Gọi `assess_quality(rgb)` trước M2. Sau khi có mặt nạ, gọi `assess_quality(rgb, mask, "research")` trên cùng RGB gốc. Đánh giá mặt nạ với ảnh tách nền là bước đối chứng ngoại tuyến.

## Toàn khung và trong lá

Đặt $Y$ là ảnh xám 8 bit do M1 V1 tính, $I=Y/255$, $N$ là số điểm được chọn, $p_k$ là tần suất tương đối của mức $k$. Với toàn khung, gọi lại trực tiếp [mã M1 V1](../../modules/m01_quality.py). Với lá, lấy mẫu tại mặt nạ trên ảnh gốc. Không nhân ảnh với mặt nạ trước khi lấy đạo hàm.

| Đại lượng | Cách tính | Cách diễn giải trên lá |
|---|---|---|
| Độ sáng $μ$ | $ΣI/N$ | Trung bình toàn khung có thể bị nền sáng kéo lên |
| Phương sai $σ²$ | $Σ(I-μ)²/N$ | Độ phân tán của mức xám, phụ thuộc cả nền |
| Tương phản hiệu dụng | $σ=√{σ²}$ | Cùng thông tin với phương sai, chỉ dùng một trong hai trong điểm |
| Lượng tin Shannon $E$ | $-Σ_{p_k>0}p_k log_2(p_k)$ trên 256 mức | Đơn vị bit, không mô tả vị trí gân và đốm |
| Độ lớn biến thiên $G$ | Trung bình $√{Δ_x²+Δ_y²}$ | Sai phân tiến, hướng thiếu ở mép hoặc đi ra ngoài lá bằng 0 |
| Phương sai Laplacian $L$ | Phương sai tổng thể của $K*I$ | Nhạy với chi tiết nhỏ, nhiễu và tương phản |
| Tenengrad $T$ | Trung bình $S_x²+S_y²$ với đạo hàm Sobel | Nhấn mạnh cạnh mạnh, không loại được ảnh hưởng của kết cấu |

Dùng số thực 64 bit. Trong [bản NumPy](../../modules/m01_core/advanced_metrics.py), lật hai chiều nhân tích chập. Nhân Laplacian là `[[0,1,0],[1,-4,1],[0,1,0]]`. Nhân Sobel ngang trước khi lật là `[[1,0,-1],[2,0,-2],[1,0,-1]]`, nhân dọc là chuyển vị. Tại mép khung phản chiếu không lặp điểm biên. Chỉ giữ tâm có đầy đủ 3 × 3 trong lá. Bản nhanh dùng [bộ lọc OpenCV](https://docs.opencv.org/4.13.0/d4/d86/group__imgproc__filter.html) với `BORDER_REFLECT_101`, Laplacian cỡ 1 và Sobel cỡ 3.

Ví dụ ma trận ba hàng `[0,0,1]` giống nhau. Tại tâm, Laplacian bằng $0+0+0+1-4×0=1$, Sobel ngang bằng $1+2+1=4$, dọc bằng 0. Đóng góp cho $T$ là 16. Đây là giá trị tại tâm, còn $L$ cần tính trên tập tâm hợp lệ. Nếu $σ=0$, các tỷ số theo tương phản không xác định. Khi đó quy tắc E dùng bằng chứng D nếu có. Không chia cho một số nhỏ tùy ý.

## Nhiễu, màu và chiếu sáng

- Với phần dư thông cao $R=(K*I)/√{20}$, số 20 là tổng bình phương phần tử của nhân. Đo độ lệch chuẩn, sau đó đo $MAD(R)/0,67449$ với $MAD(x)=median(|x-median(x)|)$. Lặp lại trên phần tư năng lượng Sobel thấp nhất để hạn chế cạnh. Hệ số hiệu chỉnh dựa trên giả thiết Gaussian, không chứng minh loại nhiễu.
- Với khối `[[a,b],[c,d]]` trong lá, hệ số Haar chéo là $(a-b-c+d)/2$. Dùng cùng phép chuẩn hóa MAD trên ít nhất bốn khối hợp lệ. Đây là biến thể tự viết theo ý tưởng [ước lượng nhiễu bằng hệ số sóng con](https://scikit-image.org/docs/0.23.x/api/skimage.restoration.html#skimage.restoration.estimate_sigma). Gân và đốm vẫn có thể gây tín hiệu cao.
- Xung là điểm 0 hoặc 255 lệch trung vị 3 × 3 hơn 0,25 trên miền chuẩn hóa. Dấu khối nén là chênh lệch trung bình bước nhảy tuyệt đối qua biên bội 8 so với các vị trí còn lại ở hai hướng. Chỉ xét hai đầu hợp lệ. Không kết luận nhiễu tuần hoàn từ dấu khối.
- Báo cáo riêng tỷ lệ $Y=0$, $Y=255$, $Y≤5$, $Y≥250$. Mức gần biên chỉ để mô tả. Cờ dựa trên đuôi cực trị. Cần xem vùng phản sáng, bóng, nền và tổn thương trước khi kết luận mất chi tiết.
- Trường sáng $F=B_{65}(I M)/B_{65}(M)$ với $B$ là trung bình cửa sổ vuông, $M$ là mặt nạ. Bỏ mẫu có mẫu số 0. Độ chênh $U=P_{95}(F)-P_5(F)$ lớn nghĩa là kém đồng đều hơn. Màu lá và nền vẫn có thể gây chênh sáng.
- Tóm tắt trung bình đỏ, lục, lam, sắc độ theo góc tròn có trọng số bão hòa, độ bão hòa và độ sáng HSV, cùng $L^*,a^*,b^*$ trong CIELAB. Sắc độ không xác định khi véc-tơ tổng triệt tiêu. Không giả thiết trung bình lá là màu xám và không cân bằng trắng tự động.

## Phép đo cục bộ và mặt nạ

Sáu bản đồ biểu diễn trung bình, độ lệch chuẩn, độ nét, nhiễu MAD, lượng tin và trường sáng. Mỗi ô phải có ít nhất 25% điểm hợp lệ. Lấy trung vị và khoảng P90 trừ P10 giữa các ô. Khi không có lá, bản đồ quay về toàn khung, số liệu riêng cho lá vẫn thiếu. Dữ liệu thiếu là `NA` trong CSV, `null` trong JSON và `NaN` trong bản đồ.

| Cửa sổ / bước | Lưới | Thời gian trung vị, ms | Sáu mảng, byte | Thay đổi lượng tin khi dịch 1 điểm, bit |
|---|---|---:|---:|---:|
| 64 / 64 | 4 × 4 | 15,024 | 768 | 0,006221 |
| 32 / 32 | 8 × 8 | 18,900 | 3.072 | 0,016926 |
| 32 / 16 | 15 × 15 | 59,576 | 10.800 | 0,016372 |
| 16 / 16 | 16 × 16 | 34,321 | 12.288 | 0,039246 |

Lưới 8 × 8 cho biết vị trí chi tiết hơn 4 × 4, trong khi cửa sổ chồng lấn tốn hơn ba lần thời gian với mức thay đổi gần nhau. Dung lượng chỉ tính mảng kết quả. Phép thử dịch vòng theo một trục là kiểm tra ổn định cục bộ. Khối 16 × 16 dùng thêm cho so sánh vùng, yêu cầu ít nhất 16 điểm mỗi nhóm. Gờ sáng mảnh chỉ đại diện gân. Phần lá còn lại chưa được xác nhận khỏe. Vùng ứng viên M2 không phải nhãn bệnh.

Mặt nạ rỗng làm mất phép đo trong lá. Mặt nạ phủ kín, dưới 10% khung hoặc không còn tâm 3 × 3 được đánh dấu không chắc chắn. Kiểm tra thêm độ lệch lớn nhất của $G$ trong lá khi co, giãn bằng phần tử elip 5 × 5 hoặc dịch phải hai điểm, chia cho $G$ ban đầu. Mốc P95 hiệu chuẩn là 0,024740. Với cặp tách nền đủ điều kiện, dùng thêm tỷ lệ điểm bất đồng toàn khung ở mốc P95 là 0,053619. Giữ số liệu thô để điều tra nhưng loại bằng chứng lá không đáng tin khỏi quy tắc kết hợp.

## Đối chứng lịch sử V2 và điểm thử nghiệm

Các ngưỡng dưới đây mô tả nghiên cứu cũ. Xem [phương pháp hiện hành](ALGORITHMS.md) để biết quy tắc chính thức. API trả `quality_score=None`.

Giữ mốc V1 cho tối $μ<0,404855$, sáng $μ>0,590036$, tương phản kém $σ²<0,013328$, ít thông tin $E<6,694761$. Số ở đây đã làm tròn. Dùng `parameters.json` cho tính toán. Với $z(x)=(x-median(x))/(MAD(x)/0,67448975)$, thay thang đo bằng khoảng tứ phân vị chia 1,3489795 nếu MAD bằng 0. Khi cả hai bằng 0, trả về thiếu. [Bảng so sánh](EXPERIMENTS.md) trình bày cách chọn quy tắc mờ.

| Cờ bổ sung | Quy tắc trên tập hiệu chuẩn |
|---|---|
| Nghi nhiễu | Cả MAD vùng ít biến thiên và Haar vượt P95 tương ứng |
| Nghi xung, dấu khối nén | Từng đại lượng vượt P99 riêng |
| Bão hòa | Tỷ lệ 0 hoặc 255 vượt P99 tương ứng |
| Chiếu sáng không đều | Cả $U$ và độ trải sáng giữa ô vượt P95 |
| Dấu lệch màu | Trị tuyệt đối của điểm chuẩn hóa $a^*$ hoặc $b^*$ vượt 3, hoặc bão hòa HSV vượt P99 |

Các đuôi phân bố dùng cho sàng lọc. Chưa có bằng chứng rằng chúng tối ưu cho ảnh thật. [Bộ điều phối](../../modules/m01_core/quality_policy.py) ưu tiên rà soát mặt nạ, mất nét nặng, bão hòa, màu, nén và lượng tin thấp. Tiếp theo là thử chỉnh sáng, tương phản, chiếu sáng, kiểm tra nhiễu rồi mới xem xét làm nét. M5 cần bằng chứng tuần hoàn bổ sung. Mỗi bước lưu lý do và điều kiện chấp nhận. Không tự gọi module xử lý.

Sáu rủi ro lần lượt là $|z(μ)|$, $-z(σ)$, trung vị của $-z(G),-z(L),-z(T)$, điểm chuẩn hóa nhiễu vùng ít biến thiên, $z(U)$ và $-z(E)$. Điểm thành phần bằng $100[1-min(3,max(0,r))/3]$. Tổng có trọng số nghịch tổng trị tuyệt đối tương quan hạng Spearman từng hàng, kể cả đường chéo, rồi chuẩn hóa tổng bằng 1. Trọng số là 0,2225 / 0,1342 / 0,1395 / 0,1976 / 0,1787 / 0,1276. So sánh thêm trọng số đều và nhân đôi trọng số nét rồi chuẩn hóa. **Điểm thử nghiệm** không phải xác suất. Không dùng điểm để hủy cảnh báo hoặc xóa ảnh.
