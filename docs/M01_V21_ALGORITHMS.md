# M1 V2.1 · Thuật toán và cơ sở chọn cấu hình

Mỗi ảnh được đo trong bộ nhớ. Đầu vào là RGB 8 bit, tối thiểu 8 × 8, hiệu chuẩn trên 256 × 256. [Frame](../modules/m01_v21_features.py) giữ riêng ảnh xám, biểu đồ 256 mức, đạo hàm, năng lượng Sobel và vùng hợp lệ. Các hàm đo không nhận nhãn bệnh.

## 1. Nền tảng

Giữ $Y=⌊(299R+587G+114B+500)/1000⌋$, $I=Y/255$. Dùng cùng cách cộng và làm tròn với [V1](../modules/m01_quality.py). Với $N$ điểm và tần suất $p_k$, tính $μ=ΣI/N$, $σ²=max(0,ΣI²/N-μ²)$, $E=-Σp_k log_2(p_k)$ với $p_k>0$, $G=Σ√{Δ_x²+Δ_y²}/N$. Sai phân tiến ở hướng thiếu bằng 0. [Quy ước biên](M01_QUALITY_METRICS.md) của Laplacian và Sobel được giữ nguyên. Độ lệch chuẩn RMS không được đếm như một nguồn thông tin độc lập với phương sai.

Đặt $L=Var(K*I)$ với Laplacian bốn hướng, $T=mean(S_x²+S_y²)$. Điểm E của V2 là trung vị của các điểm chuẩn hóa bền vững đổi dấu trên $G/σ,L/σ²,T/σ²$. Dưới một mức xám RMS, chuyển phép đối chứng sang số liệu chưa chia và đưa ảnh đi rà soát. Các tỷ số V2.1 có mẫu số tối thiểu tương ứng $1/255$ hoặc $1/255²$.

## 2. Xung và hạt

[Mã NumPy và OpenCV](../modules/m01_v21_noise.py) và [ví dụ tính tay](../notebooks/01_v21_noise_optimization.ipynb).

- A xét điểm cực trị và độ lệch trung vị lớn hơn 50 trên cửa sổ 3, 5, 7. B tăng cỡ cửa sổ nếu trung vị chưa nằm giữa cực tiểu và cực đại. C tính $D=|Y-m|$, $d=median(|W-m|)$, $m=median(W)$. Mỗi cực trị có $D>max(32,4d/0,67449)$ đóng góp một điểm vào mật độ. Chỉ trích cửa sổ ở cực trị, lặp giá trị mép như bộ lọc trung vị OpenCV.
- D đếm riêng điểm đơn và cụm tám liên thông. E kiểm tra thêm tỷ lệ cực trị dưới 0,48 trong 5 × 5 và diện tích cụm tối đa 6 hoặc đạt phép B. Đo thêm trong lá đáng tin cậy. Các hằng số này định nghĩa ứng viên thử nghiệm. C và E cùng đạt F1 hiệu chuẩn 1, chọn C ít điều kiện hơn. Vẫn đo mật độ kết hợp cho các bộ dò khác.
- Nhiễu Gaussian được khảo sát bằng sáu nhóm. Với $K=[1,-2,1]^T[1,-2,1]$, $ΣK²=36$. Phần dư thông cao cho ước lượng $mean(|K*Y|)√{π/2}/6$. So sánh với MAD Haar chéo, MAD Laplacian đã chia căn 20, khối ít kết cấu và ảnh thu nhỏ. Cách thông cao liên quan đến [Immerkær, 1996](https://doi.org/10.1006/cviu.1996.0060). Cạnh mảnh có thể bị đếm như nhiễu.
- Khối 8 × 8 phải có mọi điểm hợp lệ. Xếp theo độ lệch chuẩn cộng 32 lần căn năng lượng Sobel trung bình và 8 lần căn cực đại. Dùng phần tư thấp nhất để hạn chế biên. Nếu thiếu khối, ghi thiếu. Hệ số Haar $HH=(a-b-c+d)/2$ trên 2 × 2. Đo $median(|HH|)/0,67449$.
- Biến đổi cosin rời rạc trực chuẩn có hàng $B_{u,i}=α_u cos[π(2i+1)u/16]$, $α_0=1/√8$, các hàng khác bằng 1/2. Đo $BYB^T$ tại $u+v≥11$. Lưu trung vị độ lớn chia 0,67449, phần dưới 0,65 và trên 5 mức, độ phân tán theo khối. Đây là tín hiệu phụ thuộc đặc tính JPEG. Không coi nó là ước lượng chính xác nhiễu cảm biến.
- So sánh biên độ tăng bằng $√{max(0,s_1²-s_0²)}$ trên các cặp trước và sau thêm hạt, với $s_0,s_1$ đo bằng dải cosin. Giả thiết độc lập không còn chính xác sau làm tròn, cắt ngưỡng hoặc nén.

## 3. Trường sáng và màu

[Phép đo trường sáng](../modules/m01_v21_illumination.py) và [sổ minh họa](../notebooks/01_v21_illumination_optimization.ipynb).

Trung bình diện tích ở một phần tư chiều dài mỗi trục rồi làm trơn Gaussian với độ lệch chuẩn tương ứng 8, 20 hoặc 36 điểm ảnh gốc. Với mặt nạ $M$, dùng $K*(IM)/(K*M)$ và bỏ mẫu số gần 0. Đo P95 trừ P5. So sánh chênh đa tỷ lệ, logarit $ln(I+0,01)$ theo mô hình phản xạ nhân chiếu sáng, đóng rồi mở với phần tử elip 9 × 9, kênh giá trị HSV và độ sáng CIELAB. [Jobson và cộng sự](https://pubmed.ncbi.nlm.nih.gov/18282940/) thảo luận vai trò của vùng bao Gaussian. Ở đây chỉ ước lượng dấu hiệu chiếu sáng, không phục hồi phản xạ vật lý.

Trên lưới 8 × 8, tính trung bình vùng hợp lệ, bỏ ô dưới 25% độ phủ. Dùng bình phương tối thiểu khớp $a+bu+cv$ theo tọa độ chuẩn hóa. Trên lưới bổ sung dùng ô vuông cạnh $⌊min(H,W)/12⌋$, lấy $ln(median(Y)+2)$ cho mỗi ô trọn vùng. Đo độ dốc $√{b²+c²}$, phần dư, độ trải P90 trừ P10, tỷ lệ phương sai giải thích và tích vô hướng hai véc-tơ dốc lá và nền. Đòi hỏi ít nhất tám ô. Tổ hợp vùng đạt F1 hiệu chuẩn 0,6822. Điểm sáng nhỏ vẫn dễ bị loại khỏi trung vị.

Tỷ số màu $ln[(R+1)/(B+1)]$ và $G/(R+B+1)$ dùng trung bình kênh 8 bit. So sánh bão hòa HSV, sắc độ Lab và tỷ số theo ô. Chọn tỷ số toàn ảnh theo F1 hiệu chuẩn. Không tự cân bằng trắng. Dấu khối JPEG dùng chênh bước nhảy tại biên bội 8 so với phần còn lại. Dấu dao động gần cạnh được xấp xỉ bằng trung bình độ lớn Laplacian ở các tâm cạnh mạnh. Không định danh được nguồn nén chỉ từ hai dấu hiệu này.

## 4. Mờ trong suy giảm hỗn hợp

Với nhiễu trắng cộng độc lập, trung bình 0 và độ lệch chuẩn chuẩn hóa $s$, năng lượng cộng vào một nhân tuyến tính là $s²ΣK²$. Tổng này bằng 20 cho Laplacian và 24 cho hai Sobel. Dùng

$$T_c=\frac{max(0,T-24s²)}{max(σ²-s²,1/255²)},\qquad L_c=\frac{max(0,L-20s²)}{max(σ²-s²,1/255²)}.$$

Làm trơn ở độ lệch chuẩn 0,9 và 1,8, đo năng lượng còn lại và tỷ số liên tiếp, thêm $10^{-6}$ ở mẫu. Trên 10% cạnh mạnh theo tỷ lệ thứ nhất, đo trung vị $8(max_7-min_7)/(√{S_x²+S_y²}+0,001)$ và tỷ lệ tâm còn trên nửa năng lượng ở tỷ lệ thứ hai. Bề rộng này chỉ là đại lượng thay thế. Thử lọc trung vị 3 × 3 tạm trên bản sao. Loại phương án dùng độc lập do F1 hiệu chuẩn chỉ đạt 0,689. [Sổ suy giảm hỗn hợp](../notebooks/01_v21_mixed_degradation.ipynb) có kiểm tra nhiễu trắng và một ca bỏ sót thật trong thí nghiệm.

## 5. Khóa điểm và ngưỡng

[Hiệu chuẩn](../modules/m01_v21_calibration.py) dùng điểm tuyến tính cho từng loại can thiệp. Không huấn luyện mạng nơ-ron. Với đặc trưng dương lệch phải được chọn trước, lấy $ln(1+x)$, mật độ xung nhân 65.536 trước logarit. Trừ trung vị, chia độ lệch chuẩn của phần hiệu chuẩn, chặn tại ±8. Thay thiếu bằng **tâm trong phép chuẩn hóa**, còn báo cáo gốc giữ thiếu. Thêm trị tuyệt đối cho màu. Tối thiểu hóa $Σ[ln(1+exp(s_i))-y_i s_i]+||w||²/2$ với $s_i=b+w^Tz_i$. Hệ số tự do không bị phạt. Không đưa định danh, mức suy giảm, tên can thiệp hay lớp bệnh vào đặc trưng.

Chia bốn nếp bằng mã nguồn theo modulo 4. Một nguồn chỉ ở một nếp. Dùng điểm ngoài nếp để chọn ngưỡng tối đa F1 tại ranh giới khác điểm, sau đó khớp lại hệ số trên toàn bộ hiệu chuẩn. Chọn phương pháp mờ theo trung bình F1 đơn và hỗn hợp. Với các loại còn lại chọn theo F1 gộp. Số ngoài nếp có tham gia lựa chọn nên chỉ báo cáo kiểm chứng cuối trên phần giữ riêng. Các điểm không phải xác suất.

| Bộ dò | Phương pháp | Ngưỡng điểm lớn hơn |
|---|---|---:|
| Xung | C, MAD cục bộ | 0,053925 |
| Hạt | F, kết hợp phổ và không gian | 0,260903 |
| Chiếu sáng | Kết hợp ô và vùng | −0,252128 |
| Mờ | Bù nhiễu, đa tỷ lệ, biên và phổ | −0,376512 |
| Nén lại | Khối, dao động, phổ và biên | −1,098953 |
| Màu | Tỷ số kênh | 1,194280 |

Ngưỡng trên áp dụng cho điểm đã kết hợp. Chế độ nhanh dùng E của V2 và nhánh dải tần riêng cho nhiễu. Chế độ thích ứng dùng nhánh dải tần nếu tỷ lệ hệ số nhỏ dưới 0,10, biên độ trên 4 và mật độ xung kết hợp dưới 0,0005. Các điểm sát ngưỡng trong khoảng 0,2 hoặc bất đồng mờ với V2 chuyển kiểm tra bổ sung. Điều phối nén dựa vào đuôi P99 V2, lý do ở [báo cáo giới hạn](M01_V21_LIMITATIONS.md).

## 6. Chi phí và kiểm chứng

Với cửa sổ cố định, biểu đồ, đạo hàm, tích chập tách được, biến đổi khối, phân tích liên thông và bản đồ có chi phí tuyến tính theo số điểm. Cửa sổ MAD cần bộ nhớ tỷ lệ số ứng viên nhân diện tích cửa sổ. Phép chọn trung vị theo khối dùng NumPy, trích ứng viên bằng khung nhìn. Hệ nhỏ ba hệ số mặt phẳng dùng bình phương tối thiểu. Thời gian, mức dùng bộ nhớ và khác biệt giữa các chế độ được ghi [riêng](M01_V21_PERFORMANCE.md).
