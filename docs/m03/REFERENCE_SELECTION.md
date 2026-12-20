# Ảnh và phân bố tham chiếu

## Đối chứng V1 lưu tại outputs/research/m03/v1

## Nguồn có thể truy vết

Ảnh `data/golden_ref.png` được tạo cục bộ từ RGB sau Gamma của M2, mã `e026e107e041cfa5`. Ảnh gốc tương ứng là `data/raw/color/Potato___Late_blight/27f1b297-f65a-458f-80d9-0046fa4c8c11___RS_LB 4332.JPG`. Mã SHA-256 của PNG là `d4519ad70efc78a92a76c3cbfba5e0286df7e0d3afb34665611f450b2df7d205`. Mã ảnh gốc, phân bố vùng lá, hàm tích lũy và báo cáo M1 nằm tại `outputs/m03/golden_reference.json`. Giữ PNG trong máy theo quy tắc quản lý dữ liệu. API dùng tần số trong [cấu hình](../../configs/m03_histogram.json) và không cần đọc ảnh này mỗi lần gọi.

## Cách lựa chọn

1. Chỉ nhận ảnh hiệu chuẩn có mặt nạ tạm chấp nhận, ngoài 483 ca hậu kiểm và không có cờ điều phối M1. Có 999 ứng viên. Đây là bước sàng lọc tự động. Không có thẻ màu hoặc xác nhận chuyên gia.
2. Xếp hạng phần trăm theo sáu tiêu chí, lấy trung bình đều. Ba tiêu chí đầu là độ lệch so với trung vị độ sáng, độ lệch chuẩn và trung vị độ bão hòa vùng lá. Ba tiêu chí còn lại ưu tiên tỷ lệ chạm biên kênh thấp, tín hiệu nhiễu DCT (biến đổi cosin rời rạc) thấp và khoảng cách phân bố nhỏ khi co lá một điểm. Phá hòa theo mã nguồn. Không đọc nhãn bệnh để tính điểm.
3. Ảnh đứng đầu có sáng trung bình 120,33 trên thang 255, độ lệch chuẩn 36,48, bão hòa 94, nhiễu DCT 0,296, tỷ lệ chạm biên kênh 0,0594% và khoảng cách khi co 0,821 mức. Điểm thứ hạng 0,1453. Có vùng nâu trên lá. Lựa chọn này chỉ cung cấp phân bố độ sáng điển hình theo sáu tiêu chí.
4. Lưu 11 phân bố tốt nhất trong `bank`. So ảnh đầu, trung bình, trung vị chuẩn hóa lại, trung bình bỏ hai mẫu đầu và cuối mỗi mức rồi chuẩn hóa, và ảnh gần nhất theo tổng khoảng cách tuyệt đối giữa hai hàm tích lũy. Xem `reference_selection.csv` và `outputs/research/m03/search.csv`.

## Phép thử quyết định

So sánh trên 12 ảnh nguồn hiệu chuẩn ngoài 11 ảnh trên, mỗi ảnh có năm suy giảm vừa. Xếp hạng trung bình sai số tuyệt đối và bình phương vùng lá sau khi trộn 25%. Ảnh đơn thắng trong phạm vi này với 22,14 mức và 755,32 mức². Bảo toàn lựa chọn khi đánh giá giữ riêng. Khớp mạnh có thể kéo cả vùng tổn thương về phân bố xa lạ. Chỉ biến đổi độ sáng có kiểm soát và giữ ảnh cũ khi không qua xét duyệt. Chưa xác minh chuẩn màu thực địa.

## Lựa chọn hiện hành của V2

Giữ nguyên PNG vàng, SHA-256 và 11 phân bố cũ phục vụ bài tập và đối chứng. Bổ sung 21 ảnh tiếp theo từ thứ hạng hiệu chuẩn cũ vào ngân hàng 32 nguồn. `adaptive.ids` và `adaptive.bank` chứa mã và tần số chính xác. Kiểm tra cả 32 nguồn thuộc hiệu chuẩn, không hậu kiểm, không xuất hiện trong 100 nguồn giả lập mới.

Trên 12 ảnh hiệu chuẩn × 6 suy giảm vừa, so 25 cách kết hợp. Dùng một ảnh vàng, sau đó với mỗi quy mô 5, 11, 20, 32 thử trung bình, gần nhất theo Wasserstein, trung bình cắt hai đuôi mỗi phía 20% làm tròn xuống, trung vị, trung bình trọng số nghịch đảo của 1 cộng khoảng cách và trung vị lượng tử. Chuẩn hóa lại sau gộp. Ghi thêm giao phân bố, Hellinger, Bhattacharyya, Jensen–Shannon, độ lệch tích lũy lớn nhất và Wasserstein để phân tích. Không dùng các khoảng cách tương quan như nhiều phiếu độc lập.

Chọn theo trung bình thứ hạng MAE toàn khung, MSE toàn khung và MAE trong lá. Trung vị 32 ảnh đạt lần lượt 21,711, 730,647 và 20,571. Trung bình cắt ngọn 5 ảnh đạt 21,679, 728,625 và 20,625. Phân bố trung vị 32 ảnh thắng theo hạng tổng, chênh lệch nhỏ. Độ sáng được khớp theo phân bố này. Vẫn đo độ dịch chuyển so với ảnh vàng V1 để giữ cùng thước đo giữa các phiên bản.

Trên phần giữ riêng mới, nhánh khớp mới chạy riêng cho 19,962 dB, nhánh khớp V1 cho 19,981 dB. Tỷ số năng lượng tần số cao lần lượt khoảng 1,016 và 1,046. Như vậy chưa có bằng chứng ngân hàng lớn hơn tự nó cải thiện phục hồi. Tệp `reference_evaluation.csv` chỉ chứa kết quả hiệu chuẩn.
