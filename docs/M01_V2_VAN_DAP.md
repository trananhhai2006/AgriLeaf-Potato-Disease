# M1 V2 · 55 câu vấn đáp

## Công thức và quy ước

1. **Mục tiêu của M1 V2 là gì?** Mô tả vấn đề chất lượng ảnh và gợi ý cách kiểm tra hoặc xử lý tiếp theo. Không kết luận loại bệnh.
2. **Vì sao giữ bốn cột V1?** Để so sánh từng ảnh với mốc đã nghiệm thu và tiếp tục dùng đúng các ngưỡng cũ khi đánh giá.
3. **Vì sao đổi kiểu trước khi trừ?** Phép trừ trên số nguyên không dấu có thể quay vòng khi kết quả âm.
4. **Tại sao chia cho 255?** Mức xám 8 bit có cực đại 255. Chuẩn hóa cho phép dùng chung quy ước của phiếu CSE456.
5. **Phương sai nào được dùng?** Phương sai tổng thể của tất cả điểm trong vùng, chia cho số điểm hợp lệ. Độ lệch chuẩn giữa các ảnh trong bảng thống kê lại dùng mẫu số n−1.
6. **RMS có độc lập với phương sai không?** Không. Trên cùng vùng và miền chuẩn, RMS là căn phương sai. Chỉ một đại lượng đi vào thành phần tương phản.
7. **Vì sao ảnh đồng nhất cần xử lý riêng?** Độ lệch chuẩn bằng 0. Phép tính số thực có thể cho sai số dương rất nhỏ nên phải kiểm tra trực tiếp cực tiểu và cực đại.
8. **Entropy cao có đồng nghĩa nhiều chi tiết hữu ích?** Nhiễu cũng trải rộng tần suất. Entropy không biết cấu trúc nào có ý nghĩa.
9. **Tại sao không dùng số 0 cho dữ liệu thiếu?** 0 có thể là giá trị đo thật. Ví dụ ảnh đều có độ nét 0, còn vùng không có điểm không cho phép đo.
10. **Điểm cuối hàng có độ lớn sai phân bằng 0 không?** Chỉ thành phần không còn điểm kế tiếp được đặt 0. Ở góc dưới phải cả hai thành phần đều bằng 0.

## Độ nét và nhiễu

11. **Tại sao dùng ba phép đo nét?** G mô tả sai phân bậc một, Laplacian đo biến thiên bậc hai, Tenengrad tổng hợp biên Sobel. Chúng nhạy khác nhau với cấu trúc và nhiễu.
12. **Nhân Laplacian bốn láng giềng có tổng bao nhiêu?** Bằng 0. Vì thế miền hằng không có đáp ứng.
13. **Khác biệt giữa tích chập và tương quan là gì?** Tích chập lật nhân theo cả hai trục. Với Sobel cần thống nhất dấu trước khi so từng điểm.
14. **Tại sao phản chiếu ở mép ảnh?** Để tránh đưa dải 0 nhân tạo vào khung. Bản NumPy và OpenCV phải dùng cùng quy ước.
15. **Tại sao T không có căn bậc hai?** Định nghĩa được chọn là trung bình tổng bình phương hai đạo hàm, tức năng lượng biên.
16. **Ảnh tối có thể bị coi là mờ vì sao?** Khi nhân cường độ với a trong khoảng 0–1, G giảm theo a ngay cả khi hình học biên giữ nguyên.
17. **Tại sao chia L và T cho phương sai?** Khi không cắt mức, chúng cùng tăng theo bình phương hệ số nhân cường độ.
18. **Khi nào chuẩn hóa tương phản thất bại?** Phương sai gần 0 làm tỷ số bất ổn. Cắt mức và nhiễu cũng phá vỡ mô hình biến đổi tuyến tính.
19. **Vì sao ảnh nhiễu có thể đạt điểm nét cao?** Nhiễu sinh sai phân lớn ở tần số cao. Trong phép thử hỗn hợp, ba chỉ số đều không còn giảm đều.
20. **MAD là gì?** Trung vị của độ lệch tuyệt đối so với trung vị, ít bị vài giá trị cực đoan chi phối.
21. **Vì sao chia MAD cho 0,67449?** Đây là phân vị 75% của chuẩn tắc, dùng để đưa MAD về đơn vị độ lệch chuẩn dưới giả định Gauss.
22. **Căn 20 xuất phát từ đâu?** Tổng bình phương hệ số của nhân Laplacian là 4² + 4 = 20. Độ lệch chuẩn nhiễu trắng đi qua nhân tăng theo căn 20.
23. **Hệ số Haar chéo phản ánh gì?** Hiệu chéo ở khối 2 × 2. Họa tiết nhỏ trên lá cũng có thể gây tín hiệu mạnh.
24. **Vùng ít biên có chắc là phẳng?** Không. Tứ phân vị năng lượng Sobel thấp nhất chỉ là lựa chọn tương đối trong từng ảnh.
25. **Vì sao cờ xung có thể báo nhầm?** Các điểm quá sáng, quá tối hoặc bị cắt do xử lý vẫn có thể khác trung vị lân cận.

## Không gian, ánh sáng và màu

26. **Vì sao đánh giá lá sau M2 không gây vòng lặp?** Lần đầu chỉ cần ảnh RGB. Mặt nạ đã có được truyền vào lần đo bổ sung, không kích hoạt chạy lại M2.
27. **Tại sao không nhân ảnh với mặt nạ rồi tính như ảnh thường?** Các điểm nền bằng 0 làm sai trung bình và tạo biên giả quanh lá.
28. **Tâm hợp lệ cho Sobel là gì?** Tâm có toàn bộ cửa sổ 3 × 3 thuộc lá, với mép khung được phản chiếu.
29. **Nếu mặt nạ trống thì sao?** Vẫn có hồ sơ toàn ảnh. Đo lá không khả dụng và cần rà soát nếu mặt nạ đã được cung cấp.
30. **Mặt nạ trắng toàn khung có đúng không?** Có thể lá lấp khung, nhưng không thể dựa vào mặt nạ đó để chứng minh nền đã được loại.
31. **Vì sao dùng 248 cặp tham khảo?** Chúng qua kiểm tra tên, hình học và tương quan bên trong ít nhất 0,90. Chọn lọc này hạn chế khả năng suy rộng.
32. **Ảnh tách nền có phải nhãn bệnh?** Không. Chỉ dùng làm tham khảo hình dạng lá.
33. **Độ nhạy mặt nạ đo gì?** Thay đổi tương đối lớn nhất của G trong lá sau co, giãn hoặc dịch hai điểm. Nó không đo đúng sai tuyệt đối.
34. **Cửa sổ càng nhỏ càng tốt?** Cửa sổ nhỏ cho vị trí chi tiết hơn nhưng ít điểm, ước lượng entropy kém ổn định và tăng số ô.
35. **Tại sao có ô trắng trên bản đồ?** Không đủ hỗ trợ hợp lệ. Màu trắng không biểu thị bão hòa.
36. **Phân biệt ảnh sáng với ảnh bị cắt mức thế nào?** So trung bình với tỷ lệ điểm đúng cực trị, tỷ lệ gần cực trị và cấu trúc lân cận.
37. **Tại sao trường sáng phải chuẩn hóa theo mặt nạ?** Nếu chỉ làm trơn ảnh nhân mặt nạ, vùng sát rìa bị kéo tối bởi nền 0.
38. **Vệt bệnh rộng có thể làm sai trường sáng không?** Có. Vùng màu tự nhiên biến đổi chậm cũng nằm trong miền tần số thấp.
39. **Tại sao không lấy trung bình số học của sắc độ?** Sắc độ là góc tuần hoàn. Trung bình góc 1° và 359° phải gần 0°.
40. **Vì sao không tự cân bằng trắng theo trung bình xám?** Phiến lá xanh chiếm ưu thế, nên trung bình kênh khác nhau có thể là đặc điểm thật.

## Thực nghiệm và phản biện

41. **Giả thuyết nào giải thích nhóm 103 ảnh mốc sương?** Kết cấu, tương phản, nền, nguồn chụp, nén và mất nét đều có thể góp phần. Dữ liệu quan sát không xác định được một nguyên nhân duy nhất.
42. **Vì sao ghép đối chứng cùng nhãn?** Để mô tả khác biệt trong cùng nhóm ảnh, tránh lấy chênh lệch giữa các nhóm làm bằng chứng về chất lượng.
43. **Kết quả ghép có loại hết nhiễu gây nhầm không?** Không. Diện tích trung bình gần nhau nhưng RMS vẫn khác. Việc chọn ca theo G cũng tạo chênh lệch ngay từ đầu.
44. **Vì sao vẫn có 103 ảnh mốc sương ở V2?** Phân bố đặc trưng khác theo nhóm. Chỉ 62 ảnh mốc sương trùng hai danh sách. Không cân bằng số cảnh báo bằng nhãn bệnh.
45. **Tại sao chia trước khi tạo biến thể?** Cùng một ảnh nguồn sinh các biến thể phụ thuộc nhau. Chia sau có thể để nội dung gần trùng xuất hiện ở hai phía.
46. **431 ảnh giữ riêng có là tập kiểm tra hoàn toàn mới không?** Không. Các ảnh đã được phân tích trong M1 và M2 trước đây.
47. **Dương và âm giả lập được định nghĩa thế nào?** Dương là ảnh đã nhận can thiệp đang xét. Âm là ảnh nhận can thiệp đơn khác. Không mặc định ảnh nguồn sạch.
48. **Vì sao báo cáo độ chính xác cân bằng?** Vì các nhóm dương và âm có số lượng khác nhau. Chỉ số này cho hai tỷ lệ nhận dạng đúng trọng số ngang nhau.
49. **Tại sao cần thêm độ chuẩn xác khi độ nhạy cao?** Ví dụ cờ xung phát hiện đủ 192 biến thể nhưng chỉ 29,81% lần bật cờ đúng loại can thiệp.
50. **Tại sao nghiên cứu loại bỏ không chỉ xem tổng cờ?** Thêm tín hiệu có thể phát hiện vấn đề mới hoặc gây báo nhầm. Cần xem cả độ nhạy, đặc hiệu và từng loại suy giảm.
51. **Điểm 90 có nghĩa 90% khả năng ảnh tốt không?** Không. Điểm thực nghiệm là phép tổng hợp mức lệch theo phân bố hiệu chuẩn.
52. **Nếu điểm cao nhưng có nguy cơ mất chi tiết thì sao?** Cờ nghiêm trọng vẫn dẫn đến rà soát. Điểm không được dùng để hủy cờ.
53. **Tại sao M5 không nhận ảnh nào?** Chưa có bằng chứng đủ về nhiễu tuần hoàn. Dấu khối JPEG không được coi là bằng chứng đó.
54. **Hệ thống có tự sửa ảnh không?** Không. Kế hoạch gồm lý do, thứ tự, điều kiện chấp nhận và phương án giữ nguyên. Chưa gọi M3–M7.
55. **Cần gì trước khi công bố chất lượng trên ảnh thật?** Nhãn độc lập, quy tắc xử lý ca không chắc chắn, đối chiếu giữa người chấm và báo cáo theo cách lấy mẫu. Nên có thêm tập ảnh từ nguồn chụp khác.
