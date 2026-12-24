# Vấn đáp M6–M7 · Dò biên và nén không mất dữ liệu

## M6 · Đạo hàm và biên ảnh

**1. Biên ảnh là gì?**

Vùng cường độ thay đổi nhanh theo vị trí. Bộ dò biên tạo dấu hiệu hình học, không xác định đó là tổn thương bệnh.

**2. Sobel tính gì?**

Xấp xỉ đạo hàm theo hai trục bằng hai mặt nạ 3×3. Mặt nạ kết hợp làm trơn theo một trục với sai phân theo trục kia.

**3. Prewitt khác Sobel thế nào?**

Prewitt dùng trọng số đều theo hướng làm trơn; Sobel đặt trọng số lớn hơn ở hàng/cột giữa. Cả hai xấp xỉ gradient nhưng đáp ứng nhiễu khác nhau.

**4. Laplacian là gì?**

Tổng đạo hàm bậc hai theo x và y. Nó không có hướng như gradient và thường nhạy với nhiễu.

**5. Vì sao trả cả độ lớn gradient?**

Hai thành phần đạo hàm cho biết hướng và cường độ thay đổi. Độ lớn kết hợp chúng để tạo bản đồ mạnh yếu.

**6. Canny có phải chỉ là một kernel?**

Không. Canny làm trơn, tính gradient, triệt cực đại không thuộc đường biên và dùng hai ngưỡng nối các cạnh yếu với cạnh mạnh.

**7. “Tự cài” trong bài thực hành là gì?**

`experiments/m06_m07/reference.py` tính correlation 3×3 bằng cửa sổ NumPy và stencil Sobel, Prewitt, Laplacian. Đây là bản tham chiếu dễ kiểm tra; API ảnh thật dùng OpenCV tối ưu.

**8. Vì sao so với `BORDER_REFLECT_101`?**

Kết quả ở mép phụ thuộc quy tắc đệm. Cố định cùng quy tắc giúp đối chiếu công bằng giữa NumPy và OpenCV.

**9. Sai khác bằng 0 có chứng minh bộ dò đúng trên ảnh tự nhiên không?**

Không. Nó xác nhận hai phép cài đặt tính cùng kernel trên cùng quy ước biên; cần nhãn biên độc lập để đo độ chính xác phát hiện.

**10. Vì sao làm nét mặc định tắt?**

Tăng tương phản cạnh có thể khuếch đại nhiễu, tạo clipping hoặc làm thay đổi chi tiết. M6 giữ nguyên nếu M5 yêu cầu rà soát và bảo vệ vùng tổn thương.

**11. Vì sao không làm nét mẫu 36 ảnh?**

Đây là kiểm tra dò biên và nén; không có nhãn độc lập để kết luận làm nét có lợi cho tổn thương. Cờ rà soát M5 cũng chặn xử lý khi cần.

## M7 · Mã hóa và kích thước

**12. M7 dùng codec nào?**

API gọi OpenCV để mã hóa PNG và giải mã lại PNG. PNG dùng bộ lọc dòng và DEFLATE; DEFLATE kết hợp LZ77 với mã Huffman.

**13. PNG có mất dữ liệu không?**

Không so với chính mảng RGB đưa vào encoder. M7 kiểm tra mảng giải mã khớp chính xác từng pixel.

**14. PNG có khôi phục ảnh trước khi lưu JPEG được không?**

Không. Ảnh mẫu PlantVillage đã là JPEG. PNG chỉ tránh tạo thêm tổn hao sau ảnh RGB hiện tại; artifact đã có từ JPG vẫn còn.

**15. Tỷ số `raw_to_png` được tính thế nào?**

Tổng số byte RGB thô chia tổng byte PNG. Lớn hơn 1 nghĩa PNG nhỏ hơn biểu diễn thô; đây không phải tỷ số PNG/JPEG.

**16. Vì sao PNG lớn hơn JPG nguồn?**

JPEG bỏ bớt thông tin để đạt tệp nhỏ. PNG bảo toàn chính xác điểm ảnh đã giải mã nên thường lớn hơn đáng kể.

**17. Tỷ số PNG/JPG 6,91 có nghĩa gì?**

Trên mẫu này, kích thước PNG trung bình khoảng 6,91 lần kích thước tệp JPG nguồn. Con số thay đổi theo nội dung, chất lượng JPEG và bộ mã hóa.

**18. Vì sao so thêm với JPEG chất lượng 95 mã hóa lại?**

Để đối chiếu hai định dạng trên cùng ảnh M6. JPEG mới vẫn là nén mất dữ liệu và chất lượng 95 không đồng nghĩa điểm ảnh khôi phục chính xác.

**19. RLE tự cài có phải thuật toán PNG?**

Không. Bản minh họa lưu các cặp số lượng/giá trị để dạy giải mã lossless. PNG dùng DEFLATE, nên RLE mẫu không thể đại diện hiệu quả hay cấu trúc PNG.

**20. Vì sao RLE thường phình ảnh màu?**

Byte ảnh màu tự nhiên ít lặp liên tiếp; mỗi run còn cần byte đếm và byte giá trị. RLE hữu ích hơn khi dữ liệu có chuỗi lặp dài.

**21. 36 ảnh có đủ để khẳng định tỷ số trên toàn bộ tập không?**

Không. Đây là mẫu phân tầng có seed cố định, 12 ảnh mỗi lớp, nhằm kiểm tra và minh họa. Báo cáo giữ cỡ mẫu và tỷ số từng ảnh để tránh khái quát quá mức.

**22. “PASS kỹ thuật” có nghĩa nhận diện biên chính xác không?**

Không. Nó xác nhận hợp đồng API, so khớp số học và vòng PNG trên mẫu đã thử. Chưa có nhãn biên độc lập nên không tuyên bố precision/recall hay độ chính xác tổn thương.
