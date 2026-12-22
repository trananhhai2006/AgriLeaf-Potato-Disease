# Định vị bằng Cosine

## Nghiên cứu xoay và tỷ lệ ngày 22/12/2026

Giữ mẫu 24×24 cùng SHA-256. Xoay dương ngược chiều kim đồng hồ quanh tâm giữa các điểm, trong cửa sổ đã đổi tỷ lệ. Mười góc 0, 15, 30, 45, 60, 75, 90, 135, 180, 270 độ, sáu tỷ lệ 0,5 / 0,75 / 1 / 1,25 / 1,5 / 2. Xoay đồng thời mặt nạ toàn 1, chỉ giữ vị trí có trọng số nội suy hợp lệ. Bản sao tìm kiếm thay điểm sát 0/255 lệch trung vị quá 95. Điểm thô tương quan đã trừ trung bình trên ảnh thu nhỏ một nửa, tinh chỉnh theo bước một điểm trên tối đa 12 đề xuất. So đồng thời Cosine ≥0,8 và ZNCC ≥0,778087 sau khi bỏ đệm. Hai vị trí sau loại trùng cách nhau dưới 0,03 điểm ZNCC dẫn đến chưa chắc chắn.

Trên 30 nền xác thực, sửa xung giúp tăng 717 lên 720 định vị đúng trong 720 cảnh khi dùng biên chênh lệch. Trên 30 nền giữ riêng khác, mỗi nền có 24 cảnh cài mẫu và 4 đối chứng. Nội suy bậc ba khi cài, tuyến tính khi tìm. Hộp chuẩn là cửa sổ vuông đã cài mẫu, IoU đo giao trên hợp cửa sổ này. Không đo diện tích đa giác đã xoay.

| Phương án | Đúng trong 720 cảnh, IoU ≥ 0,5 |
|---|---:|
| Cosine một tỷ lệ | 368 |
| Cosine đa tỷ lệ | 400 |
| Cosine đa góc | 609 |
| Cosine kết hợp | 714 |
| Đa tỷ lệ V1 có chặn khớp sai | 356 |
| Xoay, hai điểm đo, biên chênh, chưa sửa xung | 713 |
| Nghiên cứu đầy đủ | 720 |

Đúng 30/30 ca thuần xoay 90°. Sai số tâm, góc, tỷ lệ và góc trái trên bằng 0, IoU trung bình 1 trên lưới đã biết. Không suy rộng sang góc, tỷ lệ ngoài lưới hay mẫu tự nhiên. Trên 30 nền không chèn có 4 nhận nhầm, trên 30 nền lặp và 30 nền hằng mỗi nhóm có 0, tổng 4/90. Cả 30 cảnh hai mẫu bằng nhau đều không được tự chấp nhận. Các phép đo xem nền không cài là âm theo thiết kế, không có nhãn người xác nhận.

Thử năm mẫu có phương sai lớn trong lá trên năm nguồn hiệu chuẩn, ghi tọa độ, SHA và nguồn tại `study/bank.csv`. Trên mười cảnh xác thực có cài, năm mẫu đúng 10/10, một mẫu đúng 2/10 vì chỉ đại diện một trong năm mẫu. Trên mười nền âm, báo nhầm tăng từ 2 lên 9. Loại ngân hàng khỏi API. Trên 2.152 ảnh thật, nhánh xoay cho 434 khớp, 141 không chắc và 1.577 không khớp. Mặc định giữ đa tỷ lệ V1, chỉ khớp chính ảnh nguồn. Không chỉnh ngưỡng sau đánh giá.

## Nền tảng và đối chứng V1

## Chọn mẫu

Duyệt 12 mã đầu sau sắp xếp trong tập hiệu chuẩn. Cửa sổ 24×24 cách nhau 6 điểm, thuộc lá trên 99,9%, tỷ lệ ứng viên lớn hơn 10% và nhỏ hơn 80%. Chọn phương sai xám lớn nhất để có cả cấu trúc và nền cục bộ. Nguồn `0ef10669364d0cca` ở (150,192), phương sai 4.348,028. Trích từ `03_norm_local.npy`, lưu `data/template.png`. Mẫu chưa được chuyên gia gán nhãn.

SHA-256 của PNG là `62266f0efef7a4e6613b270b65cb1abc5fcb0b08cbf472c4e2d739d813561579`. Sau khi có kết quả M3, dùng `python -m experiments.m04.restore_template` để tái tạo. Tệp thuộc dữ liệu cục bộ. Bộ khôi phục từ chối ghi đè mẫu khác.

## Tính và chọn hộp

Trải cửa sổ A và mẫu B thành vectơ. $\cos(A,B)=\sum A_i B_i/(\sqrt{\sum A_i^2}\sqrt{\sum B_i^2})$. Với (1,2) và (2,4), tích vô hướng 10, mẫu số 10, điểm 1. Chuẩn bằng 0 trả 0. Cửa sổ trượt hợp lệ cho ma trận (H−h+1)×(W−w+1). Chỉ số [y,x] là góc trái trên, hộp bao gồm x…x+w−1, y…y+h−1.

- Tương quan chuẩn hóa không trừ trung bình (NCC) trùng Cosine và `TM_CCORR_NORMED` cho vectơ khác 0. Nhân cường độ với hằng số dương giữ điểm nếu chưa cắt mức. Cộng độ sáng có thể làm sai.
- Tương quan chuẩn hóa sau trừ trung bình (ZNCC) kháng dịch sáng cộng. Bỏ mẫu hằng. Tổng sai lệch tuyệt đối và tổng bình phương sai lệch cần cực tiểu, nhạy thay đổi sáng. Đối chứng trong `match_methods.csv`.
- Thử tỷ lệ 0,75 / 1 / 1,25 / 1,5. Trên ảnh thực yêu cầu ít nhất 85% hộp nằm trong mặt nạ lá đáng tin, Cosine ≥0,8. Lấy các cực đại ZNCC cục bộ đạt 0,778087. Ngưỡng này từ cực đại cảnh âm hiệu chuẩn cộng 0,02, so với 0,7 / 0,8 / 0,9 trên xác thực. Sắp theo ZNCC rồi Cosine. Loại hộp trùng (NMS) nếu tỷ số giao trên hợp vượt 0,3, giữ tối đa ba hộp. `template_similarity` là cực đại Cosine qua điều kiện phủ và Cosine, có thể khác điểm hộp đầu.

## Đối chứng định vị

Trên 25 nền giữ riêng, chèn mẫu tại tọa độ biết trước với 11 biến đổi. Chấm hộp đầu khi giao trên hợp (IoU) ≥0,5, tính 0 nếu thiếu hộp. Cho tìm toàn khung để không loại vị trí ghép ngoài lá. Thời gian trung bình tính cả 25 cảnh đối chứng không chèn mẫu.

| Cách | Trúng / 275 | IoU TB | Khớp sai / 25 | ms/cảnh |
|---|---:|---:|---:|---:|
| Một tỷ lệ | 172 | 0,6255 | 0 | 5,57 |
| Đa tỷ lệ | 247 | 0,8982 | 0 | 17,19 |
| Đa tỷ lệ và loại trùng | 247 | 0,8982 | 0 | 17,27 |

Sai số góc và tâm bằng 0 điểm trên 247 ca trả hộp đa tỷ lệ. Trượt 25/25 ca xoay 90° và 3/25 ca xung. Làm mờ, đổi sáng, đổi tương phản, thay đổi tỷ lệ đã liệt kê, nhiễu Gaussian, che một phần ba và dịch chuyển đều trúng 25/25 mỗi điều kiện. Loại trùng giảm hộp dư, không tăng số trúng. Tất cả cảnh dùng một mẫu, chưa chứng minh khả năng chuyển sang mẫu khác. Trên ảnh thật chỉ khớp lại chính nguồn. Không dùng kết quả khớp để xác nhận bệnh hay sửa mặt nạ.
