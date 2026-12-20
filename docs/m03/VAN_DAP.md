# 78 câu vấn đáp Module 3

## Mức xám và tích lũy

1. **Biểu đồ mức xám trả lời câu hỏi gì?** Mỗi mức xuất hiện bao nhiêu lần trong miền được chọn. Không xác định được vị trí đốm.

2. **Vì sao hai ảnh rất khác nhau có thể có cùng biểu đồ?** Hoán vị vị trí điểm giữ nguyên mọi tần số, kể cả khi phá hỏng đường gân.

3. **Ảnh 3 bit có những mức nào?** Ba vị trí nhị phân cho tám mã từ 000 đến 111, tương ứng 0 đến 7.

4. **Phân biệt số mức và mức lớn nhất thế nào?** Với L mã bắt đầu từ 0, mức cuối là L−1. Nhân với L có thể tạo chỉ số ngoài bảng.

5. **N trong biểu đồ vùng lá là gì?** Số điểm mặt nạ lá nhận giá trị đúng. Không dùng số điểm của cả khung.

6. **Vì sao không tô nền đen trước khi đếm?** Thao tác này cộng nền vào mức 0 và làm lệch cả xác suất tích lũy vùng tối.

7. **Một ô trống có xác suất 0 ở mọi mức không?** Không có phân bố xác suất vì mẫu số bằng 0. Trả tần số 0 và phân bố trống.

8. **Tại sao chuẩn hóa trước khi so hai lá?** Chia cho số điểm giúp so hình dạng phân bố giữa hai lá có diện tích khác nhau.

9. **Kiểm tra nhanh hàm phân phối tích lũy bằng cách nào?** Kiểm tính không giảm, phần tử cuối bằng 1 và sai phân từng bước bằng xác suất tương ứng.

10. **Vì sao đếm bằng số nguyên rộng?** Ảnh 256×256 đồng nhất có 65.536 điểm cùng mức, vượt giá trị tối đa của số nguyên không dấu 16 bit.

## Cân bằng và tính tay

11. **Trong ví dụ 4×4, mức 3 có xác suất bao nhiêu?** Có 3 điểm trong 16 nên xác suất bằng 0,1875.

12. **Vì sao hàm tích lũy ở mức 2 vẫn là 6/16?** Không có điểm mức 2, hai mức 0 và 1 đóng góp mỗi mức 3 điểm.

13. **Mức 3 chuyển thành gì theo công thức trực tiếp?** Tích lũy bằng 9/16. Nhân 7 được 3,9375, làm tròn thành 4.

14. **Vì sao mức 0 được chuyển thành 1?** Giá trị 7×3/16 bằng 1,3125. Công thức trực tiếp giữ đóng góp của nhóm đầu.

15. **Trừ giá trị tích lũy dương đầu tiên có lợi gì?** Đưa mức thấp nhất có mặt về 0 và trải phần còn lại đến 7 hoặc 255.

16. **Tính lại mức 3 với quy ước trừ tối thiểu thế nào?** Lấy 7×(9−3)/(16−3) bằng 42/13, làm tròn thành 3.

17. **Phóng bảng 4×4 bằng lặp bốn bản có đổi ánh xạ không?** Tần số và tổng cùng tăng bốn lần nên mọi xác suất và ánh xạ giữ nguyên.

18. **Vì sao biểu đồ sau cân bằng chưa phẳng?** Mức rời rạc cùng đầu vào đi cùng đầu ra, còn nhiều mức có thể nhập lại một mức.

19. **Ảnh đồng nhất xử lý ra sao?** Công thức trực tiếp cho mức tối đa. Khi trừ tối thiểu, mẫu số bằng 0 nên giữ nguyên. Nhánh vận hành bỏ biến đổi điểm khi chỉ có một mức.

20. **Vì sao thư viện đôi khi lệch một mức?** Làm tròn nửa lên, làm tròn tới số chẵn và độ chính xác dấu phẩy động khác nhau tại điểm sát nửa.

## Khớp và chuẩn tham chiếu

21. **Khớp phân bố khác cân bằng ở đích nào?** Khớp lấy phân bố đã chọn, còn cân bằng nhắm tới phân bố gần đều.

22. **Nghịch đảo trái thực hiện thế nào?** Tìm mức đầu tiên có khối lượng với tích lũy đích ít nhất bằng tích lũy nguồn.

23. **Nếu F bằng 0,6 và G tại 20, 60 lần lượt bằng 0,4 và 0,8 thì sao?** Nếu không có mức dương ở giữa, nghịch đảo trái chọn 60, nội suy tuyến tính cho 40.

24. **Vì sao ánh xạ khớp không giảm?** Tích lũy nguồn không giảm và vị trí đầu tiên thỏa ngưỡng đích không thể lùi khi ngưỡng tăng.

25. **Làm sao tránh sai số tích lũy ở phần tử cuối?** Chia mỗi dãy tích lũy cho phần tử cuối trước khi tìm chỉ số.

26. **Bảng tra giúp giảm việc gì?** Chỉ giải bài toán ánh xạ cho 256 mức rồi dùng từng điểm làm chỉ số.

27. **Vì sao một ảnh không cảnh báo chưa đủ làm chuẩn?** Bộ dò có thể bỏ sót mờ, nhiễu và sai màu. Cần thêm độ ổn định mặt nạ và tính điển hình.

28. **Vì sao chọn từ hiệu chuẩn?** Chọn trên ảnh giữ riêng làm kết quả phụ thuộc dữ liệu đánh giá cuối.

29. **Vì sao chuẩn có thể chứa vùng nâu?** Tiêu chí hướng tới độ sáng và độ ổn định. Màu bệnh không phải điều kiện loại ảnh.

30. **Trung vị từng mức có luôn tổng bằng 1 không?** Không. Cần kiểm tổng dương và chia lại trước khi tích lũy.

31. **Trung bình cắt ngọn xử lý ngoại lai thế nào?** Sắp 11 xác suất tại từng mức, bỏ hai đầu mỗi phía và chuẩn hóa lại trung bình của bảy giá trị giữa.

32. **Khoảng cách nào có đơn vị mức xám?** Wasserstein một chiều cộng sai khác tuyệt đối giữa hai đường tích lũy nhân bước một mức.

33. **Giao hai phân bố bằng 1 khi nào?** Hai phân bố chuẩn hóa trùng nhau ở mọi mức.

34. **Khoảng cách Hellinger bằng bao nhiêu khi hai miền rời nhau?** Bằng 1 vì tổng căn tích xác suất bằng 0.

35. **Vì sao đo thêm sai lệch tích lũy cực đại?** Một đoạn lệch mạnh có thể quan trọng dù tổng sai khác dàn trên nhiều mức tương đương.

## Cửa sổ và giới hạn tương phản

36. **Cửa sổ trượt tính giá trị nào tại tâm?** Đếm tỷ lệ điểm hợp lệ không lớn hơn tâm, nhân 255 và làm tròn.

37. **Vì sao dùng cạnh lẻ?** Có một vị trí trung tâm rõ ràng và hai phía có cùng bán kính.

38. **Tại sao phản chiếu ở mép?** Tránh chèn dải tối nhân tạo do đệm 0. Dữ liệu phản chiếu vẫn có thể lặp cấu trúc.

39. **Nếu có 5 trong 9 điểm không vượt tâm thì kết quả là gì?** 255×5/9 bằng 141,67, làm tròn thành 142.

40. **Tại sao không lưu biểu đồ đầy đủ ở mọi tâm?** Chỉ cần một giá trị tích lũy tại tâm, lưu 256 bộ đếm cho từng điểm tốn nhiều bộ nhớ.

41. **Một cửa sổ nhỏ dễ khuếch đại nhiễu thế nào?** Sai khác một mức có thể đổi hạng của phần lớn mẫu nếu vùng gần đồng nhất.

42. **AHE là gì?** Cân bằng thích ứng xây dựng bảng theo từng vùng để cùng mức xám có thể nhận kết quả khác nhau theo vị trí.

43. **CLAHE bổ sung bước nào?** Cắt các đỉnh tần số và phân phối phần dư trước khi lập bảng tích lũy.

44. **Lưới 8×8 trên ảnh 256×256 tạo ô bao nhiêu điểm?** Mỗi ô 32×32, tổng 1.024 điểm khi dùng toàn khung.

45. **Giới hạn OpenCV bằng 2 ứng với bao nhiêu lượt đếm trong ô đó?** Lấy phần nguyên của 2×1.024/256 được 8 trước phân phối lại.

46. **Nếu giới hạn quy đổi nhỏ hơn một thì sao?** Nhánh có giới hạn lấy ít nhất một lượt để không xóa hết tần số ban đầu.

47. **Cắt dãy [9,0,2,1] ở 3 rồi rải dư thế nào?** Còn [3,0,2,1] và dư 6. Cộng đều 1 rồi cộng tiếp ở mức 0 và 2, thu [5,1,4,2].

48. **Vì sao đỉnh cuối có thể cao hơn giới hạn?** Giới hạn áp trước khi rải dư. Bảo toàn số mẫu đòi hỏi đưa phần dư về các mức.

49. **Nội suy song tuyến tính pha trộn cái gì?** Bốn giá trị tra ứng với cùng mức gốc từ bốn ô lân cận, theo hai trọng số khoảng cách.

50. **Nếu điểm nằm chính giữa bốn tâm thì sao?** Bốn trọng số đều bằng một phần tư. Với 20, 40, 60, 80 thu 50.

51. **Xử lý ô không có điểm lá thế nào?** Dùng bảng đồng nhất cho ô đó để không suy ra độ sáng lá từ nền.

52. **Vì sao không chuyển trực tiếp giới hạn từ scikit-image sang OpenCV?** Thang chuẩn hóa giới hạn và cách mô tả kích thước vùng khác nhau.

## Màu, nhiễu và cấu trúc

53. **Tính bảng trong lá có bắt buộc chỉ đổi điểm trong lá không?** Không. Có thể áp bảng cho toàn khung hoặc pha theo khoảng cách tới mép.

54. **Vì sao chuyển mềm ở vành lá?** Bước nhảy điều chỉnh giữa hai phía mặt nạ có thể tạo đường bao giả.

55. **Tại sao không dùng mặt nạ ứng viên làm chuẩn bệnh?** Đây là suy đoán từ M2, có thể lẫn gân, bóng hoặc bỏ sót tổn thương.

56. **Vùng so sánh cạnh ứng viên được tạo thế nào?** Giãn bằng ô 9×9, giao với lá rồi bỏ chính ứng viên.

57. **Khi nào không báo tỷ số tương phản trên nhiễu?** Khi ứng viên hoặc vành trống. Không dùng 0 vì 0 có ý nghĩa hai trung bình bằng nhau.

58. **Tại sao không tăng tối đa tỷ số đó?** Có thể làm nổi bật một vùng bị xác định sai và làm hỏng phần lá còn lại.

59. **Vì sao cân bằng riêng từng kênh dễ đổi sắc?** Ba bảng khác nhau có thể thay đổi thứ tự và hiệu giữa các kênh.

60. **Giới hạn dịch chung của RGB (20,90,240) là gì?** Được giảm tối đa 20 hoặc tăng tối đa 15 để không kênh nào vượt thang.

61. **Giữ hiệu ba kênh có giữ độ bão hòa HSV không?** Chưa chắc. Mẫu số là kênh lớn nhất có thể đổi khi cả ba cùng dịch.

62. **ΔE76 khác Δab ở đâu?** ΔE76 gồm cả thay đổi độ sáng L*, Δab chỉ đo hai trục màu cảm nhận.

63. **Tại sao bỏ sắc độ khi gần xám?** Với độ bão hòa thấp, sai khác rất nhỏ của kênh có thể làm góc sắc biến động lớn.

64. **Vì sao cố định tập điểm trơn?** Chọn lại sau xử lý có thể loại các điểm vừa bị khuếch đại và làm số liệu thiên lệch.

65. **Tần số cao tăng có luôn là nhiễu không?** Gân và ranh giới tổn thương cũng có tần số cao. Cần xem vùng trơn, màu và biên riêng.

66. **Khi hai thước đo nhiễu trái chiều phải làm gì?** Ghi cả hai, kiểm tra theo vùng, chuyển ca đáng ngờ sang rà soát trước khi lọc.

## Thực nghiệm và tích hợp

67. **Vì sao bắt buộc đối chứng giữ nguyên?** Để đo mức lợi ích thực so với đầu vào đã được M2 hiệu chỉnh.

68. **Khi nào ảnh hậu kiểm được tự động tăng cường?** Không có trường hợp nào trong lô này. Toàn bộ 483 ảnh giữ nguyên và chờ rà soát.

69. **Vì sao có 518 ảnh chờ dù M2 bàn giao 483?** M1 phát hiện thêm 35 trường hợp cần kiểm khi đánh giá lại.

70. **Vì sao 379 ảnh bị bác ứng viên mà chỉ 97 ảnh giữ do không đạt?** Một ảnh có thể bị bác một phương án nhưng vẫn nhận phương án khác.

71. **Làm sao tránh rò rỉ biến thể?** Gán tập cho nguồn trước rồi giữ mọi dạng màu, xám, tách nền và suy giảm cùng tập.

72. **Khi nào PSNR vô hạn?** Khi sai số bình phương trung bình bằng 0, tức hai ma trận trùng khớp.

73. **SSIM bổ sung điều gì cho sai số bình phương?** Nó so sánh cấu trúc, độ sáng và tương phản cục bộ thay vì chỉ độ lớn sai số điểm.

74. **Có thể kết luận chính sách phục hồi tốt hơn từ 307 xuống 250 cảnh báo không?** Không. Trên giả lập giữ riêng, PSNR tự động 19,227 dB vẫn thấp hơn 19,285 dB khi giữ nguyên.

75. **Vì sao không chuyển sang khớp bắt buộc sau khi thấy bảng cuối?** Thay quy tắc theo tập giữ riêng gây thiên lệch và có thể bỏ qua kiểm tra màu từng ca.

76. **Đo lại M2 trên ảnh mới chứng minh điều gì?** Chỉ đo độ nhạy của thuật toán trước thay đổi sáng. Cần nhãn riêng để xác minh phân vùng.

77. **M4 lấy đúng hình học từ đâu?** Đọc ma trận xám và RGB trong thư mục M3, tra đường dẫn mặt nạ M2 cùng mã từ bảng bàn giao.

78. **Tại sao không lọc luôn khi có cờ muối tiêu?** M3 chỉ chuyển khuyến nghị. So lọc trung vị với giữ nguyên và kiểm tra chi tiết nhỏ thuộc phạm vi M4.
