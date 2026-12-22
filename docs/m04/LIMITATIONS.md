# Giới hạn và trường hợp cần xem lại

## Phạm vi phát hành 2.0

Xác nhận kỹ thuật tách khỏi hiệu quả phục hồi. Bộ chọn mới có 56/750 ca suy giảm và đã bị loại khỏi quyết định xuất ảnh. Bản dự phòng giảm còn 4/750 nhưng bỏ lỡ 366 ca có ứng viên điểm cao hơn. Không hiệu chuẩn lại bằng các ca này. Bộ khớp xoay báo nhầm trên 4/30 nền thật và chỉ có một mẫu chính, vì vậy chỉ dùng nghiên cứu. Các hộp không chứng minh bệnh.

Rà soát đủ 520 ca trong `outputs/m04/review_queue.csv`. Hai ca lịch sử vẫn được giữ ngay cả khi quay về ảnh M3. Chưa có người xác nhận chất lượng hay tổn thương. **PENDING HUMAN REVIEW**.

## Giới hạn đã ghi ở V1

**Kiểm chứng ảnh thật đang chờ người đánh giá (PENDING HUMAN REVIEW).** Không có ảnh sạch chuẩn của từng lá hay nhãn tổn thương độc lập. Không suy ra hiệu quả phân loại bệnh từ PSNR, SSIM, kết cấu hay hộp mẫu.

## Hai ảnh có tín hiệu mâu thuẫn

Bộ chọn phát hiện điểm cô lập vượt nhẹ ngưỡng 1,68457% trên hai ảnh. Đã thay bằng trung vị RGB cạnh 3 ở đúng điểm nghi xung. Cả hai ảnh đều thuộc nhóm khỏe, nhãn chỉ đọc khi tổng hợp. Cờ nhiễu của M1 sau lọc xuất hiện ở cả hai. Cần xem ảnh trước và sau tại cùng tọa độ, ưu tiên gân lá và mép phản sáng.

| Mã ảnh | Tỷ lệ cô lập trước → sau | Điểm đổi / trong lá | ΔE76 | Δab | Biên mạnh | Kết cấu |
|---|---:|---:|---:|---:|---:|---:|
| `cb183430d7d4a9dc` | 1,6876 → 0,2151% | 1.106 / 722 | 0,550 | 0,054 | 0,9736 | 0,9408 |
| `bb8afc21170d60d4` | 1,6953 → 0,2045% | 1.111 / 739 | 0,637 | 0,059 | 0,9801 | 0,9407 |

Đo độc lập cả vị trí đã thay trong `changed_pixels.csv`. Không đổi điểm nào trong mặt nạ ứng viên. Chỉ báo độ lệch vùng phẳng ở từng ảnh giữ nguyên lần lượt 14,826 và 19,274. Vì bộ lọc giảm đúng chỉ báo dùng để kích hoạt nó, sự sụt giảm tỷ lệ cô lập chưa đủ chứng minh đó là nhiễu thật. Không có bằng chứng để tự động xác nhận hai ảnh này. Giữ nguyên các ngưỡng và bổ sung hai ảnh vào danh sách kiểm tra trước M5.

## Các giới hạn còn lại

- Nhóm giả lập loại ảnh có cờ rà soát và dùng mặt nạ đầu vào cố định. Tập giữ riêng chỉ có 25 nguồn khác nhau, thuộc cùng bộ PlantVillage. Cần kiểm chứng thêm trên thiết bị và nền mới.
- 11/600 ca giảm PSNR, trong đó 7 thuộc nhóm khỏe. Nhiễu Gaussian nhẹ có thể lẫn kết cấu. Sau nén JPEG hoặc mờ, tín hiệu nhiễu cao tần có thể biến mất dù sai số vẫn lớn.
- Vùng tối được giảm trộn trên nhánh liên tục. Nhánh thay xung có thể nhầm điểm tự nhiên và thay cả nền. Cần xem cả số liệu toàn vùng và ảnh phần dư.
- Mẫu chỉ có một hướng. Cả 25 ca xoay 90° đều trượt. Không tìm thấy vị trí hợp lệ trên một ảnh không có nghĩa lá khỏe.
- 518 ảnh kế thừa được giữ nguyên, gồm 95 mặt nạ không tin cậy. Trạng thái thiếu bằng chứng nhiễu khác với xác nhận không có nhiễu. M4 không giải quyết bóng đổ hoặc phục hồi vùng bão hòa.
- Đề cương Drive nêu phải kiểm tra ma trận nhỏ trong giáo trình. Không tìm thấy trang ví dụ giáo trình đi kèm. Đã dùng ma trận tự dựng với đáp số tính tay và tham chiếu thư viện. Việc khớp đúng từng ví dụ của giáo trình chưa xác minh.
