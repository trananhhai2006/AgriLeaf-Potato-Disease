# 20 tình huống phản biện

Nói đoạn đầu trong khoảng 20–40 giây. Dùng dòng tiếp theo để mở bằng chứng và trả lời sâu. Các đường dẫn experiments và tests thuộc kho phát triển.

## 1. Vì sao 30 ảnh đều không khớp?

Mẫu chỉ là một lát cắt 24×24 của một lá. Các lá khác có hình gân, hướng và độ sáng khác nhau. Giá trị ZNCC lớn nhất là 0,73347 trong khi ngưỡng khóa là 0,77809. Chúng em giữ ngưỡng và hiển thị ứng viên tốt nhất để người xem kiểm tra.

**Đối chiếu** · modules/m04_core/template_matching.py · match. Xoay 90° giảm ZNCC còn 0,498 dù có mẫu. Nếu dò thêm góc thì số phép thử và nguy cơ khớp tình cờ tăng thế nào?

## 2. Không khớp có chứng minh thuật toán sai?

Muốn chấm sai phải biết mẫu có mặt. Chúng em dùng một nguồn biết vị trí và các ảnh dán mẫu. Ba kích thước 18, 24 và 36 đều cho IoU 1. Trên tập đánh giá không có hộp chuẩn nên chỉ công bố số cửa sổ vượt ngưỡng.

**Đối chiếu** · experiments/detail.py · controls. Mẫu 44 px lệch 6,40 px. Khi mẫu vượt dải tỷ lệ, vì sao vẫn có thể qua ngưỡng?

## 3. G giảm gần 70% có phải thất bại?

G đo mọi biến thiên, gồm nhiễu và gân. Early giảm từ 0,10709 còn 0,03253. Đây là cảnh báo mất chi tiết. Chúng em xem thêm phần biên giữ lại, vùng bên trong lá và sai số với chuẩn có kiểm soát trước khi kết luận.

**Đối chiếu** · modules/m01_core/basic_metrics.py · measure. So crop A và E. Nếu thêm nhiễu làm G tăng thì ảnh có tốt hơn không?

## 4. Vì sao sau M4 còn M5?

M4 kiểm tra cửa sổ cục bộ và các loại nhiễu. M5 cho phép thao tác trực tiếp với đáp ứng tần số và quan sát gợn. Hai phép lọc nối tiếp nhân các đáp ứng ở miền tuyến tính, nên cần đo mức mờ tích lũy.

**Đối chiếu** · modules/demo.py · spatial, frequency. G của B là 0,0427 và D là 0,0310. Vì sao đệm và làm tròn làm đẳng thức tích chỉ gần đúng?

## 5. Có cần cả hai bộ lọc?

Không có bằng chứng cả hai luôn cần. Với Gaussian σ15 thêm vào M3, chỉ M5 đạt 20,33 dB, cả hai còn 19,17. A giữ nguyên ảnh nhiễu đạt 24,63. Chúng em giữ hai bước cho mục đích thực hành và công bố cả kết quả bất lợi.

**Đối chiếu** · experiments/detail.py · ablate. F đạt 20,76 dB. Cần lô nào trước khi quyết định đổi mặc định?

## 6. M4 và M5 khác nhau ở đâu?

M4 thực hiện tổng có trọng số trên lân cận hoặc trung vị phi tuyến. M5 biến đổi toàn ảnh đệm rồi nhân phổ với hàm truyền. Với lọc tuyến tính có thể liên hệ qua định lý tích chập, còn trung vị không có một đáp ứng tuyến tính cố định.

**Đối chiếu** · modules/m05_core/filters.py · six_steps. Xem cực trị bước lý tưởng vượt khoảng 23 mức. Vì sao đệm phản chiếu giảm nối giả?

## 7. Vì sao chọn Canny khi Prewitt ổn định hơn?

Canny làm mảnh và nối biên yếu từ hạt mạnh, phù hợp để quan sát đường bao. Khoảng 94,8% điểm thuộc cụm dài. Prewitt giữ IoU cao hơn khi thêm nhiễu, nhưng các vệt dày dễ giao nhau hơn. Hai chỉ số trả lời hai câu hỏi khác nhau.

**Đối chiếu** · modules/m06_edges.py · _edges. IoU khoảng 0,799 so với 0,469. Muốn đo vị trí đúng cần nhãn cạnh nào?

## 8. Vì sao archive chính không dùng LZW?

Hai bộ mã cùng nén một mặt phẳng, rồi cộng đủ chi phí. Trên Early, Huffman cho 91.025 byte, LZW 95.284. Chọn nhỏ hơn theo từng ảnh. LZW vẫn được chạy và có tệp riêng để chứng minh khả năng giải mã.

**Đối chiếu** · modules/archive.py · encode. Trên ảnh hằng LZW thắng 134 so với 141 byte. Mã 16 bit gây bất lợi gì?

## 9. Sáu test bỏ qua có đáng lo?

Đây là sáu phép đối chiếu cần hồ sơ M4 và M5 lịch sử. Không thể phục hồi chứng cứ gốc bằng cách sinh lại số liệu hôm nay. Chúng em giữ điều kiện bỏ qua và bổ sung kiểm tra độc lập trên ma trận nhỏ, ảnh mới và mẫu có tọa độ.

**Đối chiếu** · tests/test_m04_robust.py · test_real_conflict. Hai ca yêu cầu đúng 1.106 và 1.111 pixel thay đổi. Cần bản nào để tái kiểm?

## 10. Tại sao Late không làm nét?

Một ảnh Late có cờ xem lại từ M2. M6 tạo bản thử, nhưng không dùng nó cho kết quả. G sau M5 và M6 đều 0,02630. Quyết định phụ thuộc chất lượng đầu vào, không đọc tên lớp.

**Đối chiếu** · modules/m06_edge_sharpen.py · compare. Xem upstream_review và trial. Nếu G tăng nhưng vùng bảo vệ đổi thì xử lý ra sao?

## 11. Phần nào tự triển khai?

Nhóm dùng NumPy cho thang xám, sai phân, histogram, LUT, tương quan, DFT trực tiếp và tham chiếu Canny. Codec dùng byte, cây và từ điển Python. Ma trận nhỏ cho phép kiểm tra bằng tay thay vì chỉ dựa vào ảnh đầu ra.

**Đối chiếu** · verify_whitebox.py · suite. Tích 1…9 với 0…8 bằng 240. Khi lật hạt vì sao còn 120?

## 12. Phần nào dùng hàm tối ưu?

OpenCV thực hiện dò mẫu, lọc tách, CLAHE và Canny trên đường chạy. SciPy tính FFT. Chúng em kiểm tra với kết quả giải tích và đối chiếu NumPy ở nơi quy ước trùng nhau. Hệ số tăng tốc thực đo phụ thuộc cả bộ nhớ.

**Đối chiếu** · modules/m04_core/convolution.py · separable. Hệ số lý thuyết 2,5, trung vị lượt đo riêng 1,98. Thời gian này gồm ghi PNG không?

## 13. Có thể công bố độ chính xác chẩn đoán?

Không có chuyên gia gán mặt nạ bệnh hoặc bộ phân loại đã thẩm định. ROI chỉ chọn khoảng sáng, còn vùng nghi tổn thương dựa trên màu. Không thể lấy số điểm biên hay số mẫu khớp thay cho độ chính xác bệnh học.

**Đối chiếu** · main_pipeline.py · run. Early có ROI 11,01%. Cần nhãn và thiết kế tách tập nào để chấm vùng bệnh?

## 14. Nếu ảnh không có lá?

Pipeline vẫn có thể tính toán ảnh xám, lọc và nén. Mặt nạ có thể rỗng hoặc chọn nhầm vật khác. Cờ rà soát chỉ giúp tránh một số thao tác làm nét, không chứng nhận ảnh có lá. Phải kiểm tra lớp phủ bằng mắt.

**Đối chiếu** · modules/m02_core/point_operations.py · leaf_mask. Ảnh hằng kích hoạt constant_bypass. Nếu có nền xanh thì mặt nạ có thể sai ra sao?

## 15. Trình bày Huffman và LZW bằng tay?

ABBA có hai ký hiệu đồng tần suất. Gán A bằng 0 và B bằng 1, được 0110 rồi đệm thành byte 96. Với ABABABA, thêm AB, BA, ABA từ 256 và xuất 65,66,256,258. Bên nhận dựng lại bảng theo cùng quy ước.

**Đối chiếu** · modules/archive.py · huffman_encode, lzw_decode. Khi đọc 258, ghép từ trước với ký tự đầu. Vì sao phải phá hòa nhất quán?

## 16. Entropy tăng có đồng nghĩa ảnh tốt?

Entropy đo độ phân tán xác suất mức xám, bỏ qua vị trí. Nhiễu dàn rộng histogram và cũng làm tăng entropy. Trên Early, AHE đạt gần 7,98 bit nhưng có thể khuếch đại nền. Chúng em xem thêm sai lệch khi thêm nhiễu.

**Đối chiếu** · modules/m01_core/basic_metrics.py · measure. Nếu xáo trộn tọa độ, H giữ nguyên. G có giữ nguyên không?

## 17. Histogram matching có mất thông tin?

Có thể nhiều mức nguồn đi vào một mức đích do CDF rời rạc. LUT đơn điệu giữ thứ tự không giảm nhưng không bảo đảm có nghịch đảo. Với đích chỉ gồm 7 và 8, ba mức nguồn cho 7,8,8. Hai mức sau đã gộp.

**Đối chiếu** · modules/m03_core/histogram.py · match_lut. Nếu đích không chứa mức trung gian, nội suy thay đổi điều gì?

## 18. Kiểm tra trùng giữa hai tập thế nào?

Manifest chọn một đại diện cho mỗi SHA-256 trước khi chọn mẫu. Đối chiếu 30 SHA với 1.373 nội dung hiệu chuẩn cho giao rỗng. Điều này loại trùng byte. Hai lần chụp cùng lá hoặc cùng ảnh mã hóa lại vẫn có thể khác SHA.

**Đối chiếu** · experiments/overnight.py · select. Trong 4.522 JPG có 2.152 nội dung khác nhau. Vì sao nên tách theo cây?

## 19. Có thể chạy ngoại tuyến?

Sau khi cài đủ thư viện và Tcl/Tk, dữ liệu tham chiếu, bốn mẫu và bộ kiểm chứng đều ở trong gói. Chạy từ thư mục đã giải nén. Nếu không có giao diện, CLI dùng cùng hàm xử lý. Cài mới ngoại tuyến cần bộ wheel phù hợp.

**Đối chiếu** · live_demo.py · Demo.apply. Dùng pip check và --help. Làm gì khi thư mục đích đã chứa kết quả?

## 20. Vì sao PSNR cần chuẩn?

PSNR quy sai lệch bình phương về dB theo đỉnh 255. Hai ảnh phải đồng tọa độ và cùng thang. Chúng em tạo nhiễu trên M3, dùng M3 trước nhiễu để chấm. So đầu ra với RGB gốc sẽ cộng cả sai lệch chủ đích do đổi màu và chuẩn hóa.

**Đối chiếu** · modules/demo.py · spatial. MSE bằng 2 cho khoảng 45,12 dB. Khi MSE bằng 0 phải ghi gì?
