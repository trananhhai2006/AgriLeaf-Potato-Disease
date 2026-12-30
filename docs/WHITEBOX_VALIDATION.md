# Kiểm chứng hộp trắng

Trong repo, chạy `python -m validation.verify_whitebox`. Từ gốc gói, chạy `python verify_whitebox.py`. Xem từng giá trị tính tay, thực đo, sai số cực đại, dung sai và kết quả trong outputs/whitebox/results.csv và results.json. Bản lúc dựng gói nằm tại docs/results.csv. Dùng Python thường, không dùng -O vì bộ kiểm thử bổ sung có assert. Dữ liệu do nhóm xây dựng. Số trong ngoặc vuông theo danh mục báo cáo.

## M1 · modules/m01_core/basic_metrics.py [1]

rgb_to_gray làm tròn nửa lên 0,299R + 0,587G + 0,114B. Ba màu cơ bản 255 cho 76,150,29. measure trên hai hàng [0,255] với x=Y/255 có tổng 2, tổng bình phương 2, N=4. µ=Σx/N=0,5, σ²=Σx²/N−µ²=0,25. H=−Σp log₂p=1 bit. gradients cho sai phân dọc 0, ngang [1,0] mỗi hàng, G=Σhypot/N=0,5. diagnose so chặt, bằng ngưỡng không bật cờ. Đặt ngưỡng tương phản 0,3 và G 0,6 để cả hai cờ cùng bật.

## M2 · modules/m02_core/point_operations.py [1]

Y=[[0,51],[102,255]]. negative=255−Y. logarithm=255 ln(1+Y)/ln256. gamma_correct=255(Y/255)^γ, γ=2 cho [0,10,41,255]. make_lut tính 256 giá trị rồi apply_lut tra trực tiếp. endpoints nội suy hạng 3p tại p=0,02 và 0,98 ra 3,06 và 245,82. stretch chặn 255(Y−P2)/(P98−P2) về miền byte rồi làm tròn. slicing chọn 51≤Y≤102, đổi hai điểm này thành 255 và phần còn lại thành 0 hoặc giữ nguyên. ROI chiếm 2/4.

## M3 · modules/m03_core/histogram.py và local.py [1,3]

distribution với [[0,0],[1,2]] đếm h=[2,1,1]. Chia 4 được PDF, cộng dồn ra F=[0,5, 0,75, 1]. equal_lut dùng (L−1)(F−Fmin)/(1−Fmin), L=3. match_lut với đích [7,8] lấy mức nhỏ nhất đủ CDF nên ra [7,8,8]. sliding với lưới 0…8 có 5/9 giá trị ≤4 tại tâm nên ra 142. redistribute cắt [7,1,0,0] ở 2, dư 5, chia mỗi ô 1 và cộng 1 vào ô đầu. Kết quả [4,2,1,1]. CLAHE tối ưu có quy tắc viền và phân dư riêng, không đòi bằng sliding.

## M4 · modules/m04_core và modules/demo.py [1]

convolution.correlate tính Σxk, lật hạt cả hai chiều khi convolve. Lưới 1…9 nhân 0…8 ra 240 hoặc 120 tại tâm. template_matching.similarity dùng tích vô hướng chia hai chuẩn. [1,0] và [2,1] cho 2/√5, trừ trung bình cho ZNCC=1. kernel chuẩn hóa các trọng số [1,1,1], [1,2,1] và exp(−i²/2), i từ −1 đến 1. separable áp dọc rồi ngang, với ramp tuyến tính đối xứng giữ tâm 4 như filters.median lấy thứ năm. NumPy và OpenCV đối chiếu riêng. spatial so từng ảnh nhiễu với cùng nguồn. Hai sai lệch 0,2 cho MSE=4/2, PSNR=20log₁₀(255/√MSE)=45,1205 dB. Tám điểm số khác được tính lại từ tổng bình phương số nguyên.

## M5 · modules/m05_core/fourier.py và filters.py [1,8,9]

dft2 nhân exp(−2πi(ur/H+vc/W)) trên hàng r cột c, nghịch đảo đổi dấu chia HW. [[1,2],[3,4]] cho DC=10, hai tần số đơn −2 và −4, tần số chéo 0. shift dịch nửa trục, forward bằng FFT đã dịch. Với D0=0,5, D²/D0² tại bốn ô là [[2,1],[1,0]]. transfer lấy chỉ thị ≤1, exp(−t/2) hay 1/(1+t²) với t=D²/D0². six_steps kiểm LP+HP khôi phục đầu vào trước lượng tử hóa.

## M6 · modules/m06_edges.py và validation/whitebox/canny.py [2,7]

_edges trên ramp 0…8 dùng Roberts hai chéo −4,−2. Prewitt và Sobel lấy hiệu phải trái theo [1,1,1] và [1,2,1], chuyển vị cho chiều kia. Độ lớn lần lượt √20, √360 và √640. compass quét tám mặt nạ có ba trọng số +5, năm trọng số −3. Ba điểm 1 đúng hướng cho 15. Xung tâm 40, Laplace bốn góc trọng số 2 và tâm −8 cho −320. _sharpen với a=0,5 cho 40−aΔ/4=80 trong vùng cho phép.

canny hỗ trợ làm trơn nhị thức tùy chọn. Sobel trên bước 0→100 cho dx=400, dy=0. Tính hypot, atan2 modulo 180°, chia bốn hướng gần nhất. NMS giữ điểm lớn hơn phía trước và không nhỏ hơn phía sau, bỏ vành ngoài. hysteresis từ hạt >150 lan tám hướng qua điểm >50. [151,80,60,50,80] chỉ giữ ba điểm đầu. OpenCV mặc định L1, bản NumPy L2. Làm trơn, viền phản chiếu, làm tròn, góc lượng tử và xử lý hòa có thể gây khác biệt. Chỉ so trực tiếp vùng trong của bước thẳng, không khẳng định đồng nhất tổng quát.

## M7 · modules/rle.py và modules/archive.py [4,5]

rle_encode tách 256 A thành 255+1. tree ghép nút nhẹ nhất, phá hòa theo byte nhỏ nhất. huffman_encode ABBA có A=0, B=1, ghép 0110 rồi đệm 0000 thành 96. Kiểm tra tiền tố thêm trên ba ký hiệu. lzw_encode ABABABA thêm AB, BA, ABA theo mã 256…258, xuất 65,66,256,258. lzw_decode gặp mã đúng bằng chiều dài bảng thì nối từ trước với byte đầu. Kiểm tra cả ba chiều giải mã. Với ba bản [[0,0],[1,2]], ALF2 chọn LZW 8 byte, hai RLE 20 byte mỗi luồng, header và CRC 30 byte. Cr=12/78, Dr=1−78/12.

## Sai số

Số nguyên, byte, mã và cờ yêu cầu chính xác. Số thực 64 bit cho phép 10⁻¹⁰ vì tổng ngắn và sai số sin/cos. PSNR làm tròn thập phân cho phép 10⁻⁸. Tương quan float32 dùng 10⁻⁶, độ lớn gradient vài chục dùng 10⁻⁵. Đây là giới hạn cho các ma trận trên.
