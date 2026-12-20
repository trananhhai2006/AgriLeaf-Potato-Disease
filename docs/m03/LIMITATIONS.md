# Giới hạn và ca bất lợi

## Đối chứng V1 lưu tại outputs/research/m03/v1

- **Còn 518 ảnh cần rà soát**. Trong 483 ảnh từ M2 có 390 yêu cầu của API, 14 bất đồng lớn và 119 mất toàn bộ ứng viên cũ, gồm 39 ở hai lớp bệnh và 80 ở lớp khỏe. Có 95 mặt nạ thiếu tin cậy theo API. Con số 99 theo phép kiểm cũ là tiêu chí khác. Các nhóm giao nhau. Cùng danh sách có 1 cờ nhiễu, 0 muối tiêu, 0 mờ, 25 JPEG, 41 bão hòa, 21 chênh sáng, 31 tối, 68 sáng, 89 tương phản thấp, 100 ít thông tin và 6 màu theo cờ M1 đã lưu. Cờ âm không bảo đảm không có lỗi. Giữ nguyên toàn bộ danh sách và 35 ca cần kiểm thêm.
- **Sai lệch giữa chỉ báo**. Trên ảnh thay đổi, tỷ số năng lượng tần số cao đã lấy căn trung bình 1,032 và tỷ số độ lệch tuyệt đối trung vị 1,046. Ước lượng nhiễu DCT của M1 lại tăng 0,339 → 0,604, chỉ số chiếu sáng M1 0,309 → 0,311 và lượng tin giảm 7,182 → 7,134 bit. Phép tra mức có thể tạo bước nhảy và khoảng trống. Cần xem vùng trơn gốc trước khi đề xuất làm trơn.
- **Sai màu cục bộ**. `experiments.m03.colors` cố định điểm thuộc ứng viên trước xử lý, kiểm sau khi khóa. Trên HSV của OpenCV, tối dùng V ≤ 50, nâu dùng 50 < V ≤ 160, H ≤ 25 và S ≥ 35, vàng dùng V > 160, H từ 20 đến 35 và S ≥ 35. Đây là dải mô tả thô, không dùng để phân vùng hay chọn phương án. Δab bình quân theo điểm của nâu 0,197, vàng 0,225, tối 0,826. Có 23.178/117.599 điểm tối vượt mốc 50 sau dịch sáng. Sai khác cục bộ có thể lớn hơn trung bình toàn lá. Cần kiểm tra lại các đốm tối bằng ảnh màu gốc.
- **Giới hạn đối chứng**. Ở 12 ảnh giữ riêng, khớp toàn cường độ vượt giới hạn Δab trên 7 ảnh. Cân bằng toàn cường độ vượt giới hạn đổi biên trên cả 12. Đó là tín hiệu nguy cơ quầng hoặc méo sắc, chưa có xác nhận của người xem. Giảm tương phản ứng viên không xác nhận mất tổn thương. Mặt nạ có thể bao gồm gân, bóng, cuống hoặc bỏ sót mô bệnh. Mẫu đo phương sai cục bộ sát ranh giới có thể chứa cả ngoài vùng.
- **Tái lập và ngoại suy**. Một chuẩn từ cùng kho ảnh có thể thiên về đặc tính chụp của kho này. Các biến thể cùng nguồn có tương quan. Năm nguồn giữ riêng giả lập quá ít để suy rộng. Bóng cục bộ là trường hợp phục hồi bất lợi. Không xác nhận màu thực khi thiếu thẻ màu hoặc bằng chứng hiện trường.
- **Rà soát**. Tra `failure_cases.csv` theo mã rồi xem từng lý do, tên phép và `03_metrics.json`. Một ảnh có thể có nhiều dòng. `review_queue.csv` chỉ ghi ca chờ người xem. Các ảnh so sánh trong sổ hỗ trợ xem biên lá, vùng ứng viên, nền và bão hòa. Giữ nguyên khi không chứng minh được lợi ích. Chỉ đề xuất kiểm tra nhiễu ở M4. Chưa xác nhận bệnh hay mức độ tổn thương.

## Kết quả chưa đạt của thuật toán 2.0

| Dạng suy giảm | Giữ nguyên, dB | V1, dB | V2, dB |
|---|---:|---:|---:|
| Thiếu sáng |14,384|14,953|15,080|
| Thừa sáng |14,326|14,335|14,343|
| Tương phản thấp |22,888|22,831|22,796|
| Lũy thừa |17,249|17,497|17,791|
| Vùng sáng cục bộ |23,873|23,983|24,248|
| Bóng cục bộ |25,158|25,062|25,042|
| Sáng không đều |18,8310|18,7810|18,8315|
| Kèm nhiễu Gaussian |18,737|18,676|18,722|
| Kèm nhiễu xung |18,140|18,140|18,140|
| Kèm mờ |17,444|17,444|17,444|
| Kèm nén JPEG |18,245|18,245|18,229|

Mỗi dòng gồm 25 nguồn × 3 mức giữ riêng. Chênh lệch dưới 0,001 dB ở ánh sáng không đều không đủ để kết luận cải thiện thực tế. Dịch theo vùng khi chạy riêng đạt 25,600 dB với bóng và 19,114 dB với ánh sáng không đều nhưng có thể sai khi sắc tố thay đổi tự nhiên. Bộ chọn có thể ưu tiên khớp toàn cục khi vấn đề chỉ xuất hiện cục bộ. Ca `27fdaa4d3faccac2` bị bóng nhẹ, khớp 0,50 làm PSNR giảm 32,018 → 26,853 dB. Đây là mức giảm lớn nhất V2, nghiêm trọng hơn mức giảm 4,030 dB tệ nhất V1. Không điều chỉnh lại theo ca này.

Trong 619 ảnh thật được đổi, có 597 ảnh chứa 157.340 điểm ứng viên ban đầu có V ≤ 50. Toàn bộ giữ nguyên RGB. Δab trung bình theo điểm là 0 ở dải tối, 0,158 ở dải nâu và 0,204 ở dải vàng. Có 28.356 điểm nâu và 12.238 điểm vàng ra ngoài dải mô tả cũ. Giữ màu tối bằng quy tắc cứng có thể giữ nguyên cả bóng đổ. Không có nhãn độc lập để phân biệt hai loại điểm này.

Trên đúng 538 ảnh cùng được hai bản thay đổi, Δab giảm 0,203 → 0,165 và Δab vùng ứng viên giảm 0,205 → 0,132. Chỉ báo nhiễu DCT sau hiệu chỉnh giảm 0,603 → 0,528 giữa hai bản nhưng tỷ số tần số cao tăng 1,032 → 1,069, MAD tăng 1,046 → 1,086 và tỷ lệ thành phần màu tại biên miền tăng 0,093% → 0,471%. Vì vậy, không xác nhận V2 giảm nhiễu hoặc bão hòa so với V1. Cần giữ đối chứng M2 khi đánh giá bước lọc kế tiếp.

Giữ nguyên 483 ca kế thừa và 35 ca cần kiểm tra M1 tại M3. Trong nhóm kế thừa, bảng bàn giao mới có 24 cờ chiếu sáng không đều từ M1 chạy ở chế độ nghiên cứu, khác 21 cờ từ hồ sơ đầu vào cũ. Trong 35 ca còn lại có 12 cờ chiếu sáng không đều. Ngoài hàng chờ, 19 ảnh bất định do không ứng viên nào đủ điều kiện cũng giữ nguyên. Không có quyết định gán nhãn thay người xem. Trạng thái kiểm chứng thực tế là **PENDING HUMAN REVIEW**.
