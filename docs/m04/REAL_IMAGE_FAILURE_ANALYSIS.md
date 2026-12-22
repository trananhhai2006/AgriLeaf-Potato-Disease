# Hai ảnh phát sinh cờ nhiễu trong M4 cũ

Ngày 22/12/2026. Đã đối chiếu ảnh gốc, hồ sơ M1, M2, M3, hai mặt nạ và kết quả M4 tại `87c25e9`. Mã `python -m experiments.m04.forensics` ghi bảng `forensics.csv`, hồ sơ và hai bảng ảnh dưới `outputs/research/m04/study/`. Mỗi bảng có ảnh đầu vào và đầu ra, sai khác, điểm thay, kết cấu, phần dư trung vị, độ lớn đạo hàm, phân bố mức xám và cửa sổ 48×48. Xem trực tiếp trong mục 10a của sổ M4.

| Đo cùng vị trí | cb183430d7d4a9dc | bb8afc21170d60d4 |
|---|---:|---:|
| Điểm đổi, trong lá, trong ứng viên | 1.106 / 722 / 0 | 1.111 / 739 / 0 |
| ΔE76 / Δab | 0,550 / 0,054 | 0,637 / 0,059 |
| Tỷ số biên / kết cấu toàn vùng | 0,974 / 0,941 | 0,980 / 0,941 |
| Chỉ báo DCT trước → sau | 0,437 → 6,947 | 0,421 → 7,665 |
| Tỷ lệ hệ số DCT bằng 0 | 0,731 → 0,319 | 0,727 → 0,314 |
| Chỉ báo Haar | 21,50 → 20,02 | 22,98 → 20,76 |
| Điểm F của M1 | −1,662 → 6,263 | −1,845 → 6,859 |

Ảnh gốc, RGB sau M2 và M3 trùng từng điểm. V1 nhận nhiều điểm cô lập trong vùng nhiều chi tiết. Tập điểm đổi trùng mặt nạ xung, giá trị thay trùng trung vị RGB 3×3. Không có điểm đổi nào có ba kênh đầu vào bằng nhau. Đường xử lý này không chuyển qua LAB hay YCrCb. Không có bằng chứng quy lỗi cho làm tròn trong phép đổi màu.

V1 thay các điểm nghi xung ở cả hai vế trước khi đo biên và kết cấu bù. Cách này giúp tránh coi loại nhiễu là mất chi tiết nhưng che được thay đổi ở chính các điểm đáng ngờ. Cả hai chế độ M1 đều vượt cùng ngưỡng 0,260903. Giả thuyết phù hợp là thay điểm rải rác làm thay đổi phân bố hệ số khối. Chỉ báo vùng phẳng và Haar giảm, nên không thể suy ra bộ lọc đã tạo nhiễu Gaussian vật lý. V1 chưa phủ quyết dựa vào chênh lệch cờ điều phối. Không có ảnh sạch độc lập để khẳng định nhiễu thực hay lỗi bộ dò.

Bản phát hành giữ nguyên hai ảnh, khóa cờ mâu thuẫn lịch sử và yêu cầu xem lại. Cả hai không đạt đồng thuận xung mới kể cả khi bỏ qua mã ảnh. Kiểm thử riêng ép xuất hiện cờ mới trên một ảnh khác để xác minh quyền phủ quyết không dựa vào hai mã này.
