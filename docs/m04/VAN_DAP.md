# 132 câu vấn đáp M4

Câu 1–100 giữ nội dung nền tảng và đối chứng V1. Câu 101–132 trình bày quyết định 2.0.

## Phép toán và xử lý biên

1. **Miền không gian là gì?** Đó là lưới tọa độ điểm ảnh. Một phép lọc tại tâm đọc giá trị quanh tọa độ đó.

2. **Vì sao phải khai báo tâm mặt nạ?** Tâm xác định điểm nhận kết quả. Dịch tâm một ô làm dịch bản đồ dù trọng số giữ nguyên.

3. **Tương quan khác tích chập ra sao?** Tương quan giữ hướng trọng số khi quét. Tích chập đảo cả trục hàng và cột của trọng số.

4. **Khi nào hai phép cho cùng đầu ra với mọi ảnh?** Khi mặt nạ bất biến qua quay 180° và hai phép dùng cùng tâm, cùng quy tắc biên.

5. **Dùng mặt nạ nào để phát hiện lỗi lật?** Dùng trọng số tăng 0 đến 8 trên ảnh tăng 1 đến 9. Hai kết quả tâm phải là 240 và 120.

6. **Tại sao không nhân trực tiếp hai mảng uint8?** Tích 200 × 2 có thể tràn thành 144. Đổi kiểu trước phép nhân, giữ dấu và chỉ lượng tử hóa ở cuối.

7. **Tại sao cần đệm biên?** Cửa sổ tại góc vượt ảnh. Đệm xác định dữ liệu cho các tọa độ thiếu.

8. **Đệm 0 có nhược điểm gì?** Trên ảnh sáng đồng nhất nó kéo thấp trung bình gần rìa, tạo viền tối.

9. **Phản chiếu trong M4 có lặp điểm ngoài cùng không?** Không. Dãy 1,2,3 kéo dài một ô mỗi đầu thành 2,1,2,3,2.

10. **Sao chép biên có thể làm sai ở đâu?** Một điểm nhiễu ngay góc được nhân bản vào nhiều ô, dễ chi phối cả thống kê cửa sổ.

11. **Lọc hợp lệ thu nhỏ ảnh bao nhiêu?** Với bước một và mặt nạ h×w, kích thước còn (H−h+1)×(W−w+1). Cần cộng độ lệch tâm khi so với ảnh gốc.

12. **Vì sao chọn kích thước lẻ?** Cho một tâm nguyên rõ ràng. Mặt nạ chẵn cần thêm quy ước neo điểm.

13. **Chuẩn hóa tổng trọng số bằng một có tác dụng gì?** Bảo toàn mức hằng ở cửa sổ có dữ liệu hằng. Đệm 0 có thể phá giả thiết này sát biên.

14. **Bộ lọc trung bình làm gì với xung sáng đơn lẻ?** Phân tán năng lượng xung ra vùng cửa sổ. Trên nền 0, xung 255 với ô 3×3 tạo khoảng 28,33 tại tâm.

15. **Với nhiễu độc lập, phương sai sau trung bình n điểm là bao nhiêu?** Bằng σ²/n khi các điểm có cùng phương sai. Hiệu ứng giảm yếu hơn khi nhiễu tương quan.

16. **Vì sao trung bình xóa cả gân mảnh?** Trọng số không phụ thuộc khác biệt cường độ nên trộn qua hai phía gân.

17. **Tính tổng cửa sổ bằng ảnh tích phân thế nào?** Lấy tổng đến góc dưới phải, trừ hai dải phía trên và trái, rồi cộng lại phần giao bị trừ hai lần.

18. **Khi nào dùng ảnh tích phân?** Có lợi khi hỏi nhiều tổng chữ nhật trên một ảnh. Cần thêm bộ nhớ và kiểu đủ lớn cho tổng tích lũy.

## Nhân lọc và trung vị

19. **Tạo bộ lọc nhị thức 5 điểm thế nào?** Lấy hàng bậc 4 của tam giác Pascal là 1,4,6,4,1 rồi chia 16.

20. **Vì sao ma trận nhị thức 3×3 chia 16?** Vector 1,2,1 có tổng 4. Tích ngoài có tổng 4 × 4.

21. **Nhị thức liên hệ Gaussian ra sao?** Hàng Pascal chuẩn hóa là phân bố của tổng thử Bernoulli cân bằng. Khi tăng bậc, hình dạng tiến gần đường chuông.

22. **Nhị thức và Gaussian khác nhau ở quyền điều chỉnh nào?** Nhị thức gắn độ trải với bậc. Gaussian cho chọn σ riêng, sau đó bị cắt theo cửa sổ.

23. **Sigma của nhân Gaussian có phải sigma nhiễu không?** Không. Một đại lượng đo độ trải theo khoảng cách pixel, đại lượng kia đo biên độ dao động cường độ.

24. **Vì sao phải chuẩn hóa lại Gaussian rời rạc?** Lấy mẫu và cắt miền làm tổng hữu hạn khác 1 dù tích phân trên miền liên tục bằng 1.

25. **Khi σ tiến gần 0 thì sao?** Trọng số tập trung vào tâm. Đầu ra tiến đến ảnh gốc, khả năng làm trơn giảm.

26. **Khi σ rất lớn với kích thước cố định thì sao?** Trọng số trong cửa sổ gần bằng nhau nên gần lọc trung bình.

27. **Tại sao không dùng cùng kích thước cho mọi ảnh?** Biên, kích thước đốm và biên độ nhiễu khác nhau. Mặt nạ lớn có thể xóa cấu trúc nhỏ.

28. **Lọc trung vị có tuyến tính không?** Không. Trung vị của hai dãy 0,0,9 và 9,0,0 đều bằng 0 nhưng trung vị của tổng là 9.

29. **Vì sao trung vị phù hợp nhiễu muối tiêu?** Một số ít cực trị không làm đổi thứ tự các điểm chính giữa nhiều như khi lấy tổng.

30. **Khi nào trung vị thất bại?** Khi xung chiếm đa số cửa sổ hoặc tín hiệu hữu ích là các chấm nhỏ trông giống xung.

31. **Trung vị hai chiều có tách được như nhân tuyến tính không?** Không nói chung. Với các hàng 0,0,9 và 0,0,9 và 9,9,9, trung vị chung bằng 9 nhưng trung vị các trung vị hàng bằng 0.

32. **Trung vị thích ứng mở rộng cửa sổ khi nào?** Khi trung vị chưa nằm hẳn giữa cực tiểu và cực đại, tăng cạnh thêm hai đến giới hạn.

33. **Giai đoạn kiểm tâm có vai trò gì?** Nếu trung vị đạt yêu cầu và tâm nằm giữa hai cực trị, giữ tâm để hạn chế thay chi tiết.

34. **Trung vị chuyển mạch khác trung vị thích ứng thế nào?** Chuyển mạch đặt bộ phát hiện trước và chỉ thay điểm vượt điều kiện. Thích ứng chuẩn thay đổi cả kích thước cửa sổ.

35. **Tăng trọng số trung vị tại tâm có rủi ro gì?** Giúp bảo vệ chi tiết nhỏ nhưng cũng giữ lại xung khi chính tâm hỏng.

## Tính tách được

36. **Hạng một có ý nghĩa gì với nhân lọc?** Mọi hàng là bội của một vector. Nhân viết được thành tích ngoài hai vector khác 0.

37. **Tại sao loại nhân toàn 0 khi tách SVD?** Hạng bằng 0, không có thành phần chính có ích. M4 quy định chỉ nhận hạng đúng bằng 1.

38. **Tách bằng phân rã giá trị kỳ dị thế nào?** Với giá trị kỳ dị duy nhất s, nhân vector trái và phải tương ứng với căn s để có hai thừa số.

39. **Có thể lấy một thành phần của nhân hạng lớn hơn không?** Đó là xấp xỉ hạng một. Phải đo sai số riêng, không dùng để chứng minh tương đương.

40. **Lọc tách giảm số phép tính ra sao?** Mỗi điểm từ K² tích xuống 2K tích. Với K bằng 15, tỷ lệ lý thuyết là 225/30.

41. **Vì sao tốc độ thực không bằng tỷ lệ phép nhân?** Còn chi phí bộ nhớ, ảnh trung gian, gọi hàm, bộ đệm và thuật toán thư viện.

42. **Vì sao không làm tròn sau lượt ngang?** Sai số lượng tử trở thành đầu vào lượt dọc, làm mất tương đương với phép hai chiều.

43. **Vì sao có phép tách chậm hơn?** Trên cửa sổ nhỏ, lượt ghi và đọc trung gian có thể lớn hơn số tích tiết kiệm.

44. **Làm sao đo tốc độ công bằng?** Cùng ảnh, kiểu dữ liệu, nhân, biên và công cụ thực hiện. Đảo thứ tự hai phép, so trung vị nhiều lượt.

45. **Sai số lớn nhất và sai số trung bình bổ sung nhau thế nào?** Cực đại bắt lỗi cục bộ ở biên, trung bình cho biết sai lệch có lan rộng hay không.

## Lọc bảo toàn biên

46. **Lọc song phương dựa trên hai khoảng cách nào?** Khoảng cách vị trí và chênh mức hoặc màu so với tâm. Tích hai trọng số rồi chuẩn hóa lại từng cửa sổ.

47. **Sigma màu nhỏ có bất lợi gì?** Nếu tâm là xung, láng giềng hợp lệ quá khác tâm nên gần như không góp trọng số.

48. **Vì sao song phương vẫn làm phẳng kết cấu?** Các dao động tự nhiên nhỏ hơn ngưỡng màu vẫn được trộn dù nằm trên mô có ích.

49. **Miền hỗ trợ của song phương đối chiếu OpenCV có dạng gì?** Một đĩa tròn có bán kính bằng nửa cạnh lấy phần nguyên. Bốn góc của ô vuông có thể bị bỏ.

50. **Vì sao phải so cả bản số thực và bản 8 bit?** Bản số thực giúp kiểm công thức trọng số. Bản 8 bit còn chịu ảnh hưởng làm tròn và từng đường tối ưu.

51. **Ảnh dẫn quyết định điều gì ở bộ lọc có hướng dẫn?** Cấu trúc ảnh dẫn chi phối hệ số tuyến tính cục bộ. Biên không liên quan có thể truyền sang kết quả.

52. **Hệ số a trong mô hình dẫn được tính thế nào?** Lấy hiệp phương sai giữa ảnh dẫn và đầu vào chia phương sai dẫn cộng ε.

53. **Epsilon cần đổi thế nào khi đổi thang ảnh?** Nếu chia cường độ cho 255, chia ε cho 255² để giữ tỷ lệ với phương sai.

54. **Tại sao trung bình tiếp hệ số a và b?** Một điểm thuộc nhiều cửa sổ chồng nhau. Trung bình hệ số gộp dự đoán của các cửa sổ đó.

55. **Bộ lọc trung bình phi cục bộ so sánh gì?** So các mảng nhỏ trong vùng tìm kiếm, tăng trọng số cho mảng có cấu trúc tương tự.

56. **Tham số h quá lớn gây gì?** Các mảng khác nhau được gán trọng số gần nhau, dễ mất chi tiết và trộn mẫu lặp sai.

57. **Wiener cục bộ dùng phương sai ra sao?** Co độ lệch so với trung bình về 0 khi phương sai quan sát gần phương sai nhiễu. Sai ước lượng nhiễu dẫn đến co quá mức.

## Phân tích nhiễu

58. **Vì sao năng lượng cao tần không đủ để kết luận nhiễu?** Gân, mép và vết nhỏ cũng tạo thay đổi nhanh. Cần so vùng trơn, điểm cực trị và dấu hiệu M1.

59. **MAD là gì?** Trung vị của độ lệch tuyệt đối so với trung vị. Ít bị một số cực trị kéo lệch.

60. **Số 0,6745 đến từ đâu?** Xấp xỉ phân vị 75% của chuẩn tắc, cũng là trung vị trị tuyệt đối của biến chuẩn tắc.

61. **Vì sao dùng ba hệ số DCT ở góc cao của ô 8×8?** Chúng phản ánh dao động ngắn bước trên cả hai trục. Nén JPEG có thể triệt các hệ số này nên ước lượng bị thấp.

62. **Vì sao đo Haar bổ sung?** Haar chéo tính trực tiếp trên nhóm bốn điểm, dễ kiểm tay và nhạy với loại chi tiết khác cơ sở cosin.

63. **Đánh giá vùng ít kết cấu thế nào?** Chọn phần tư số ô có độ lệch chuẩn thấp nhất sau gộp các ô 2×2. Vùng này vẫn có thể chứa nhiễu và nền.

64. **Tại sao sai số sigma so với mức thêm không phải sai số nhiễu tổng?** Ảnh trước biến đổi đã có nhiễu và nén. Cắt mức và xử lý phi tuyến cũng làm thay phân bố.

65. **Xung ngẫu nhiên khó hơn muối tiêu ở đâu?** Nó có thể nhận giá trị gần mô lá, không nhất thiết bằng 0 hay 255.

66. **Làm sao hạn chế nhầm điểm phản xạ với xung?** Kiểm tra chênh với trung vị và biến thiên gần điểm đó. Vùng phản xạ nhỏ vẫn cần rà soát.

67. **Tại sao nhiễu hỗn hợp phải kiểm tra hai dấu hiệu?** Sau giảm nhiễu nền vẫn có thể còn xung. M4 kiểm cả mức dao động lẫn tỷ lệ điểm cực trị.

68. **Bộ chọn lấy nhãn lớp ở đâu?** Không nhận nhãn lớp làm đặc trưng. Nhãn chỉ phục vụ lấy mẫu đại diện và thống kê.

## Điều phối và phục hồi

69. **Khi nào giữ nguyên dù có tín hiệu nhiễu?** Khi có yêu cầu rà soát, mặt nạ thiếu tin cậy, nghi mờ hoặc ứng viên không đạt điều kiện an toàn.

70. **Alpha thay đổi theo không gian giúp gì?** Giảm mức pha gần biên và vùng nhạy cảm. Chuyển mềm bằng khoảng cách giảm nguy cơ đường nối giả.

71. **Tại sao bảo vệ vùng tối không tuyệt đối khi xử lý xung?** Điểm đen cũng có thể là xung tiêu. Nhánh chuyển mạch có ngoại lệ tại điểm bị phát hiện, cần kiểm trực quan.

72. **Vì sao dịch đều RGB giữ được hiệu kênh?** Cộng cùng một số vào từng kênh làm số cộng triệt tiêu khi trừ. Phải chặn dịch trước khi cộng.

73. **Giữ hiệu kênh có bảo đảm Δab bằng 0 không?** Không. Phép chuyển sang Lab phi tuyến nên sắc độ đo được có thể thay đổi theo độ sáng.

74. **Tại sao đánh giá cả biên ứng viên và biên lá?** Đường bao có thể còn rõ trong khi đốm bên trong mất chi tiết. Hai phép đo phản ánh các rủi ro khác nhau.

75. **Tại sao phải có ảnh không thêm nhiễu?** Để kiểm tra xử lý thừa. Không thể coi toàn bộ ảnh đối chứng hoàn hảo.

76. **PSNR được tính theo công thức nào?** 10 log₁₀(255²/MSE) cho ảnh 8 bit. Khi MSE bằng 0, kết quả là dương vô hạn.

77. **Vì sao tách ca không thêm nhiễu khỏi PSNR trung bình?** Giữ nguyên có MSE bằng 0, đưa vô hạn vào trung bình sẽ che các trường hợp còn lại.

78. **SSIM bổ sung điều gì cho PSNR?** SSIM xét độ sáng, tương phản và cấu trúc cục bộ. PSNR chỉ phụ thuộc tổng sai số bình phương.

79. **Vì sao báo cáo MAE bên cạnh MSE?** MSE phạt sai lệch lớn mạnh hơn nên vài điểm xung có thể đảo thứ tự phương pháp.

80. **Tập xác thực khác tập giữ riêng thế nào?** Tập xác thực được dùng chọn cấu hình. Tập giữ riêng chỉ mở sau khóa để đo kết quả cuối.

81. **Tại sao lấy mẫu lại theo nguồn?** Các biến thể cùng lá tương quan. Lấy từng biến thể làm quan sát độc lập dễ thu hẹp khoảng tin cậy giả tạo.

82. **Giới hạn lựa chọn lý tưởng dùng được trong ứng dụng không?** Không. Muốn biết phương án có sai số nhỏ nhất phải có ảnh trước suy giảm, vốn không có khi sử dụng.

83. **Tại sao phải đo cả tỷ lệ suy giảm?** Một số ít trường hợp phục hồi rất tốt có thể nâng trung bình trong khi nhiều ảnh khác bị hỏng.

84. **Nghiên cứu loại bỏ thành phần trả lời gì?** Cho biết tác động khi thêm hoặc bỏ một ràng buộc trên cùng đầu vào. Phải xem các thay đổi đồng thời trước khi quy nguyên nhân.

## Khớp mẫu

85. **Cosine của hai vector giống nhau khác 0 bằng bao nhiêu?** Bằng 1 vì tích vô hướng bằng tích hai chuẩn.

86. **Cosine với vector 0 có ý nghĩa gì?** Không xác định về toán học. M4 trả 0 và không công nhận cửa sổ hằng là một phát hiện đáng tin.

87. **Cosine bất biến với phép biến đổi nào?** Nhân một vector với số dương khi chưa cắt mức. Cộng một hằng số có thể thay đổi góc.

88. **Tại sao Cosine cao trên nền sáng?** Thành phần trung bình lớn làm hai vector cùng hướng dù chi tiết khác nhau. Trừ trung bình giúp kiểm tra cấu trúc.

89. **Tương quan chuẩn hóa và Pearson khác nhau thế nào?** Tương quan tích chuẩn hóa không trừ trung bình trùng Cosine. Pearson chuẩn hóa sau khi trừ trung bình từng vector.

90. **SSD khác SAD ở đâu?** SSD cộng bình phương sai lệch, SAD cộng trị tuyệt đối. Cả hai tìm cực tiểu.

91. **Kích thước bản đồ khớp là gì?** Ảnh H×W và mẫu h×w cho bản đồ (H−h+1)×(W−w+1) nếu chỉ xét vị trí hợp lệ.

92. **Tọa độ x và y có phải tâm mẫu không?** Không. x là cột trái, y là hàng trên, góc phải dưới loại trừ bằng (x+w,y+h).

93. **Vì sao cần nhiều tỷ lệ?** Một mẫu thu nhỏ có thể khớp kém dù nội dung tương tự. Quét nhiều kích thước tăng chi phí và số cơ hội khớp nhầm.

94. **NMS có tác dụng gì?** Giữ hộp điểm cao rồi loại hộp chồng lấn quá ngưỡng. Không tự cải thiện điểm hộp đầu tiên.

95. **Khi nào trả no_match?** Khi không có vị trí hợp lệ đủ điểm hoặc không thể tin mặt nạ. Kiểm tra thêm sự có mặt của mẫu đầu vào.

96. **Tại sao sai số tâm 0 vẫn có thể đi kèm tỷ lệ phát hiện thấp?** Khoảng cách chỉ đo ở ca tìm được. Ca bỏ sót vẫn nằm trong mẫu số tỷ lệ phát hiện và có IoU bằng 0.

97. **IoU hộp có phải IoU bệnh không?** Không. Nó đo giao trên hợp giữa hộp chèn và hộp dự đoán của mẫu giả lập.

98. **Tại sao không chọn mẫu từ ảnh giữ riêng?** Nội dung mẫu sẽ tiết lộ đặc trưng của ảnh dùng để đánh giá, làm sai phép thử.

## Bàn giao

99. **Vì sao M4 không xác nhận nhiễu tuần hoàn?** M4 chưa phân tích cấu trúc phổ. Trường này để trống khi chưa có bằng chứng và chỉ chuyển đề nghị kiểm tra.

100. **M4 bàn giao gì cho M5?** Ma trận xám, RGB, đường dẫn mặt nạ, hồ sơ chất lượng, tham số, chỉ báo nhiễu còn lại, biên và trạng thái rà soát theo từng mã.


## Quyết định và giới hạn M4 2.0

101. **Vì sao V1 chỉ sửa hai ảnh?** Hai ảnh vượt ngưỡng xung ngẫu nhiên và qua các rào cũ. Việc giữ các ảnh khác không xác nhận tất cả đều sạch.

102. **Hai ảnh có phát sinh cờ do đổi RGB sang LAB không?** Điểm thay khớp trung vị trên RGB. LAB chỉ phục vụ phép đo màu ở nhánh này.

103. **Vì sao tỷ số kết cấu bù gần 1 dù có thay đổi?** Vị trí nghi xung ở hai vế đã được gán cùng giá trị. Cần đo thêm toàn vùng.

104. **Cờ M1 mới có chứng minh bộ lọc sinh nhiễu không?** Chỉ chứng minh chỉ báo vượt ngưỡng. DCT tăng trong khi Haar giảm nên chưa rõ nguyên nhân vật lý.

105. **Cách loại trừ sai khác chế độ M1?** Chạy lại cả trước và sau trong từng chế độ trên cùng mặt nạ, đối chiếu điểm và ngưỡng.

106. **Vì sao hai mã đã giữ nguyên vẫn phải hậu kiểm?** Mâu thuẫn chưa có người xác nhận. Việc quay lại ảnh M3 chỉ loại bỏ thay đổi đang tranh cãi.

107. **Cờ nào có quyền phủ quyết?** Cờ điều phối mới hoặc yêu cầu rà soát mới. Các cờ đo thô được ghi riêng để giải thích.

108. **Nếu một cờ biến mất nhưng có cờ khác xuất hiện thì sao?** So hai tập tên cờ, vì so tổng số sẽ bỏ qua sự thay thế.

109. **Tại sao thử DCT trên ô phẳng?** Giảm đóng góp của gân và ranh giới có cấu trúc vào độ lớn hệ số chi tiết.

110. **Tại sao ô phẳng nhất vẫn có sai số?** Ô có thể còn kết cấu, lượng tử hóa và nhiễu sẵn có. Đối chứng có ước lượng trung bình 0,318.

111. **Khi nào đồng thuận đa thang làm giảm độ nhạy?** Lấy giá trị nhỏ nhất khiến một chỉ báo thấp có thể chặn cả nhóm, nhất là sau làm mờ.

112. **Vì sao Gaussian mạnh dễ bị nhầm với xung?** Nhiều điểm bị chặn về 0 hoặc 255 và có sai khác lớn với lân cận.

113. **Vì sao kiểm tra cả cụm cực trị trước khi thay?** Giữa một mảng trắng có thể trùng trung vị. Chỉ xét phần dư sẽ tách bốn góc thành các điểm rời.

114. **Vì sao đồng thuận ba kênh chưa đủ để nhận diện xung?** Vùng phản sáng tự nhiên cũng có ba kênh gần bằng nhau. Cần xét hình học và láng giềng.

115. **Tại sao không cho đầu dò nhẹ mới tự quyết định lọc?** Nó nhận đúng nhóm nhẹ nhưng bỏ sót nhiều ca mạnh và có thể kích hoạt nhầm nhánh xung.

116. **Khi nào phủ quyết cả ứng viên quá bảo thủ?** Một điểm không chắc có thể chặn hàng trăm điểm sửa hữu ích trên ảnh xung dày.

117. **Tại sao bốn ca xấu không phải bốn ảnh nguồn?** Cùng mã d6326147af4401e3 được biến đổi theo ba mức Gaussian và một mức xung.

118. **Tại sao tính khoảng tin cậy theo nguồn?** Các biến thể chia sẻ kết cấu. Lấy lại từng nguồn giữ phụ thuộc giữa những biến thể đó.

119. **Giới hạn lý tưởng có thay đổi khi thêm ứng viên không?** Cực đại trên tập lớn hơn không giảm nếu mọi ứng viên cũ vẫn có mặt và được chấm giống nhau.

120. **Vì sao khoảng cách lý tưởng tăng khi thêm rào an toàn?** Ứng viên ít sai số có thể vi phạm tiêu chí màu hoặc cờ M1. Giữ nguyên làm tăng phần lợi ích bị bỏ lỡ.

121. **Tại sao PSNR tăng có thể đi kèm mất đốm nhỏ?** Sai số bình phương trung bình toàn khung có thể giảm mạnh ở nền dù chi tiết nhỏ trên lá mất đi.

122. **Vì sao không đưa kết quả chạy lại vào bảng kiểm chứng độc lập?** Quyết định dùng nhánh dự phòng đã dựa vào kết quả của chính các nguồn ấy.

123. **Vì sao dịch sáng chung hạn chế lệch màu?** Cùng mức cộng giữ các hiệu kênh nếu không vượt miền. M4 giới hạn theo kênh sát biên nhất.

124. **Tại sao ảnh giống hệt có thể sai khác sau chuyển màu hai lần?** Làm tròn ở mỗi phép đổi làm mất một phần độ phân giải của biểu diễn màu.

125. **Vì sao đa tỷ lệ không tự xử lý xoay?** Đổi kích thước giữ hướng bố trí các chi tiết, còn phép xoay thay hướng.

126. **Tại sao cần xoay cả mặt nạ mẫu?** Các góc đệm không có dữ liệu thật. Bỏ chúng khỏi tích vô hướng và cả hai chuẩn.

127. **Góc 270 độ so với −90 độ sai bao nhiêu?** Sai số vòng bằng 0 độ. Dùng hiệu ngắn nhất theo chu kỳ 360 độ.

128. **IoU bằng 1 có nghĩa là khớp đa giác bệnh không?** Chỉ có cửa sổ vuông khớp cửa sổ cài mẫu. Không có đa giác bệnh chuẩn.

129. **Vì sao hai đỉnh bằng nhau cần trạng thái riêng?** Điểm cao tại hai vị trí tách biệt không đủ xác định vị trí duy nhất.

130. **Vì sao năm mẫu làm tăng khớp giả?** Mỗi mẫu tạo thêm cơ hội trùng ngẫu nhiên. Cần đối chứng âm cho toàn bộ ngân hàng.

131. **Vì sao 720 lần định vị đúng vẫn chưa đủ bật xoay mặc định?** Các tư thế cùng lưới với bộ tìm và bốn nền không cài mẫu vẫn bị nhận nhầm.

132. **M5 nên làm gì khi chỉ có cờ nhiễu chưa chắc chắn?** Đọc hồ sơ trước và sau, giữ trạng thái rà soát và yêu cầu bằng chứng tuần hoàn trước khi cân nhắc biến đổi phổ.
