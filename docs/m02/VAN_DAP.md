# 66 câu hỏi vấn đáp Module 2

1. **Phép điểm là gì?** Với tham số đã biết, mỗi mức ra chỉ phụ thuộc mức vào tại chính vị trí đó.
2. **Vì sao âm bản dùng 255?** Có 256 mức đánh số 0 đến 255. Chỉ số cuối là $L-1$.
3. **Vì sao âm bản hai lần khôi phục ảnh?** $255-(255-r)=r$ ở mọi mức nguyên 8 bit.
4. **Âm bản có tạo thêm thông tin không?** Nó chỉ hoán vị tần suất nên E không đổi.
5. **Vì sao cộng 1 khi lấy lôgarit?** Mức 0 khi đó cho $\ln1=0$.
6. **Hệ số c có tác dụng gì?** Đưa $\ln256$ về 255 để sử dụng toàn miền.
7. **Lôgarit làm mất chi tiết nào?** Các mức cao gần nhau có thể cùng làm tròn thành một giá trị.
8. **Gamma 0,5 có ý nghĩa gì?** Lấy căn bậc hai mức chuẩn hóa. Mức 0,25 thành 0,5.
9. **Tại sao không dùng Gamma bằng 0?** Điểm dương cùng thành 1 và $0^0$ không phù hợp quy ước bảo toàn đen.
10. **Gamma có chữa được cháy sáng không?** Các điểm đã cùng bằng 255 vẫn cùng bằng 255.
11. **Tại sao dùng trung vị khi chọn Gamma?** Để ảnh cực đoan ít chi phối mức đích.
12. **Khi nào từ chối đề xuất?** Khi lệch đích không giảm hoặc có loại cờ mới theo M1.
13. **Vì sao không chỉnh từng kênh màu?** Hàm phi tuyến làm thay đổi quan hệ giữa các kênh và sắc độ vết nâu.
14. **Tại sao chọn phân vị 2 và 98?** Đề cương quy định hai mốc này để thử bỏ hai đuôi cực trị.
15. **Nếu hai phân vị bằng nhau?** Giữ nguyên ảnh, tránh phép chia cho 0.
16. **Vì sao tỷ lệ điểm 0 có thể lớn hơn 2%?** Có nhiều điểm bằng cận dưới hoặc làm tròn về 0.
17. **Loại cắt nào phù hợp để đếm?** Loại 1 cho mặt nạ nhị phân không giữ điểm trắng ở ngoài khoảng.
18. **Cận A và B có được chọn không?** Có. Hai phép so sánh đều bao gồm dấu bằng.
19. **Bảng tra một kênh cần bao nhiêu bộ nhớ?** 256 byte dữ liệu nếu mỗi giá trị là một byte, chưa kể cấu trúc quản lý.
20. **Có dùng chung bảng kéo giãn cho mọi ảnh không?** Chỉ khi hai cận mức xám giống nhau.
21. **Tại sao âm bản có thể chậm khi tra bảng?** Phép trừ rất rẻ. Tạo và truy cập bảng có chi phí riêng.
22. **Vì sao đo nhiều lần?** Để thấy độ biến động do tải hệ thống và tránh phụ thuộc một lượt.
23. **Vì sao dùng lục trừ lam?** Lục thường nổi hơn lam trên lá, trong khi nền xám có hai kênh gần nhau.
24. **Otsu tối ưu gì?** Phương sai giữa hai lớp, không tối ưu độ đúng của vùng bệnh.
25. **Mở khác đóng ở điểm nào?** Mở co rồi giãn để bỏ chi tiết nhỏ. Đóng giãn rồi co để nối khe nhỏ.
26. **Giữ thành phần lớn nhất có rủi ro gì?** Bỏ phần lá tách rời hoặc giữ nền nếu nền tạo khối lớn hơn lá.
27. **Vì sao giao với lá lần thứ hai?** Phép đóng có thể mở rộng vùng đã lọc qua đường bao.
28. **Không thấy lá có phải tỷ lệ bệnh 0%?** Không. Mẫu số bằng 0 nên tỷ lệ không xác định.
29. **Tại sao ảnh khỏe có vùng nghi bệnh?** Cuống, mép khô và bóng có thể cùng màu với đốm nâu.
30. **Ảnh đã tách nền có xác minh đốm bệnh không?** Chỉ hỗ trợ đối chiếu hình dạng lá khi đã ghép khớp.
31. **Tại sao giữ ngưỡng M1?** Thay thước đo sau mỗi phép có thể che khuất sự tăng hoặc giảm cảnh báo.
32. **Làm sao tránh rò rỉ dữ liệu khi dùng ảnh màu về sau?** Chia theo lá hoặc phiên chụp trước, đặt mọi biến thể cùng một phía và chỉ học tham số trên tập huấn luyện của lần chia đó. Không dùng 431 ảnh đã xem như tập kiểm tra độc lập mới.
33. **Tại sao so màu với viền?** Nền phòng chụp thường chạm bốn cạnh. Trung vị ít chịu tác động của vài điểm lá lấn ra ngoài.
34. **Khi nào mô hình viền hỏng?** Khi lá chiếm phần lớn dải viền hoặc nền có nhiều màu, mẫu đại diện cho nền bị sai.
35. **Vì sao đo trên a và b?** Khoảng cách hai trục sắc ít bị biến thiên sáng tác động trực tiếp hơn khoảng cách ba trục. Nó vẫn chịu ảnh hưởng của cân bằng màu và nhiễu.
36. **Vì sao nội suy dưới ngưỡng Otsu?** Để thu nhận thêm điểm ở vành lá gần màu nền. Đánh đổi là nguy cơ thu cả nền.
37. **Khi nào thử lại G trừ B?** Chỉ khi đường bao đầu có cảnh báo, đường bao thay thế đủ gần và tự qua kiểm tra.
38. **Làm sao phát hiện đường bao nhạy với ngưỡng?** So diện tích hiệu đối xứng của mặt nạ ở hai mức lệch 2 đơn vị quanh ngưỡng.
39. **Tại sao dịch mặt nạ khi kiểm tra độ nét?** Để đo độ lệ thuộc của phép đo vào vài điểm biên, trong khi nội dung ảnh vẫn giữ nguyên.
40. **Độ nhạy thấp có bảo đảm đúng lá không?** Một mặt nạ sai nhưng ổn định cũng có thể qua kiểm tra. Cần nguồn tham khảo khác.
41. **IoU (giao trên hợp) có nhược điểm gì?** Một cuống hẹp có thể biến mất mà tỷ số toàn lá chỉ đổi ít.
42. **Dice (hệ số chồng lấn) liên hệ IoU thế nào?** Với hợp khác rỗng, Dice bằng hai lần IoU chia cho một cộng IoU.
43. **Vì sao kiểm tra biên hai chiều?** Một biên con có thể nằm trọn trên biên chuẩn nhưng bỏ sót phần còn lại.
44. **Vì sao dịch ảnh tham khảo hai điểm?** Nếu ảnh dịch khớp tốt hơn vị trí hiện tại, phải nghi ngờ căn chỉnh.
45. **K-means (phân cụm theo tâm) giảm đại lượng nào?** Tổng bình phương khoảng cách từ điểm đến tâm cụm được gán.
46. **Nếu một cụm rỗng thì sao?** Giữ tâm cũ để tránh chia cho 0. Số cụm có dữ liệu có thể nhỏ hơn K.
47. **Tại sao lấy mẫu khi tìm tâm?** Tiết kiệm công tính lặp. Điểm tổn thương hiếm có thể không vào mẫu nên phải so với chạy toàn bộ.
48. **Tại sao không chọn cụm tối nhất?** Bóng cũng tối, trong khi mô vàng có thể sáng.
49. **Vì sao mã hóa góc sắc bằng sin và cos?** Sắc ở hai phía mốc 0 độ gần nhau trên vòng tròn. Khoảng cách tuyến tính có thể cho kết quả ngược.
50. **Làm gì khi độ bão hòa gần 0?** Không tin góc sắc của điểm gần xám. Khi đo dịch góc, chỉ lấy điểm đủ bão hòa ở cả hai ảnh.
51. **Tại sao tách ΔL và Δab?** Làm sáng có chủ đích vẫn làm ΔE tăng dù sắc không đổi.
52. **Vì sao giữ Gamma 1 ngay cả khi đổi không gian màu?** Trả bản sao nguyên vẹn tránh sai số làm tròn do đổi đi đổi lại.
53. **Vì sao dùng cùng mặt nạ trước và sau?** Đổi tập điểm đo có thể làm độ sáng trung bình thay đổi dù ảnh không đổi.
54. **Tỷ số biên lớn hơn 1 có chứng minh ảnh rõ hơn?** Nhiễu và tương phản cũng làm độ dốc tăng. Phải xét thêm vùng trơn và cảnh báo M1.
55. **Khi nào bỏ đề xuất Gamma gần đích nhất?** Khi ảnh đổi ngược về RGB không còn đạt cả hai đích hoặc vi phạm điều kiện bảo toàn.
56. **Vì sao không dùng điểm tổng hợp M1?** Điểm chưa được kiểm chứng trên ảnh thật. Các điều kiện riêng cho phép biết lý do từ chối.
57. **Phương sai cục bộ có thể nhầm gì?** Gân, nhiễu và vùng giáp nền cũng có độ biến thiên lớn.
58. **Đo độ dài vùng nghi ngờ theo hướng nào?** Theo trục chính của mômen vùng để không phụ thuộc góc quay trong mặt phẳng.
59. **Làm sao bảo vệ đốm nhỏ?** Khôi phục hạt màu mạnh và kiểm tra cả tỷ lệ điểm hỗ trợ lẫn độ dày trước khi loại theo diện tích.
60. **Đường phân thủy dễ thất bại khi nào?** Quá nhiều hạt chia một vết thành nhiều phần, còn thiếu hạt làm mất vùng độc lập.
61. **Số ảnh khỏe có ứng viên cho biết gì?** Mức cảnh báo trên nhóm có nhãn ảnh khỏe. Không có đường bao chuẩn để tính lỗi từng điểm.
62. **Vì sao đo cả điểm mất và điểm thêm?** Hai vùng có diện tích bằng nhau vẫn có thể nằm ở hai nơi khác nhau.
63. **Tại sao so các nhánh trên cùng ảnh?** Tránh nhầm thay đổi do thành phần tập ảnh với tác động của bước được thêm hoặc bỏ.
64. **M3 nên đọc dữ liệu gì trước khi biến đổi?** Đọc trạng thái mặt nạ, cờ chất lượng, yêu cầu rà soát và tham số Gamma để tránh hiệu chỉnh hai lần.
65. **Vì sao người chú thích chỉ nhận mã ẩn?** Biết nhãn lớp hoặc thấy mặt nạ máy trước có thể định hướng cách vẽ của họ.
66. **Tại sao báo trung vị và phân vị 95 của thời gian?** Trung vị mô tả lần chạy điển hình, phân vị 95 chỉ ra độ trễ có thể gặp ở nhóm xử lý chậm.
