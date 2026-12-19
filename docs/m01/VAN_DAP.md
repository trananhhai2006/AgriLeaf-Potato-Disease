# Vấn đáp Module 1

Mốc V1, V2 và 2.1 trong câu hỏi là các giai đoạn nghiên cứu. API hiện hành dùng 2.1.

## Ảnh xám và phép đo bắt buộc

1. **Vì sao chỉ dùng ảnh màu?** Để tự kiểm chứng chuyển xám, quan sát được vùng nâu trên lá xanh và không đếm lặp các phiên bản.
2. **Vì sao không lấy trung bình ba kênh?** Phép đổi đã chọn gán trọng số lớn hơn cho lục. Với đỏ thuần, nó cho 76 thay vì 85.
3. **Nếu đọc ảnh bằng OpenCV thì cần lưu ý gì?** Thứ tự mặc định là BGR (lam, lục, đỏ). Cần đảo về RGB (đỏ, lục, lam) trước khi dùng công thức.
4. **Độ sáng giống nhau có đảm bảo tương phản giống nhau?** Không. Hai điểm 0 và 254 có cùng trung bình với hai điểm 127 nhưng phương sai khác nhau.
5. **Khi nào lượng thông tin đạt 8 bit?** Khi 256 mức xuất hiện đồng xác suất. Ảnh đồng nhất chỉ có một mức và cho 0 bit.
6. **Vì sao bỏ mức có xác suất 0?** Vì $\lim_{p\to0^+}p\log_2p=0$. Bỏ mức đó giúp tránh tính lôgarit của 0.
7. **Ghép bốn khối giống nhau làm thay đổi gì?** Tỷ lệ các mức giữ nguyên. Những đường nối mới làm $G$ của ví dụ tăng khoảng 0,056734.
8. **Tại sao chỉ dùng 1.721 ảnh để lập ngưỡng?** Để 431 ảnh còn lại không tham gia tính ngưỡng, giúp đánh giá trên các tệp khác.
9. **Tại sao không cộng số cờ để tính số ảnh lỗi?** Một ảnh có thể bật nhiều cờ. Mẫu ebd47dca có ba cờ nhưng chỉ tính là một ảnh cần xem.
10. **Có thể suy ra độ chính xác từ ảnh giả lập không?** Chỉ có thể kết luận về các biến đổi đã thử. Muốn đo sai báo và bỏ sót trên ảnh thật, cần nhãn chất lượng độc lập và tách nhóm theo lá hoặc buổi chụp.

## Công thức và quy ước

11. **Mục tiêu của M1 V2 là gì?** Mô tả vấn đề chất lượng ảnh và gợi ý cách kiểm tra hoặc xử lý tiếp theo. Không kết luận loại bệnh.
12. **Vì sao giữ bốn cột V1?** Để so sánh từng ảnh với mốc đã nghiệm thu và tiếp tục dùng đúng các ngưỡng cũ khi đánh giá.
13. **Vì sao đổi kiểu trước khi trừ?** Phép trừ trên số nguyên không dấu có thể quay vòng khi kết quả âm.
14. **Tại sao chia cho 255?** Mức xám 8 bit có cực đại 255. Chuẩn hóa cho phép dùng chung quy ước của phiếu CSE456.
15. **Phương sai nào được dùng?** Phương sai tổng thể của tất cả điểm trong vùng, chia cho số điểm hợp lệ. Độ lệch chuẩn giữa các ảnh trong bảng thống kê lại dùng mẫu số n−1.
16. **RMS có độc lập với phương sai không?** Không. Trên cùng vùng và miền chuẩn, RMS là căn phương sai. Chỉ một đại lượng đi vào thành phần tương phản.
17. **Vì sao ảnh đồng nhất cần xử lý riêng?** Độ lệch chuẩn bằng 0. Phép tính số thực có thể cho sai số dương rất nhỏ nên phải kiểm tra trực tiếp cực tiểu và cực đại.
18. **Entropy cao có đồng nghĩa nhiều chi tiết hữu ích?** Nhiễu cũng trải rộng tần suất. Entropy không biết cấu trúc nào có ý nghĩa.
19. **Tại sao không dùng số 0 cho dữ liệu thiếu?** 0 có thể là giá trị đo thật. Ví dụ ảnh đều có độ nét 0, còn vùng không có điểm không cho phép đo.
20. **Điểm cuối hàng có độ lớn sai phân bằng 0 không?** Chỉ thành phần không còn điểm kế tiếp được đặt 0. Ở góc dưới phải cả hai thành phần đều bằng 0.

## Độ nét và nhiễu

21. **Tại sao dùng ba phép đo nét?** G mô tả sai phân bậc một, Laplacian đo biến thiên bậc hai, Tenengrad tổng hợp biên Sobel. Chúng nhạy khác nhau với cấu trúc và nhiễu.
22. **Nhân Laplacian bốn láng giềng có tổng bao nhiêu?** Bằng 0. Vì thế miền hằng không có đáp ứng.
23. **Khác biệt giữa tích chập và tương quan là gì?** Tích chập lật nhân theo cả hai trục. Với Sobel cần thống nhất dấu trước khi so từng điểm.
24. **Tại sao phản chiếu ở mép ảnh?** Để tránh đưa dải 0 nhân tạo vào khung. Bản NumPy và OpenCV phải dùng cùng quy ước.
25. **Tại sao T không có căn bậc hai?** Định nghĩa được chọn là trung bình tổng bình phương hai đạo hàm, tức năng lượng biên.
26. **Ảnh tối có thể bị coi là mờ vì sao?** Khi nhân cường độ với a trong khoảng 0–1, G giảm theo a ngay cả khi hình học biên giữ nguyên.
27. **Tại sao chia L và T cho phương sai?** Khi không cắt mức, chúng cùng tăng theo bình phương hệ số nhân cường độ.
28. **Khi nào chuẩn hóa tương phản thất bại?** Phương sai gần 0 làm tỷ số bất ổn. Cắt mức và nhiễu cũng phá vỡ mô hình biến đổi tuyến tính.
29. **Vì sao ảnh nhiễu có thể đạt điểm nét cao?** Nhiễu sinh sai phân lớn ở tần số cao. Trong phép thử hỗn hợp, ba chỉ số đều không còn giảm đều.
30. **MAD là gì?** Trung vị của độ lệch tuyệt đối so với trung vị, ít bị vài giá trị cực đoan chi phối.
31. **Vì sao chia MAD cho 0,67449?** Đây là phân vị 75% của chuẩn tắc, dùng để đưa MAD về đơn vị độ lệch chuẩn dưới giả định Gauss.
32. **Căn 20 xuất phát từ đâu?** Tổng bình phương hệ số của nhân Laplacian là 4² + 4 = 20. Độ lệch chuẩn nhiễu trắng đi qua nhân tăng theo căn 20.
33. **Hệ số Haar chéo phản ánh gì?** Hiệu chéo ở khối 2 × 2. Họa tiết nhỏ trên lá cũng có thể gây tín hiệu mạnh.
34. **Vùng ít biên có chắc là phẳng?** Không. Tứ phân vị năng lượng Sobel thấp nhất chỉ là lựa chọn tương đối trong từng ảnh.
35. **Vì sao cờ xung có thể báo nhầm?** Các điểm quá sáng, quá tối hoặc bị cắt do xử lý vẫn có thể khác trung vị lân cận.

## Không gian, ánh sáng và màu

36. **Vì sao đánh giá lá sau M2 không gây vòng lặp?** Lần đầu chỉ cần ảnh RGB. Mặt nạ đã có được truyền vào lần đo bổ sung, không kích hoạt chạy lại M2.
37. **Tại sao không nhân ảnh với mặt nạ rồi tính như ảnh thường?** Các điểm nền bằng 0 làm sai trung bình và tạo biên giả quanh lá.
38. **Tâm hợp lệ cho Sobel là gì?** Tâm có toàn bộ cửa sổ 3 × 3 thuộc lá, với mép khung được phản chiếu.
39. **Nếu mặt nạ trống thì sao?** Vẫn có hồ sơ toàn ảnh. Đo lá không khả dụng và cần rà soát nếu mặt nạ đã được cung cấp.
40. **Mặt nạ trắng toàn khung có đúng không?** Có thể lá lấp khung, nhưng không thể dựa vào mặt nạ đó để chứng minh nền đã được loại.
41. **Vì sao dùng 248 cặp tham khảo?** Chúng qua kiểm tra tên, hình học và tương quan bên trong ít nhất 0,90. Chọn lọc này hạn chế khả năng suy rộng.
42. **Ảnh tách nền có phải nhãn bệnh?** Không. Chỉ dùng làm tham khảo hình dạng lá.
43. **Độ nhạy mặt nạ đo gì?** Thay đổi tương đối lớn nhất của G trong lá sau co, giãn hoặc dịch hai điểm. Nó không đo đúng sai tuyệt đối.
44. **Cửa sổ càng nhỏ càng tốt?** Cửa sổ nhỏ cho vị trí chi tiết hơn nhưng ít điểm, ước lượng entropy kém ổn định và tăng số ô.
45. **Tại sao có ô trắng trên bản đồ?** Không đủ hỗ trợ hợp lệ. Màu trắng không biểu thị bão hòa.
46. **Phân biệt ảnh sáng với ảnh bị cắt mức thế nào?** So trung bình với tỷ lệ điểm đúng cực trị, tỷ lệ gần cực trị và cấu trúc lân cận.
47. **Tại sao trường sáng phải chuẩn hóa theo mặt nạ?** Nếu chỉ làm trơn ảnh nhân mặt nạ, vùng sát rìa bị kéo tối bởi nền 0.
48. **Vệt bệnh rộng có thể làm sai trường sáng không?** Có. Vùng màu tự nhiên biến đổi chậm cũng nằm trong miền tần số thấp.
49. **Tại sao không lấy trung bình số học của sắc độ?** Sắc độ là góc tuần hoàn. Trung bình góc 1° và 359° phải gần 0°.
50. **Vì sao không tự cân bằng trắng theo trung bình xám?** Phiến lá xanh chiếm ưu thế, nên trung bình kênh khác nhau có thể là đặc điểm thật.

## Thực nghiệm và phản biện

51. **Giả thuyết nào giải thích nhóm 103 ảnh mốc sương?** Kết cấu, tương phản, nền, nguồn chụp, nén và mất nét đều có thể góp phần. Dữ liệu quan sát không xác định được một nguyên nhân duy nhất.
52. **Vì sao ghép đối chứng cùng nhãn?** Để mô tả khác biệt trong cùng nhóm ảnh, tránh lấy chênh lệch giữa các nhóm làm bằng chứng về chất lượng.
53. **Kết quả ghép có loại hết nhiễu gây nhầm không?** Không. Diện tích trung bình gần nhau nhưng RMS vẫn khác. Việc chọn ca theo G cũng tạo chênh lệch ngay từ đầu.
54. **Vì sao vẫn có 103 ảnh mốc sương ở V2?** Phân bố đặc trưng khác theo nhóm. Chỉ 62 ảnh mốc sương trùng hai danh sách. Không cân bằng số cảnh báo bằng nhãn bệnh.
55. **Tại sao chia trước khi tạo biến thể?** Cùng một ảnh nguồn sinh các biến thể phụ thuộc nhau. Chia sau có thể để nội dung gần trùng xuất hiện ở hai phía.
56. **431 ảnh giữ riêng có là tập kiểm tra hoàn toàn mới không?** Không. Các ảnh đã được phân tích trong M1 và M2 trước đây.
57. **Dương và âm giả lập được định nghĩa thế nào?** Dương là ảnh đã nhận can thiệp đang xét. Âm là ảnh nhận can thiệp đơn khác. Không mặc định ảnh nguồn sạch.
58. **Vì sao báo cáo độ chính xác cân bằng?** Vì các nhóm dương và âm có số lượng khác nhau. Chỉ số này cho hai tỷ lệ nhận dạng đúng trọng số ngang nhau.
59. **Tại sao cần thêm độ chuẩn xác khi độ nhạy cao?** Ví dụ cờ xung phát hiện đủ 192 biến thể nhưng chỉ 29,81% lần bật cờ đúng loại can thiệp.
60. **Tại sao nghiên cứu loại bỏ không chỉ xem tổng cờ?** Thêm tín hiệu có thể phát hiện vấn đề mới hoặc gây báo nhầm. Cần xem cả độ nhạy, đặc hiệu và từng loại suy giảm.
61. **Điểm 90 có nghĩa 90% khả năng ảnh tốt không?** Không. Điểm thực nghiệm là phép tổng hợp mức lệch theo phân bố hiệu chuẩn.
62. **Nếu điểm cao nhưng có nguy cơ mất chi tiết thì sao?** Cờ nghiêm trọng vẫn dẫn đến rà soát. Điểm không được dùng để hủy cờ.
63. **Tại sao M5 không nhận ảnh nào?** Chưa có bằng chứng đủ về nhiễu tuần hoàn. Dấu khối JPEG không được coi là bằng chứng đó.
64. **Hệ thống có tự sửa ảnh không?** Không. Kế hoạch gồm lý do, thứ tự, điều kiện chấp nhận và phương án giữ nguyên. Chưa gọi M3–M7.
65. **Cần gì trước khi công bố chất lượng trên ảnh thật?** Nhãn độc lập, quy tắc xử lý ca không chắc chắn, đối chiếu giữa người chấm và báo cáo theo cách lấy mẫu. Nên có thêm tập ảnh từ nguồn chụp khác.

## Xung, hạt và kết cấu

66. **Tại sao V2 phát hiện đủ xung nhưng độ chuẩn xác chỉ 29,81%?** Có 192 lần đúng dương và 452 lần bật cờ trên can thiệp khác. Tỷ số là 192/644.
67. **Dùng cực trị làm điều kiện cần có thể bỏ sót gì?** Điểm xung đã qua nội suy hoặc nén có thể không còn bằng 0 hoặc 255.
68. **Tại sao trung vị 7 × 7 có thể kém 3 × 3?** Ô rộng dễ vượt đường bao lá, trộn nền và gân nên tâm không còn đại diện cho lân cận.
69. **Khi nào tăng cỡ cửa sổ ở phương án B?** Khi trung vị chưa nằm nghiêm ngặt giữa cực tiểu và cực đại. Dừng ở cỡ 7.
70. **Vì sao ngưỡng C có phần sàn 32?** MAD bằng 0 ở vùng phẳng. Phần sàn tránh coi mọi sai khác lượng tử nhỏ là xung.
71. **Nếu MAD cục bộ là 10 thì C đòi hỏi độ lệch bao nhiêu?** Lớn hơn khoảng 59,31 mức, vì bốn lần 10 chia 0,67449 lớn hơn 32.
72. **Tại sao giữ cụm xung trong phương án D?** Hai xung sát nhau tạo cùng thành phần liên thông. Loại mọi cụm sẽ làm mất các ca này.
73. **Tại sao chọn C dù E cũng đạt F1 hiệu chuẩn bằng 1?** C ít điều kiện, có phép kiểm tra trực tiếp trên ma trận nhỏ và không phụ thuộc mặt nạ.
74. **Điểm mạnh của dải cosin cao là gì?** Một số hệ số thường bị lượng tử hóa mạnh khi nén. Thêm nhiễu sau nén có thể làm chúng xuất hiện trở lại.
75. **Tại sao điều đó cũng là điểm yếu?** Đổi định dạng, mức nén hoặc thứ tự can thiệp làm thay đổi phân bố hệ số dù độ nhiễu cảm nhận tương tự.
76. **Vì sao ước lượng mức tăng cần hai ảnh?** Phải ước lượng phần đã tồn tại trước khi thêm nhiễu. Một ảnh sau xử lý không cho biết mức ban đầu.
77. **Tại sao trừ phương sai rồi lấy căn?** Với hai nguồn độc lập, hiệp phương sai bằng 0 và phương sai tổng bằng tổng hai phương sai.
78. **Sai số 1,36 có nghĩa gì?** Mức tăng ước lượng lệch tuyệt đối trung bình 1,36 mức xám trên các cặp Gaussian đơn mới. Không phải sai số cảm biến ngoài thực địa.

## Chiếu sáng và màu

79. **Nếu mẫu số trường sáng bằng 0 thì sao?** Vị trí đó thiếu dữ liệu. Điền 0 sẽ tạo vùng tối giả.
80. **Tại sao dùng logarit trên trung vị ô?** Chuyển tích gần đúng thành tổng để phân tích xu thế theo không gian. Hằng số cộng giúp tránh logarit của 0.
81. **Tích vô hướng hai độ dốc có ý nghĩa gì?** Giá trị dương lớn cho thấy lá và nền cùng thay đổi độ sáng theo hướng tương tự. Đó chỉ là bằng chứng hỗ trợ.
82. **Một điểm sáng nhỏ lọt qua cơ chế nào?** Trung vị có thể loại đỉnh nhỏ, còn làm trơn làm giảm biên độ. Bộ mới chỉ phát hiện 18/144 ca điểm sáng.
83. **Tại sao bỏ ô không trọn lá trong phép đo xu thế bổ sung?** Để không nhầm thay đổi tỷ lệ nền mỗi ô với độ dốc chiếu sáng.
84. **Khi nào tỷ số màu kém ổn định?** Khi kênh ở mẫu rất nhỏ hoặc bị cắt ngưỡng. Cộng 1 giới hạn phép chia nhưng không phục hồi thông tin.
85. **Có thể dùng dấu nén lại để quyết định chụp lại không?** Không. Nó bật trên 2.041 ảnh gốc. Cần kiểm tra khối và chi tiết lá tại ảnh nguồn.

## Mờ và nhiều suy giảm

86. **Vì sao bù 24 lần phương sai cho Tenengrad?** Mỗi nhân Sobel có tổng bình phương hệ số 12. Năng lượng hai hướng cộng lại bằng 24 lần phương sai nhiễu trắng.
87. **Khi nào bù nhiễu quá mức?** Khi coi kết cấu cao tần là nhiễu hoặc khi nhiễu có tương quan. Hiệu có thể âm và bị chặn về 0.
88. **Tại sao đặt sàn một mức xám RMS?** Mẫu số gần 0 có thể phóng đại sai số số học. Đây là quy tắc ổn định, không xác nhận ảnh có đủ nét.
89. **Bề rộng tương đương khác độ rộng quang học ra sao?** Nó phụ thuộc cửa sổ, nhân Sobel và mức làm trơn. Muốn suy ra độ rộng quang học cần thêm mô hình và chuẩn đo.
90. **Tại sao lọc trung vị tạm không được xuất làm ảnh mới?** Lọc có thể xóa gân hoặc đốm nhỏ. Mục tiêu ở đây là thử độ nhạy của phép đo.
91. **Đảo thứ tự nhiễu và mờ có thay nhãn can thiệp không?** Không thay tập loại phép đã thêm, nhưng thay bằng chứng còn quan sát được.
92. **123/128 đo điều gì?** Tỷ lệ phát hiện lại dấu mờ trên đúng hai mức hỗn hợp mà V2 từng bỏ sót. Không phải độ chuẩn xác của mọi ảnh hỗn hợp.
93. **Vì sao phải xem cả sai dương của mờ hỗn hợp?** Một bộ dò luôn bật sẽ có độ nhạy 100%. Cần cả tổ hợp không chứa mờ để tính độ chuẩn xác.
94. **Không có cờ mờ ở ảnh nguồn cho phép kết luận gì?** Chỉ biết không ảnh nào vượt ngưỡng mới. Vẫn cần xem lại 111 ca bất đồng với E của V2.

## Hiệu chuẩn, kiểm chứng và tích hợp

95. **Vì sao loại cả 104 cặp ghép cũ khi chọn nguồn mới?** Tránh dùng lại ảnh đã được khảo sát chi tiết qua biến thể hoặc vai trò đối chứng.
96. **Dùng bốn nếp theo mã ảnh ngăn rò rỉ gì?** Ngăn cùng một ảnh xuất hiện dưới các biến thể khác nhau ở hai phía của một lượt hiệu chuẩn.
97. **Vì sao kiểm tra theo mã vẫn chưa đủ độc lập?** Hai tệp khác nhau có thể cùng lá, thiết bị hoặc bối cảnh. Muốn đánh giá khả năng chuyển nguồn cần dữ liệu chụp độc lập.
98. **Vì sao lấy mẫu lại theo nguồn?** Các biến thể từ cùng ảnh chia sẻ kết cấu. Lấy từng hàng độc lập thường đánh giá thấp độ bất định.
99. **Độ nhạy cao có thể đi kèm độ chuẩn xác thấp thế nào?** Hạ ngưỡng làm tăng số ca dương đúng và có thể tăng mạnh số sai dương. Phải xem cả mẫu số của hai tỷ lệ.
100. **Vì sao thêm đo chiếu sáng làm F1 tăng nhưng tỷ lệ sai nhãn cũng tăng?** F1 dương không tính đúng âm, còn tỷ lệ sai nhãn tính mọi phần tử. Thêm sai dương có thể lấn số sai âm vừa giảm.
101. **Tại sao F1 trung bình giảm ít nhưng vẫn phải cảnh báo nhánh thích ứng?** Trung bình trải trên chín nhãn. Có 81 nhãn nhiễu đúng của nghiên cứu bị nhánh nhanh bỏ qua.
102. **Chế độ nhanh trả thiếu có tốt hơn trả sai không?** Có. Mã gọi phân biệt chưa đo với đã đo dưới ngưỡng và có thể kích hoạt chế độ đầy đủ.
103. **Vì sao lưu bộ nhớ đệm trong từng ảnh?** Tránh tính lặp đạo hàm và tránh giữ mảng ảnh cũ sau khi chuyển nguồn.
104. **Vì sao hai luồng có thể chậm hơn?** Tranh chấp băng thông bộ nhớ, lịch thực thi và chi phí tạo tác vụ có thể lớn hơn thời gian tiết kiệm.
105. **Kiểm chứng hộp trắng bằng cách nào?** Thay số trên ma trận nhỏ, so sánh trung vị với SciPy và OpenCV, so sánh cơ sở cosin với biến đổi thư viện và kiểm tra khả năng tái tạo cờ qua API.
106. **M2 nên làm gì nếu Gamma tăng sáng nhưng làm lộ hạt?** Giữ ảnh gốc làm đối chứng, đánh giá nhiễu đầy đủ, kiểm tra gân, màu và bão hòa rồi từ chối ứng viên nếu chưa chứng minh được lợi ích.
