# Thuật toán và điều kiện chấp nhận

## Cửa sổ và ô

[local.py](../../modules/m03_core/local.py) đếm số láng giềng không lớn hơn tâm trong cửa sổ w×w và chia cho số điểm hợp lệ. Đây chính là CDF cục bộ tại mức cần tra. Lặp theo độ lệch, thời gian $O(HWw^2)$, bộ nhớ tạm $O(HW)$. Phản chiếu không lặp điểm biên. So w bằng 3, 5, 7, 15, 31. Với 5/9 điểm không vượt tâm, kết quả là 142.

AHE (cân bằng thích ứng) dùng CDF trực tiếp theo ô. CLAHE (cân bằng thích ứng giới hạn tương phản) cắt ở $\max(1,\lfloor cN/256\rfloor)$ với N điểm hợp lệ của ô, chia đều phần dư và rải số dư cuối từ 0 theo bước nguyên. [Quy ước OpenCV](https://github.com/opencv/opencv/blob/4.x/modules/imgproc/src/clahe.cpp) dùng số ô mỗi chiều, ví dụ 8 trên cạnh 256 tạo ô rộng 32. [scikit-image](https://scikit-image.org/docs/stable/api/skimage.exposure.html#skimage.exposure.equalize_adapthist) dùng giới hạn chuẩn hóa và kích thước vùng theo điểm ảnh. Không chuyển ngang giá trị c. Với mặt nạ, ô trống trả bảng đồng nhất. Dùng nội suy song tuyến tính giữa các tâm, ghim ở biên ngoài, phản chiếu phần đệm cuối. Dùng OpenCV cho nhánh toàn khung sau đối chiếu NumPy. Chia phần dư xong, một số mức có thể vượt ngưỡng ban đầu.

## Bảo toàn và đo

- Phép điểm chung dùng bảng tra theo mức, thời gian $O(HW+256)$ sau khi chọn tham chiếu. Khớp trong luồng chính tính bảng từ vùng lá, áp cho toàn khung. CLAHE theo lá dùng biểu đồ chỉ trong lá và chuyển mềm $w=\min(1,d/6)$ với d là khoảng cách tới nền. Theo dõi thay đổi độ lớn Sobel ở vành trong một điểm để cảnh báo nguy cơ quầng.
- Lấy 25% dịch sáng đề xuất, làm tròn rồi chặn dịch chung trong $[-\min RGB,255-\max RGB]$. Dịch cả ba kênh cùng lượng bảo toàn hiệu kênh. Bão hòa và màu cảm nhận vẫn có thể đổi. Đo ΔE76, Δab trên Lab thực và dịch sắc theo cung ngắn khi hai phía đều đủ bão hòa. Cắt kênh là tỷ lệ mẫu kênh bằng 0 hoặc 255 trong lá.
- Trong lõi co 3×3, lấy vùng trơn dưới phân vị 25 và biên mạnh từ phân vị 90 theo Sobel gốc. Đo $R=\sqrt{(E_{sau}+1)/(E_{trước}+1)}$ với E là trung bình bình phương Laplacian trên cùng điểm trơn. Tỷ số MAD (độ lệch tuyệt đối trung vị của Laplacian) và biên cộng 1 vào tử, mẫu. Đó là chỉ báo tần số cao có thể chứa gân lá. Không lọc nhiễu.
- Vành ứng viên tạo bằng giãn vuông 9×9, giao lá rồi bỏ ứng viên. $CNR=|\mu_1-\mu_2|/\sqrt{\sigma_1^2+\sigma_2^2+10^{-8}}$. Hai miền lần lượt là ứng viên và vành. Để trống nếu thiếu miền. Tính thêm lượng tin trong vùng, trung bình phương sai cửa sổ 5×5, độ sáng, độ dốc biên và sai sắc ứng viên. Không dùng CNR để xác định bệnh.

## Bộ chọn

1. Đối chiếu hợp đồng M2. Khóa giữ nguyên cho danh sách hậu kiểm theo mã hoặc băm RGB đầu vào, yêu cầu rà soát và mặt nạ không đáng tin. M1 đo cùng mặt nạ và chế độ. Chế độ thích ứng nâng lên nghiên cứu nếu nghi nhiễu, mờ, có cảnh báo hoặc có nhu cầu. Chạy lô dùng nghiên cứu ngay từ đầu.
2. Chỉ xét khi sáng ngoài phân vị 10–90 vùng lá, độ lệch chuẩn thấp hơn phân vị 10, chênh phân vị 90–10 của các ô 8×8 vượt phân vị 90 hiệu chuẩn, hoặc có cờ M1 tương ứng. Mỗi ô cần ít nhất 25% diện tích lá. Loại trước nếu có rủi ro nghiêm trọng theo cờ điều phối M1.
3. So khoảng cách tới trung vị sáng, phần thiếu tương phản và phần vượt chênh sáng điển hình. Lợi ích mỗi vấn đề là mức giảm sai lệch chia cho sai lệch cũ với mẫu số tối thiểu 1. Trung bình phải dương và không vấn đề đã kích hoạt nào xấu thêm quá một mức. Yêu cầu giảm khoảng cách phân bố, hoặc giảm chênh sáng mà không giảm tương phản khi có vấn đề chiếu sáng.
4. Cân bằng chỉ xét khi ít tương phản. Không chạy CLAHE nếu chỉ có vấn đề phơi sáng. Bác ứng viên vượt điều kiện màu, nhiễu, viền hoặc giảm biên. Xếp theo lợi ích trên cùng ảnh. M1 nghiên cứu kiểm lại lần lượt đến khi có ảnh không phát sinh cờ vận hành, cờ cũ hoặc yêu cầu xem lại. Không dùng điểm tổng hợp. Giữ nguyên nếu không có phương án đạt. Bảng từng ảnh lưu rõ lý do, không phải mọi phương án đều cần chạy M1 lần cuối.
