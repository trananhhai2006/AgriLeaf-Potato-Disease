# Giới hạn và trường hợp thất bại

**Real-world Validation (kiểm chứng thực tế) · PENDING HUMAN REVIEW**. Không có nhãn tổn thương độc lập. Ảnh lá sau M4 là tham chiếu trước suy giảm nhân tạo. Hình thức nhiễu tổng hợp hữu hạn, tập xác thực thiếu lá khỏe, tập giữ riêng chỉ có ba nguồn khỏe. Không suy ra độ chính xác ngoài đồng. Không tái chọn cấu hình từ phân tích này.

- Bỏ sót 40/40 sóng (4,2) ô gần DC do bán kính 4,47 ô nhỏ hơn vùng bảo vệ. Thêm bốn ca sọc ngang biên độ 5 không vượt mọi điều kiện. Sóng trôi bị định vị lệch vì năng lượng trải rộng.
- Cả 40 ca tuần hoàn kèm mờ được phát hiện và giữ nguyên. Trong 47 cơ hội giảm MSE bị bỏ lỡ, 40 do chặn sớm, 4 do kiểm tra an toàn có cờ M1 mới và 3 do thiếu bằng chứng phổ. Các cơ hội tính trên mọi nhánh gồm cả M4 và thông thấp.
- Ca `a22f7825b315ec0e` chỉ thêm Gauss σ=25. Đỉnh giả vượt điều kiện với z=3,157, đồng pha 0,984, phủ 0,522. MSE tăng 602,795→602,905 dù năng lượng tại đỉnh giảm 97,2%. Một chỉ số phổ riêng không xác minh được phục hồi.
- Ca `be8bcade493693f8` gần Nyquist có chênh lệch lớn nhất so với phương án lý tưởng, 24,952 dB. M5 đạt 32,062 dB so với 57,014 dB ở nhánh tốt nhất. Ca `b0c4bcf947142344` có chiếu sáng không đều chỉ đạt 15,335 dB, ngay cả nhánh tốt nhất cũng chỉ đạt 15,339. Khử sọc không khắc phục được trường sáng.
- Trên 560 ca tuần hoàn, chọn hồi cứu từng ca theo MSE nhỏ nhất đạt 38,615 dB, giới hạn khi yêu cầu sai số tỷ lệ biên lá ≤0,15 hoặc giữ nguyên là 38,307 dB. Chênh lệch với giới hạn không ràng buộc là **4,243 dB**, chưa đạt mục tiêu ≤0,5 dB. Giới hạn phụ thuộc 18 nhánh đã đo. Không cấp ảnh tham chiếu cho bộ điều phối.
- Trên ảnh thật `3fd5eead8732883e`, tâm đo được (0,01563, −0,06341), biên độ 4,251, đồng pha 0,906 và phủ 0,496. Ảnh đã thuộc nhóm hậu kiểm. Cần so vùng nền, gân và từng phần lá trước khi kết luận. 592 ảnh khác có đỉnh thô chưa đủ bằng chứng.
- Nhiễu chỉ ở một kênh có thể bị bỏ sót hoặc còn màu sau dịch sáng chung. Không biến thể nào xác nhận ý nghĩa bệnh học của màu hoặc kết cấu. Chi tiết nằm ở `synthetic_failures.csv`, `oracle_analysis.csv` và `failure_cases.csv`.
