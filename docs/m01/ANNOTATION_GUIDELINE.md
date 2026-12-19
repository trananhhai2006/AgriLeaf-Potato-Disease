# M1 · Hướng dẫn rà soát độc lập

**Trạng thái bàn giao — PENDING HUMAN REVIEW (chờ người đánh giá).** Có 260 ảnh và 0 phiếu đã chấm. Mục tiêu là xác định ảnh có đủ thông tin để quan sát lá hay không. Không chẩn đoán bệnh trong phiếu này.

## Chuẩn bị phiên chấm

1. Người điều phối giữ riêng `outputs/research/m01/v2/manual_review_manifest.csv`, tệp nối mã ảnh với đường dẫn và tập dữ liệu. Không mở bảng dự đoán, thư mục bệnh, báo cáo so sánh hoặc mặt nạ trước khi chấm.
2. Mở nhân Python `agrileaf` riêng từ gốc dự án. Chạy `from experiments.m01.review_widget import show` rồi `show()`. [Công cụ](../../experiments/m01/review_widget.py) chỉ đọc bản mẫu, tạo bản làm việc `outputs/m01/assessment/manual_quality_labels.csv` nếu chưa có và tiếp tục trên bản đó. Phiếu hiển thị mã ẩn danh, ảnh màu gốc 256 × 256 và bản phóng hai lần theo điểm gần nhất. Bản phóng giúp định vị điểm ảnh, không bổ sung chi tiết.
3. Dùng cùng màn hình và ánh sáng phòng. Tắt bộ lọc màu, tăng nét và tự điều chỉnh độ sáng. Quan sát toàn ảnh trước rồi kiểm tra phiến lá, gân, vùng chuyển tiếp, vùng tối và điểm phản sáng. Đánh giá ở kích thước gốc trước khi kết luận.
4. Chấm bảy trường riêng biệt. Chọn **Có vấn đề** khi có dấu hiệu thấy được làm giảm khả năng quan sát, **Không có vấn đề** khi đủ căn cứ cho thấy đặc tính này vẫn dùng được, **Không chắc chắn** nếu khó tách ảnh hưởng của lá, nền và kỹ thuật chụp. Ô trống nghĩa là chưa chấm.
5. Nhập mã người chấm thay cho họ tên, chọn độ tin cậy Thấp, Vừa hoặc Cao. Ghi vị trí và dấu hiệu, chẳng hạn “góc trên trái mất ranh giới giữa gân và phiến”. Tránh dữ liệu nhận dạng cá nhân. Bấm **Lưu phiếu này** trước khi đổi ảnh. Đổi ảnh không tự lưu.

| Trường | Dấu hiệu để quyết định | Cần tránh |
|---|---|---|
| `blur_label` | Nhiều đường biên đáng lẽ rõ bị loang hoặc kéo đuôi, gân khó phân biệt | Lá ít gân hoặc nền trơn riêng lẻ |
| `noise_label` | Hạt hoặc xung cô lập che lấp vùng tương đối phẳng | Xem mọi đốm bệnh hay khối nén là nhiễu cảm biến |
| `exposure_label` | Lá quá sáng hoặc quá tối để đọc chi tiết, ghi hướng trong ghi chú | Dựa vào độ sáng nền |
| `contrast_label` | Các vùng gần nhau trên lá khó phân biệt dù sáng đủ | Phán đoán theo độ rực của màu |
| `illumination_label` | Vệt sáng, bóng hoặc chênh sáng rộng cản trở quan sát | Nhầm thay đổi sắc tố tự nhiên với bóng đổ |
| `clipping_label` | Mảng sáng hoặc tối bệt, nghi mất chi tiết cần thiết | Kết luận chỉ từ một điểm trắng hoặc đen |
| `overall_quality` | Có vấn đề nếu không thể quan sát lá đáng tin cậy cho bước sau | Tự động lấy phép hợp của sáu cờ |

## Bảo toàn và tổng hợp

- `manual_quality_labels.csv` lưu `image_id`, bảy trường trên, `reviewer`, `confidence`, `notes`. Chỉ ghi một phiếu đầy đủ mỗi lần. Nếu có cảnh báo tệp đã thay đổi, mở lại phiên và kiểm tra mã trước khi tiếp tục. Mỗi người dùng một bản làm việc riêng, tránh ghi chồng cùng một tệp. Lưu bản sao đã chấm trước lần tái lập kế tiếp.
- Nên có hai người chấm độc lập. Giữ nguyên hai bản, báo cáo số bất đồng và nhờ người thứ ba phân xử khi có thể. Không dùng dự đoán để phân xử. Chỉ chia sẻ thống kê tổng hợp. Không đưa tệp nhãn hoặc sổ có dữ liệu người chấm lên Git.
- Khóa phương pháp trước khi mở nhãn. Ghép theo mã duy nhất, kiểm tra trường hợp trùng, thiếu và bất đồng. Thống kê số chưa chấm và không chắc chắn riêng cho từng trường. Chỉ dùng cặp đã xác nhận có hoặc không cho ma trận nhầm lẫn. Gộp sáng/tối khi so với trường phơi sáng và gộp hai dấu hiệu nhiễu khi so với trường nhiễu. Điểm tổng hợp chưa có ngưỡng chất lượng chung đã xác thực.
- Mẫu chủ đích gồm toàn bộ 104 ảnh V1 nghi mờ, 89 ảnh hai phiên bản bất đồng về mờ, năm mặt nạ cực đoan và ảnh đối chứng. Các tập có giao nhau. Mẫu này giúp điều tra sai lầm, không đại diện cho tỷ lệ lỗi tự nhiên. Cần lấy thêm mẫu ngẫu nhiên độc lập trước khi khái quát sang nguồn chụp mới.
