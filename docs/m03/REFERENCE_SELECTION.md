# Ảnh và phân bố tham chiếu

## Nguồn có thể truy vết

Ảnh `data/golden_ref.png` được tạo cục bộ từ RGB sau Gamma của M2, mã `e026e107e041cfa5`. Ảnh gốc tương ứng là `data/raw/color/Potato___Late_blight/27f1b297-f65a-458f-80d9-0046fa4c8c11___RS_LB 4332.JPG`. Mã SHA-256 của PNG là `d4519ad70efc78a92a76c3cbfba5e0286df7e0d3afb34665611f450b2df7d205`. Mã ảnh gốc, phân bố vùng lá, hàm tích lũy và báo cáo M1 nằm tại `outputs/m03/golden_reference.json`. Giữ PNG trong máy theo quy tắc quản lý dữ liệu. API dùng tần số trong [cấu hình](../../configs/m03_histogram.json) và không cần đọc ảnh này mỗi lần gọi.

## Cách lựa chọn

1. Chỉ nhận ảnh hiệu chuẩn có mặt nạ tạm chấp nhận, ngoài 483 ca hậu kiểm và không có cờ điều phối M1. Có 999 ứng viên. Đây là bước sàng lọc tự động. Không có thẻ màu hoặc xác nhận chuyên gia.
2. Xếp hạng phần trăm theo sáu tiêu chí, lấy trung bình đều. Ba tiêu chí đầu là độ lệch so với trung vị độ sáng, độ lệch chuẩn và trung vị độ bão hòa vùng lá. Ba tiêu chí còn lại ưu tiên tỷ lệ chạm biên kênh thấp, tín hiệu nhiễu DCT (biến đổi cosin rời rạc) thấp và khoảng cách phân bố nhỏ khi co lá một điểm. Phá hòa theo mã nguồn. Không đọc nhãn bệnh để tính điểm.
3. Ảnh đứng đầu có sáng trung bình 120,33 trên thang 255, độ lệch chuẩn 36,48, bão hòa 94, nhiễu DCT 0,296, tỷ lệ chạm biên kênh 0,0594% và khoảng cách khi co 0,821 mức. Điểm thứ hạng 0,1453. Có vùng nâu trên lá. Lựa chọn này chỉ cung cấp phân bố độ sáng điển hình theo sáu tiêu chí.
4. Lưu 11 phân bố tốt nhất trong `bank`. So ảnh đầu, trung bình, trung vị chuẩn hóa lại, trung bình bỏ hai mẫu đầu và cuối mỗi mức rồi chuẩn hóa, và ảnh gần nhất theo tổng khoảng cách tuyệt đối giữa hai hàm tích lũy. Xem `reference_selection.csv` và `outputs/research/m03/search.csv`.

## Phép thử quyết định

So sánh trên 12 ảnh nguồn hiệu chuẩn ngoài 11 ảnh trên, mỗi ảnh có năm suy giảm vừa. Xếp hạng trung bình sai số tuyệt đối và bình phương vùng lá sau khi trộn 25%. Ảnh đơn thắng trong phạm vi này với 22,14 mức và 755,32 mức². Bảo toàn lựa chọn khi đánh giá giữ riêng. Khớp mạnh có thể kéo cả vùng tổn thương về phân bố xa lạ. Chỉ biến đổi độ sáng có kiểm soát và giữ ảnh cũ khi không qua xét duyệt. Chưa xác minh chuẩn màu thực địa.
