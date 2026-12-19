# M1 · Giới hạn và trường hợp thất bại

## Chưa kiểm chứng độ chính xác trên ảnh gốc

**PENDING HUMAN REVIEW** · 0/260 phiếu. Không biết số cảnh báo đúng, sai, bỏ sót hay độ chính xác thực tế. Dùng [công cụ rà soát mù](../../experiments/m01/review_widget.py) và [hướng dẫn](ANNOTATION_GUIDELINE.md). Giữ nguyên mẫu và tệp nhãn V2. Công cụ ghi ra bản làm việc riêng. Không cho người chấm xem bảng dự đoán hoặc sổ đánh giá trước khi hoàn thành phiếu. Sao chép bộ phiếu sang phiên chấm riêng để bảo toàn mốc V2.

- Mẫu được lấy có chủ đích, có nhiều ca nghi mờ và bất đồng. Không dùng tỷ lệ này để suy ra tỷ lệ lỗi tự nhiên.
- Nhãn giả lập chỉ biết thao tác được thêm vào. Ảnh nguồn chưa được xác nhận tốt. Thao tác cuối có thể xóa dấu vết của thao tác trước. Nhiều biến thể cùng nguồn không phải các quan sát độc lập.
- Nguồn mới loại các mã giả lập V2 và nghiên cứu ghép cặp. Tất cả vẫn đến từ cùng kho PlantVillage, chưa có máy chụp, ánh sáng hoặc ruộng độc lập. Tách mã không loại trừ các ảnh khác nhau của cùng một lá.

## Các kết quả cần cảnh giác

| Dấu hiệu | Bằng chứng | Hệ quả |
|---|---|---|
| Nén lại | 2.041/2.152 ảnh gốc bật bộ dò, dù chỉ 25 vượt P99 bước nhảy khối V2 | Không dùng bộ dò nén lại làm tiêu chí loại ảnh |
| Mờ | 0 ảnh gốc bật bộ dò mới. V1 và V2 lần lượt có 104 và 111 | Không tuyên bố đã loại bỏ nhận nhầm. Bảo lưu cờ E, chuyển bất đồng đi rà soát |
| Mờ hỗn hợp | Mức vừa và mạnh cũ còn 5/128 ca bỏ sót | Kiểm tra ảnh nguồn, không tự tăng nét |
| Nhiễu nhẹ | Trong 48 ca Gaussian mức 5, thích ứng nhận 3 và nghiên cứu nhận 39 | Ưu tiên nghiên cứu nếu nhiễu ảnh hưởng quyết định |
| Thứ tự biến đổi | Nhiễu rồi mờ có độ nhạy nhiễu 0/144. Đảo thứ tự cho 144/144 | Không suy ra lịch sử chụp từ bằng chứng cuối |
| Điểm sáng cục bộ | Chỉ phát hiện 18/144, so với 103/144 bóng rộng | Không tự cân bằng sáng cục bộ dựa duy nhất vào cờ này |
| Tương phản thấp | Độ chuẩn xác theo loại can thiệp chỉ 19,20% trên tập mới | Thiếu sáng, vùng đồng nhất và làm mờ có thể cùng giảm phương sai |
| Màu | Độ nhạy mới 70,14%, thấp hơn 72,92% của V2 trên cùng tập | Tỷ số kênh tăng độ chuẩn xác nhưng có thể bỏ sót biến đổi nhẹ |

### Phân biệt tín hiệu nén và điều phối

Sau khi khóa các bộ dò, lần thử đầu trên ảnh nguồn chuyển 2.116 ảnh đi xem lại. Việc kích hoạt theo mọi dấu hiệu JPEG không phù hợp cho nguồn vốn đã nén. Đã thay **quy tắc điều phối**, giữ nguyên ngưỡng và kết quả đo. Trường `quality_flags.jpeg` tiếp tục cung cấp dấu hiệu nén lại, còn `policy_flags.jpeg` dùng mốc P99 bước nhảy khối V2 đã có từ trước. Quy tắc này được chọn sau quan sát ảnh nguồn. Tỷ lệ chuyển rà soát sau thay đổi là số liệu mô tả, không đo độ chính xác của quy tắc. Số liệu lượt đầu ở `pilot_policy.json` trên máy nghiệm thu.

### Hiệu quả nhánh rút gọn

Trong 3.312 biến thể mới giữ riêng, 412 dùng nhánh nhiễu dải tần. So với nghiên cứu, thích ứng bỏ thêm 81 nhãn nhiễu có can thiệp, tức 9,38% của 864 biến thể có thêm nhiễu. F1 trung bình chín nhãn chỉ giảm 0,00755. Trung bình nhiều nhãn che khuất tổn thất riêng này. Không thay đổi điểm cắt dựa trên tập cuối. Không có ảnh nguồn nào kích hoạt nhánh dải tần riêng. Vì vậy chi phí đánh giá nhiễu đầy đủ vẫn hiện diện ở cả 2.152 ảnh.

### Không đồng nhất giữa giả lập và ảnh thật

Các hệ số cosin và bước nhảy khối có thể nhận dạng quy trình mã hóa của kho ảnh. Nhiễu được thêm đồng thời vào ba kênh, không đại diện mọi cảm biến. Hệ số bù năng lượng giả thiết nhiễu trắng cộng độc lập, sai khi nhiễu có tương quan, bão hòa hoặc tái nén. Tỷ lệ phát hiện mờ giả lập cao cùng với không có cờ mờ trên ảnh nguồn là lý do phải giữ song song bằng chứng V2. Chưa có dữ liệu để xác định nguyên nhân duy nhất.

### Mặt nạ và khả năng áp dụng

Ba mặt nạ dưới 10%, hai phủ kín, 105 nhạy biên và 11 bất đồng cao với ảnh tách nền tham khảo. Hợp là 116. Nếu không có mã ảnh để nối với cuộc kiểm tra M2, API chỉ kiểm tra hình học hoặc dùng độ tin cậy mà bên gọi truyền vào. Bên gọi phải truyền mã hoặc `mask_trusted=False` khi đã biết mặt nạ có vấn đề. Không dùng ảnh tách nền làm chuẩn vùng bệnh.

Các phép đo có đơn vị pixel và các mốc đã hiệu chuẩn cho kích thước 256 × 256. Cần kiểm chứng lại khi thay độ phân giải, nguồn ảnh, chất lượng nén hoặc vật chuẩn màu. Chưa có cơ sở để chuyển điểm thành xác suất chất lượng chung. API trả `quality_score=null`.


### Ca nằm sát điểm cắt

Bảng V2 ghi 111 cờ mờ. Phép đối chiếu trực tiếp đã có từ `e4ec202` ghi 112 bất đồng với bộ dò chính. Ảnh `e3a20d41fad0f626` đạt 1,509192041366164 so với ngưỡng 1,5091920413661608. Khoảng cách cỡ 3,1 × 10⁻¹⁵ đủ để đổi dấu so sánh nghiêm ngặt khi dùng số thực. Đây là ca biên số học. Giữ nguyên hai kết quả và tiêu chí so sánh. Không biết người chấm sẽ đánh giá ảnh này ra sao.
