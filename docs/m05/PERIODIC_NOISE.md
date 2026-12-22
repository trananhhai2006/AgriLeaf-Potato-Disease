# Nhận diện nhiễu tuần hoàn

Mô hình cộng A sin(2π(fy·i + fx·j) + φ), hàng i, cột j, biên độ A theo thang 255. Tạo biến thể trước khi làm tròn, chặn miền. Sóng lệch lưới làm năng lượng lan ra các ô bên cạnh. Điểm gần Nyquist có thể gập phổ. Nhiễu có tần số thay đổi chỉ có tâm xấp xỉ.

## Phép đo

1. Trừ trung bình, nhân cửa sổ Hann tách được. Đo biên độ bằng hai lần độ lớn FFT chia tổng cửa sổ. Dùng phổ toàn ảnh chưa nhân cửa sổ để khôi phục.
2. Giữ cực đại 5×5 trên nửa phổ, cách tâm ít nhất max(0,025, 5/cạnh ngắn), biên độ ≥1. Trừ nền trung bình lôgarit của 15×15 bỏ 5×5 ở giữa. Giữ tối đa 12 điểm có chênh lệch >1,35.
3. Kiểm tra cực đại liên hợp, bỏ điểm tự liên hợp. Trừ trung vị nền rồi chia max(0,25, 1,4826 × MAD). MAD là trung vị độ lệch tuyệt đối quanh trung vị. Điều kiện sơ bộ z ≥2,5. Nội suy parabol ba điểm từng trục, giới hạn nửa ô.
4. Đối chiếu tích sai phân ảnh và sai phân sóng phức liên hợp theo trục biến thiên trội. Với bốn trung bình phức q ở bốn phần ảnh, độ đồng pha = |Σq|/Σ|q|, độ phủ = min|q|/mean|q|. Một gân nổi riêng một góc thường có độ phủ thấp.
5. Sau hiệu chuẩn, yêu cầu z ≥3, đồng pha ≥0,90, phủ ≥0,45 và biên độ ≥1,5. Giữ tối đa ba cặp theo biên độ. Các đại lượng này không phải xác suất.

Nền cục bộ xử lý sự khác biệt năng lượng theo vùng phổ. Phổ bán kính, hướng và tỷ lệ cao tần là mô tả bổ sung. Không dùng nhãn bệnh, không tự động xem đỉnh JPEG hoặc cấu trúc lặp là nhiễu. Ảnh nhỏ hơn 16 điểm theo một chiều trả trạng thái chưa đo.

## Chẩn đoán giữ riêng

Đúng 516/560 ca dương, 439/440 ca âm. Sai số trung bình trên ca có phát hiện là 0,268 ô, 0,001047 chu kỳ/điểm và 0,188° theo hướng pháp tuyến, lấy đỉnh gần từng thành phần nhất kể cả dấu đối xứng. Sóng trôi có sai số 2,999 ô so với tần số khởi đầu. Cách ghép này không đánh giá độc lập số đỉnh thừa. [Ca thất bại](LIMITATIONS.md).
