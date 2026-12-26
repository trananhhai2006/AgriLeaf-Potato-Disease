# Kịch bản 13 phút

**00–01 · Thành viên 1.** “Nhóm em đo ảnh thay đổi thế nào qua bảy bước, rồi kiểm tra có thể lấy lại chính xác dữ liệu đưa vào bộ nén hay không.” Giới thiệu 2.152 nội dung riêng từ 4.522 JPG. Nhãn lớp dùng chọn mẫu. Không dự đoán bệnh.

**01–04 · Thành viên 1.** Mời cung cấp ảnh mới. Bấm Demo.bat, Chọn ảnh. Đọc µ, G. Dự đoán Gamma 0,65 sẽ tăng trung bình tại M2. Áp dụng và xem 02_photo. Nới B từ 78 lên 130 sau khi giữ nguyên Gamma. Chỉ rõ nền cũng có thể được chọn. So AHE với CLAHE. Dùng histogram để giải thích vì sao sau matching khác biệt Gamma có thể nhỏ đi.

**04–08 · Thành viên 2.** Chuyển M4, dự đoán sigma cao làm mờ chi tiết. So cạnh 3 và 5, đọc hai hàng PSNR trong metrics.json. Nếu no_match thì không chỉ điểm bệnh. Mở Calibration, chọn M4 Vị trí để thấy hộp xanh. Mở lại Early, chỉ hộp vàng và hai ngưỡng. Giải thích mẫu 24×24 ở góc (150,192) trên nguồn kiểm chuẩn. Chọn M5, giảm D0 từ 0,18 xuống 0,09. Đổi họ Butterworth và tăng bậc lên 8. So ảnh 05_ringing. Hỏi lại lớp phần nào là ảnh áp dụng.

**08–11 · Thành viên 3.** Đặt lại, xem Canny. Hạ ngưỡng cao còn 70. Dự đoán tăng số điểm mạnh và khả năng nối nhiễu. So 06_edges với 06_edge_kirsch. Thử Amount 0 rồi 0,5. Nếu bị chặn, mở bản thử và nêu lý do. Xem metrics.json mục M7. Giải thích CRC, dtype, shape và so từng pixel. Cho xem ba mảng bằng lệnh dưới trong thư mục ZIP.

```powershell
.\.venv\Scripts\python.exe -c "from pathlib import Path; from modules.archive import decode; import numpy as np; from PIL import Image; p=Path('outputs/Early'); a=decode((p/'07_archive.bin').read_bytes()); b=[np.load(p/'06_sharpened.npy'),np.asarray(Image.open(p/'02_roi_mask.png')),np.asarray(Image.open(p/'06_edges.png'))]; print([(x.shape,x.dtype,x.dtype==y.dtype and x.shape==y.shape and np.array_equal(x,y)) for x,y in zip(a,b,strict=True)])"
```

**11–13 · Cả nhóm.** Trên 30 ảnh thật, 30 giải mã đúng, 29 áp dụng làm nét, không ảnh nào khớp mẫu. Không trộn ca tổng hợp với ảnh thật. Một ảnh nhòe khớp sát ngưỡng. Nêu giới hạn thiếu nhãn bệnh và kết luận về khả năng truy vết. Dành 30 giây cuối cho bảng A–F và một giới hạn của chuẩn M3. Nếu GUI không có Tk, chuyển sang hai lệnh CLI trong DEMO_GUIDE.md.
