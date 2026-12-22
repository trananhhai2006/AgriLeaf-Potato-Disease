# Vấn đáp Module 5 · 100 câu

## Nền tảng và số phức

**1. Một điểm ảnh khác một hệ số Fourier thế nào?**

Điểm ảnh mô tả cường độ tại một vị trí. Một hệ số mô tả sóng trải trên toàn khung.

**2. Vì sao dùng số phức cho ảnh thực?**

Hai thành phần thực và ảo lưu phép chiếu lên cos và sin, nhờ đó giữ cả độ lớn lẫn pha.

**3. Độ lớn của 3+4j bằng bao nhiêu?**

Căn của 3²+4² bằng 5. Bình phương độ lớn là 25.

**4. Tại sao dùng atan2?**

Hàm xét dấu của cả phần thực và ảo để xác định góc phần tư, kể cả khi phần thực bằng 0.

**5. Pha tại hệ số 0 có nghĩa gì?**

Không có hướng xác định. Giá trị trả về của thư viện ở đó không dùng để suy ra vị trí.

**6. DC cho biết gì?**

Hệ số ở tần số 0 bằng tổng mức xám theo quy ước biến đổi thuận chưa chuẩn hóa. Chia cho số điểm được trung bình.

**7. Ảnh đen hoàn toàn có phổ ra sao?**

Mọi hệ số đều bằng 0. Khi hiển thị cần tránh chia cho cực đại bằng 0.

**8. Tần số thấp có phải vùng tối không?**

Không. Một nền trắng đều chỉ có DC. Tần số đo tốc độ thay đổi theo vị trí.

**9. Một sóng tần số 0,125 lặp sau bao nhiêu điểm?**

Chu kỳ bằng nghịch đảo tần số, ở đây là 8 điểm theo hướng biến thiên.

**10. Vì sao trục của đỉnh vuông góc sọc?**

Dọc theo sọc cường độ gần như không đổi. Sóng biến thiên mạnh theo pháp tuyến.

## Biến đổi và kiểm chứng

**11. DFT có làm mất thông tin không?**

Giữ toàn bộ hệ số phức với độ chính xác đủ thì phép biến đổi khả nghịch. Lượng tử hóa và xóa hệ số có thể làm mất thông tin.

**12. Vì sao hệ số đầu của [1,2,3,4] bằng 10?**

Khi u bằng 0, mọi số mũ phức bằng 1. Cộng bốn mẫu được 10.

**13. Hệ số ở u=2 của cùng dãy là gì?**

Trọng số [1,−1,1,−1] cho 1−2+3−4 = −2.

**14. Vì sao chiều ngược chia MN?**

Mỗi tổng cơ sở trực giao cho hệ số tỷ lệ bằng chiều dài trục. Hai chiều nhân hai hệ số đó.

**15. Có thể tính DFT cột trước hàng không?**

Được. Nhân ma trận cơ sở theo hai trục độc lập cho cùng kết quả trong sai số làm tròn.

**16. FFT có phải phép xấp xỉ DFT không?**

FFT là thuật toán tính cùng DFT bằng tái sử dụng tổng con. Khác biệt chủ yếu do thứ tự phép toán số thực.

**17. Cooley–Tukey cơ số hai tái sử dụng gì?**

Hai biến đổi con trên chỉ số chẵn và lẻ được dùng cho cả nửa dưới lẫn nửa trên của phổ.

**18. Vì sao mã cơ số hai từ chối chiều dài 6?**

Chia đôi một lần cho 3, không tiếp tục chia đều thành hai được. FFT thư viện có thể dùng cơ số khác.

**19. Thế nào là sai số tương đối trong phép đo M5?**

Lấy sai số tuyệt đối cực đại chia độ lớn cực đại phổ tham chiếu. Cần xử lý riêng khi phổ tham chiếu bằng 0.

**20. Vì sao kiểm tra Parseval?**

So năng lượng không gian với tổng công suất phổ chia MN giúp phát hiện nhầm hệ số chuẩn hóa.

## Dịch tâm và phổ

**21. Tại sao phải dịch tâm khi dạy lọc?**

Các tần số nhỏ nằm cạnh nhau quanh tâm, thuận tiện vẽ khoảng cách và đối chiếu hàm truyền.

**22. Có cần dịch tâm nếu dùng lưới chưa dịch không?**

Không, miễn phổ và hàm truyền có cùng quy ước. Trộn hai lưới sẽ lọc sai vị trí.

**23. Dịch hai lần có luôn hoàn nguyên không?**

Không. Trên chiều 5, hai lần dịch 2 cho tổng 4. Dịch ngược phải là −2.

**24. Khi nào nhân dấu xen kẽ tương đương dịch tâm?**

Khi nửa chiều dài mỗi trục là số nguyên, tức cả hai chiều chẵn.

**25. Vì sao ảnh thực có đỉnh liên hợp?**

Đổi dấu tần số liên hợp số mũ Fourier trong khi mẫu đầu vào vẫn thực.

**26. Điểm Nyquist tự liên hợp cần xử lý thế nào?**

Nếu cả hai tọa độ bằng chính đối của chúng theo môđun, không đếm hai lần. Bộ dò cặp không dùng điểm đơn đó.

**27. Công suất khác biên độ ở đâu?**

Công suất tỷ lệ bình phương biên độ, nên tăng biên độ gấp đôi làm công suất tăng bốn lần.

**28. Tại sao hiển thị log(1+A)?**

Nén khoảng động để quan sát đỉnh yếu cạnh DC mạnh và vẫn hữu hạn khi A=0.

**29. Phổ hướng có phân biệt hai đỉnh đối nhau không?**

M5 gộp góc theo 180 độ vì hai hướng đối xứng của một sóng thực mô tả cùng trục.

**30. Phổ bán kính có hạn chế gì?**

Cộng năng lượng trên vành làm mất hướng, nên hai họ sọc vuông góc có thể cho cùng đồ thị.

## Tái tạo và lấy mẫu

**31. Ảnh dịch vòng có cùng phổ độ lớn không?**

Có. Dịch vòng nhân mỗi hệ số với một số phức môđun 1. Pha thay đổi theo độ dịch.

**32. Hoán đổi pha giữa hai lá để làm gì?**

Quan sát vai trò của quan hệ vị trí trong hình dạng, không dùng ảnh lai để đo phục hồi.

**33. Vì sao không thể tái tạo từ spectrum.png?**

Ảnh đó mất pha, nén lôgarit và làm tròn 8 bit nên không còn phổ phức ban đầu.

**34. Có nên lấy trị tuyệt đối sau phép ngược?**

Không. Trị tuyệt đối đổi phần âm thành dương và che mất vi phạm đối xứng.

**35. Phần ảo rất nhỏ có phải lỗi thuật toán?**

Có thể chỉ do dấu phẩy động. So với ngưỡng theo biên độ phần thực trước khi bỏ.

**36. Tần số Nyquist theo một trục là bao nhiêu?**

Ở bước lấy mẫu một điểm, giới hạn là 0,5 chu kỳ trên mỗi điểm.

**37. Gập phổ ảnh hưởng nhận diện sọc thế nào?**

Tần số vượt giới hạn có thể hiện thành tần số thấp khác. Không suy ra duy nhất sóng ban đầu từ ảnh lấy mẫu.

**38. Vì sao bán kính góc ảnh phổ có thể lớn hơn 0,5?**

Bán kính kết hợp hai thành phần vuông góc, tối đa gần √(0,5²+0,5²).

**39. Ô thứ 10 trên hai trục 100 và 200 điểm có cùng tần số không?**

Không. Chúng lần lượt ứng với 0,1 và 0,05 chu kỳ trên điểm.

**40. Thêm điểm đệm có sinh chi tiết thật không?**

Không. Nó thay điều kiện biên và mật độ lấy mẫu phổ của tín hiệu mở rộng.

## Hàm truyền

**41. Tích G=HF nghĩa là phép toán nào?**

Nhân từng cặp hệ số cùng vị trí. Đây không phải tích ma trận hay tích vô hướng.

**42. Ideal xử lý đúng tại D₀ ra sao?**

M5 dùng dấu ≤ cho thông thấp nên hệ số tại biên bằng 1, thông cao tương ứng bằng 0.

**43. D₀ càng nhỏ thì thông thấp làm gì?**

Càng ít thành phần ngoài tâm truyền qua, ảnh thường mượt hơn nhưng dễ mất cấu trúc mảnh.

**44. Gauss tại D₀ có truyền một nửa biên độ không?**

Không. Theo công thức đã chọn hệ số là exp(−1/2), xấp xỉ 0,607.

**45. Bậc Butterworth thay đổi điều gì?**

Tăng bậc làm dốc hơn chuyển tiếp hai bên D₀, vẫn giữ giá trị 0,5 tại D₀.

**46. Vì sao từ chối bậc bằng 0?**

Với lũy thừa 0, công thức cho một hệ số hằng thay vì chuyển tiếp theo bán kính.

**47. Vì sao kiểm tra LPF cộng HPF?**

Hai mặt nạ bù phải cộng thành 1. Tổng hai đáp ứng có dấu phải tái tạo đầu vào.

**48. Ảnh thông cao thuần có trung bình thế nào?**

Trung bình gần 0 trên toàn miền biến đổi khi DC bằng 0. Cắt đệm có thể thay trung bình.

**49. Nhấn cao tần khác thông cao thuần ra sao?**

Dùng a+bH cao giữ thành phần nền theo hệ số a. Với a=1, DC đi qua nguyên vẹn.

**50. Thông thấp Gauss liên hệ M4 như thế nào?**

Trong giới hạn liên tục, σ không gian bằng 1/(2πD₀). Nhân hữu hạn và lấy mẫu tạo chênh lệch thực tế.

## Dao động và điều kiện biên

**51. Ringing là hiện tượng gì?**

Các dải vượt và hụt cường độ quanh bước nhảy, thường do đáp ứng xung có thùy đổi dấu.

**52. Vì sao Ideal dễ gây gợn?**

Mép cắt đột ngột trong phổ cho đáp ứng không gian dao động kéo dài hai phía.

**53. Vì sao phải đo trước chặn miền?**

Giới hạn vào 0–255 có thể làm giá trị −10 và 266 biến thành 0 và 255, che cả hai phía gợn.

**54. Bước 0→255 cho cực trị −7 và 268 có biên độ bao nhiêu?**

Hụt 7, vượt 13. Theo cực đại hai phía, biên độ bằng 13 mức.

**55. Độ rộng gợn có giống độ rộng chuyển tiếp không?**

Không. Một đại lượng đếm mẫu ngoài khoảng chuẩn, đại lượng kia đếm mẫu trong vùng 10–90%.

**56. Một ảnh xung giúp kiểm tra gì?**

Một điểm đơn cho thấy trực tiếp dạng đáp ứng xung, dấu các thùy và độ lan không gian.

**57. Tích chập vòng tạo bất thường ở đâu?**

Vùng sát một mép có thể ảnh hưởng mép đối diện vì DFT xem khung lặp tuần hoàn.

**58. Đệm đối xứng khác phản chiếu thế nào?**

Đệm đối xứng lặp lại điểm biên trong phần phản xạ. Phản chiếu thông thường bắt đầu từ điểm kề biên.

**59. Đệm 0 có luôn trung tính không?**

Không. Nếu mép ảnh đang sáng thì nối với 0 tạo thêm một đường biên mạnh.

**60. Tại sao không dùng cửa sổ Hann để xuất ảnh cuối?**

Trọng số tiến về 0 ở biên khiến mất độ sáng và làm phục hồi vùng mép thiếu ổn định.

## Phát hiện nhiễu tuần hoàn

**61. Một cặp đỉnh mạnh đã đủ kết luận có nhiễu chưa?**

Chưa. Họa tiết lặp hoặc kết cấu định hướng có thể cho cặp đỉnh tương tự.

**62. Trừ trung bình trước nhân Hann có ích gì?**

Giảm ảnh hưởng nền DC mạnh bị trải rộng theo phổ cửa sổ lên vùng lân cận.

**63. Tại sao loại vùng gần tâm?**

Biến thiên chiếu sáng và hình dáng lá thường mạnh ở đó. Đổi lại M5 bỏ sót sóng chu kỳ dài.

**64. Độ nổi bật cục bộ được tính từ đâu?**

So lôgarit biên độ đỉnh với nền vành 15×15 bỏ khối 5×5 quanh tâm.

**65. Vì sao dùng trung vị và MAD?**

Một vài đỉnh lân cận có thể kéo trung bình và độ lệch chuẩn lên cao. Trung vị bền hơn trước ngoại lệ.

**66. Tại sao đặt sàn cho độ phân tán?**

Khi nền phổ gần hằng, chia cho số rất nhỏ dễ biến dao động số học thành điểm bất thường lớn.

**67. Nội suy đỉnh có lợi khi nào?**

Khi tần số không khớp lưới. Ba giá trị gần cực đại cho ước lượng vị trí phân số dưới giả thuyết đỉnh trơn.

**68. Độ đồng pha gần 1 cho biết gì?**

Các tổng phức cục bộ cùng hướng nên độ lớn tổng gần bằng tổng các độ lớn. Đây là bằng chứng lặp.

**69. Độ phủ thấp gợi ý điều gì?**

Một phần ảnh đóng góp rất ít so với trung bình. Đỉnh có thể do họa tiết giới hạn theo vị trí.

**70. Vì sao sóng trôi định vị kém?**

Tần số tức thời thay đổi, một tâm cố định chỉ đại diện một phần dải năng lượng.

## Chặn đỉnh và bảo vệ màu

**71. Chặn đỉnh khác chặn dải thế nào?**

Chặn đỉnh tác động lân cận một số tọa độ. Chặn dải loại cả vành, kể cả hướng không có nhiễu.

**72. Tại sao phải xử lý cả tâm đối xứng?**

Chỉ sửa một phía phá liên hợp và phép ngược có thể cho phần ảo lớn.

**73. Khoảng cách vòng dùng khi nào?**

Khi đỉnh gần Nyquist. Hai ô gần hai mép của trục phổ thực tế có thể là láng giềng.

**74. Bán kính quá nhỏ có hậu quả gì?**

Năng lượng rò ra ô lân cận còn lại, tạo sọc dư dù chính tâm bị triệt.

**75. Bán kính quá lớn gây hại gì?**

Xóa cả hệ số thuộc đường biên hoặc kết cấu tự nhiên cạnh sóng nhiễu.

**76. Tại sao α=0 cho đối chứng tốt?**

Công thức trộn trả đầu vào, giúp kiểm tra mọi sai khác phát sinh riêng do đổi màu và lượng tử hóa.

**77. Tại sao giới hạn dịch sáng chung bằng min và max RGB?**

Để không kênh nào vượt miền. Các chênh lệch giữa kênh được bảo toàn trong phép cộng chung.

**78. Chênh lệch kênh RGB giữ nguyên có bảo đảm Lab bất biến không?**

Không. Phép đổi sang Lab phi tuyến, độ sáng thay đổi có thể kéo theo a và b.

**79. Nhiễu chỉ ở kênh đỏ có khó cho M5 không?**

Có. Dịch cả ba kênh không triệt riêng sai lệch đỏ. Đối chứng lọc độc lập hiệu quả hơn trong ca này.

**80. Vì sao không cắt ảnh theo mặt nạ nhị phân trước FFT?**

Bước nhảy nhân tạo ở mép mặt nạ trải năng lượng ra phổ và có thể tạo đỉnh không mong muốn.

## An toàn và đánh giá

**81. M5 khác M4 về phạm vi tác động ra sao?**

M4 dựa vào lân cận không gian. M5 thay đổi hệ số sóng có thể ảnh hưởng toàn bộ ảnh.

**82. Vì sao bỏ qua biến đổi khi mặt nạ rỗng?**

Không có vùng lá đáng tin để kiểm tra mất kết cấu và màu. Tiếp tục đo phổ rồi chuyển rà soát.

**83. Đánh giá biên mạnh thế nào?**

Chọn điểm trên lá từ phân vị 90 của độ lớn đạo hàm ban đầu và so mức trung bình tại cùng tọa độ.

**84. Tại sao theo dõi cả biên yếu?**

Chi tiết nhỏ có thể mờ đi dù đường bao lá vẫn rõ, nên chỉ đo biên mạnh dễ bỏ qua tác hại.

**85. Tại sao không coi giảm kết cấu là bằng chứng mất bệnh?**

Nhiễu cũng đóng góp vào độ lệch chuẩn cục bộ. Phải đối chiếu tham chiếu và kiểm tra trực quan.

**86. M1 phải cùng chế độ trước và sau vì sao?**

Thay chế độ có thể đổi tập phép đo. Cờ mới khi đó không quy được cho bộ lọc.

**87. Một cờ M1 mới có chứng minh lọc sai không?**

Không chắc chắn. Chính sách thận trọng từ chối ứng viên đó và giữ lý do để xem lại.

**88. Chấp nhận sai trong thử nghiệm được định nghĩa thế nào?**

Một lần áp dụng bộ lọc làm tăng MSE so với giữ ảnh suy giảm, trên cùng ảnh nguồn tham chiếu.

**89. Vì sao đo từ chối sai bên cạnh chấp nhận sai?**

Một chính sách luôn giữ nguyên tránh mọi ca gây hại nhưng cũng bỏ mọi phương án có lợi.

**90. Khi nào dừng thử α nhỏ hơn?**

Nếu mức mạnh nhất còn không giảm đủ năng lượng đỉnh, mức yếu hơn ít có cơ hội đạt yêu cầu.

## Kiểm chứng và bàn giao

**91. Vì sao chia theo ảnh trước khi thêm nhiễu?**

Các biến thể chia sẻ cấu trúc lá. Phân ngẫu nhiên theo biến thể có thể đưa cùng lá vào cả hai tập.

**92. Vì sao loại cặp gần trùng dù SHA khác nhau?**

Nén lại hoặc chỉnh sáng làm thay đổi mã băm mà nội dung vẫn gần như giống hệt.

**93. Tại sao lấy mẫu lại theo nguồn?**

Hai mươi lăm cảnh của một ảnh có sai số phụ thuộc nhau. Lấy lại cả nhóm giữ được quan hệ này.

**94. Nếu MSE bằng 0 thì báo PSNR thế nào?**

Báo dương vô hạn. Tách đối chứng khỏi trung bình phục hồi để không che các trường hợp có sai số.

**95. SSIM bổ sung gì cho MAE?**

SSIM xét tương quan cấu trúc, độ sáng và tương phản cục bộ. MAE chỉ lấy trung bình độ lệch tuyệt đối.

**96. Độ chính xác dương và độ bao phủ khác nhau ở mẫu số nào?**

Precision chia số đúng dương cho mọi dự đoán dương. Recall chia cho mọi ca dương theo thiết kế.

**97. Khoảng cách đến phương án lý tưởng được tính ra sao?**

Lấy PSNR tốt nhất trong các nhánh của cùng cảnh trừ PSNR chính sách rồi trung bình trên nhóm.

**98. Tại sao không chọn lại Butterworth sau khi xem điểm cuối?**

Dùng tập giữ riêng để chọn sẽ làm mất tính độc lập của phép đánh giá. Cần thí nghiệm mới để đổi chính sách.

**99. Giữ nguyên cả 2.152 ảnh thật nghĩa là gì?**

Không ảnh nào đủ điều kiện biến đổi theo quy tắc đã khóa. Điều đó không xác nhận mọi ảnh đều sạch.

**100. M6 cần kiểm tra gì trước khi làm nét?**

Xem cờ hậu kiểm, mờ, nhiễu dư, đỉnh chưa giải quyết, gợn, thay đổi biên và kết cấu cùng đường dẫn mặt nạ.
