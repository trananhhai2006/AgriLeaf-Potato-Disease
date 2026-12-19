# M1 V2.1 · 42 câu vấn đáp bổ sung

## Xung, hạt và kết cấu

1. **Tại sao V2 phát hiện đủ xung nhưng độ chuẩn xác chỉ 29,81%?** Có 192 lần đúng dương và 452 lần bật cờ trên can thiệp khác. Tỷ số là 192/644.
2. **Dùng cực trị làm điều kiện cần có thể bỏ sót gì?** Điểm xung đã qua nội suy hoặc nén có thể không còn bằng 0 hoặc 255.
3. **Tại sao trung vị 7 × 7 có thể kém 3 × 3?** Ô rộng dễ vượt đường bao lá, trộn nền và gân nên tâm không còn đại diện cho lân cận.
4. **Khi nào tăng cỡ cửa sổ ở phương án B?** Khi trung vị chưa nằm nghiêm ngặt giữa cực tiểu và cực đại. Dừng ở cỡ 7.
5. **Vì sao ngưỡng C có phần sàn 32?** MAD bằng 0 ở vùng phẳng. Phần sàn tránh coi mọi sai khác lượng tử nhỏ là xung.
6. **Nếu MAD cục bộ là 10 thì C đòi hỏi độ lệch bao nhiêu?** Lớn hơn khoảng 59,31 mức, vì bốn lần 10 chia 0,67449 lớn hơn 32.
7. **Tại sao giữ cụm xung trong phương án D?** Hai xung sát nhau tạo cùng thành phần liên thông. Loại mọi cụm sẽ làm mất các ca này.
8. **Tại sao chọn C dù E cũng đạt F1 hiệu chuẩn bằng 1?** C ít điều kiện, có phép kiểm tra trực tiếp trên ma trận nhỏ và không phụ thuộc mặt nạ.
9. **Điểm mạnh của dải cosin cao là gì?** Một số hệ số thường bị lượng tử hóa mạnh khi nén. Thêm nhiễu sau nén có thể làm chúng xuất hiện trở lại.
10. **Tại sao điều đó cũng là điểm yếu?** Đổi định dạng, mức nén hoặc thứ tự can thiệp làm thay đổi phân bố hệ số dù độ nhiễu cảm nhận tương tự.
11. **Vì sao ước lượng mức tăng cần hai ảnh?** Phải ước lượng phần đã tồn tại trước khi thêm nhiễu. Một ảnh sau xử lý không cho biết mức ban đầu.
12. **Tại sao trừ phương sai rồi lấy căn?** Với hai nguồn độc lập, hiệp phương sai bằng 0 và phương sai tổng bằng tổng hai phương sai.
13. **Sai số 1,36 có nghĩa gì?** Mức tăng ước lượng lệch tuyệt đối trung bình 1,36 mức xám trên các cặp Gaussian đơn mới. Không phải sai số cảm biến ngoài thực địa.

## Chiếu sáng và màu

14. **Vì sao làm trơn cả mặt nạ?** Mẫu số biểu diễn khối lượng điểm hợp lệ trong nhân. Chia tử cho mẫu để loại ảnh hưởng nền đen.
15. **Nếu mẫu số trường sáng bằng 0 thì sao?** Vị trí đó thiếu dữ liệu. Điền 0 sẽ tạo vùng tối giả.
16. **Tại sao dùng logarit trên trung vị ô?** Chuyển tích gần đúng thành tổng để phân tích xu thế theo không gian. Hằng số cộng giúp tránh logarit của 0.
17. **Tích vô hướng hai độ dốc có ý nghĩa gì?** Giá trị dương lớn cho thấy lá và nền cùng thay đổi độ sáng theo hướng tương tự. Đó chỉ là bằng chứng hỗ trợ.
18. **Một điểm sáng nhỏ lọt qua cơ chế nào?** Trung vị có thể loại đỉnh nhỏ, còn làm trơn làm giảm biên độ. Bộ mới chỉ phát hiện 18/144 ca điểm sáng.
19. **Tại sao bỏ ô không trọn lá trong phép đo xu thế bổ sung?** Để không nhầm thay đổi tỷ lệ nền mỗi ô với độ dốc chiếu sáng.
20. **Khi nào tỷ số màu kém ổn định?** Khi kênh ở mẫu rất nhỏ hoặc bị cắt ngưỡng. Cộng 1 giới hạn phép chia nhưng không phục hồi thông tin.
21. **Có thể dùng dấu nén lại để quyết định chụp lại không?** Không. Nó bật trên 2.041 ảnh gốc. Cần kiểm tra khối và chi tiết lá tại ảnh nguồn.

## Mờ và nhiều suy giảm

22. **Vì sao bù 24 lần phương sai cho Tenengrad?** Mỗi nhân Sobel có tổng bình phương hệ số 12. Năng lượng hai hướng cộng lại bằng 24 lần phương sai nhiễu trắng.
23. **Khi nào bù nhiễu quá mức?** Khi coi kết cấu cao tần là nhiễu hoặc khi nhiễu có tương quan. Hiệu có thể âm và bị chặn về 0.
24. **Tại sao đặt sàn một mức xám RMS?** Mẫu số gần 0 có thể phóng đại sai số số học. Đây là quy tắc ổn định, không xác nhận ảnh có đủ nét.
25. **Bề rộng tương đương khác độ rộng quang học ra sao?** Nó phụ thuộc cửa sổ, nhân Sobel và mức làm trơn. Muốn suy ra độ rộng quang học cần thêm mô hình và chuẩn đo.
26. **Tại sao lọc trung vị tạm không được xuất làm ảnh mới?** Lọc có thể xóa gân hoặc đốm nhỏ. Mục tiêu ở đây là thử độ nhạy của phép đo.
27. **Đảo thứ tự nhiễu và mờ có thay nhãn can thiệp không?** Không thay tập loại phép đã thêm, nhưng thay bằng chứng còn quan sát được.
28. **123/128 đo điều gì?** Tỷ lệ phát hiện lại dấu mờ trên đúng hai mức hỗn hợp mà V2 từng bỏ sót. Không phải độ chuẩn xác của mọi ảnh hỗn hợp.
29. **Vì sao phải xem cả sai dương của mờ hỗn hợp?** Một bộ dò luôn bật sẽ có độ nhạy 100%. Cần cả tổ hợp không chứa mờ để tính độ chuẩn xác.
30. **Không có cờ mờ ở ảnh nguồn cho phép kết luận gì?** Chỉ biết không ảnh nào vượt ngưỡng mới. Vẫn cần xem lại 111 ca bất đồng với E của V2.

## Hiệu chuẩn, kiểm chứng và tích hợp

31. **Vì sao loại cả 104 cặp ghép cũ khi chọn nguồn mới?** Tránh dùng lại ảnh đã được khảo sát chi tiết qua biến thể hoặc vai trò đối chứng.
32. **Dùng bốn nếp theo mã ảnh ngăn rò rỉ gì?** Ngăn cùng một ảnh xuất hiện dưới các biến thể khác nhau ở hai phía của một lượt hiệu chuẩn.
33. **Vì sao kiểm tra theo mã vẫn chưa đủ độc lập?** Hai tệp khác nhau có thể cùng lá, thiết bị hoặc bối cảnh. Muốn đánh giá khả năng chuyển nguồn cần dữ liệu chụp độc lập.
34. **Vì sao lấy mẫu lại theo nguồn?** Các biến thể từ cùng ảnh chia sẻ kết cấu. Lấy từng hàng độc lập thường đánh giá thấp độ bất định.
35. **Độ nhạy cao có thể đi kèm độ chuẩn xác thấp thế nào?** Hạ ngưỡng làm tăng số ca dương đúng và có thể tăng mạnh số sai dương. Phải xem cả mẫu số của hai tỷ lệ.
36. **Vì sao thêm đo chiếu sáng làm F1 tăng nhưng tỷ lệ sai nhãn cũng tăng?** F1 dương không tính đúng âm, còn tỷ lệ sai nhãn tính mọi phần tử. Thêm sai dương có thể lấn số sai âm vừa giảm.
37. **Tại sao F1 trung bình giảm ít nhưng vẫn phải cảnh báo nhánh thích ứng?** Trung bình trải trên chín nhãn. Có 81 nhãn nhiễu đúng của nghiên cứu bị nhánh nhanh bỏ qua.
38. **Chế độ nhanh trả thiếu có tốt hơn trả sai không?** Có. Mã gọi phân biệt chưa đo với đã đo dưới ngưỡng và có thể kích hoạt chế độ đầy đủ.
39. **Vì sao lưu bộ nhớ đệm trong từng ảnh?** Tránh tính lặp đạo hàm và tránh giữ mảng ảnh cũ sau khi chuyển nguồn.
40. **Vì sao hai luồng có thể chậm hơn?** Tranh chấp băng thông bộ nhớ, lịch thực thi và chi phí tạo tác vụ có thể lớn hơn thời gian tiết kiệm.
41. **Kiểm chứng hộp trắng bằng cách nào?** Thay số trên ma trận nhỏ, so sánh trung vị với SciPy và OpenCV, so sánh cơ sở cosin với biến đổi thư viện và kiểm tra khả năng tái tạo cờ qua API.
42. **M2 nên làm gì nếu Gamma tăng sáng nhưng làm lộ hạt?** Giữ ảnh gốc làm đối chứng, đánh giá nhiễu đầy đủ, kiểm tra gân, màu và bão hòa rồi từ chối ứng viên nếu chưa chứng minh được lợi ích.
