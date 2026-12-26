# AgriLeaf · DRAFT · Xử lý ảnh lá khoai tây

Mã nhóm và họ tên đang chờ xác nhận. Bản nộp minh họa mục 1, 3, 4, 5 của đề cương. Nhãn thư mục chỉ mô tả nguồn ảnh.

## Chạy độc lập

Dùng Python 3.11 trong môi trường riêng, tại thư mục chứa main_pipeline.py.

```
python -m pip install -r requirements.txt
python -m pip check
python main_pipeline.py --help
python main_pipeline.py --input "data/raw/Early.jpg" --output "outputs/thu moi"
python main_pipeline.py --input "data/raw/Early.jpg" --output "outputs/gamma" --gamma 0.65 --low 33 --high 78 --kernel 5 --d0 0.18 --seed 607
```

Thay đường dẫn bằng ảnh JPEG hoặc PNG khác từ 8×8. Dùng một thư mục mới cho mỗi lượt. Cờ low và high chọn khoảng xám đóng 0…255 có hai đầu tăng dần. Kernel lẻ 3…15. D0 theo chu kỳ/pixel trong (0, 0.5]. Seed nguyên không âm chỉ điều khiển nhiễu thử. CLI tách khỏi API RGB nghiên cứu. Không thay cấu hình khóa.

## Kịch bản vấn đáp 12 phút

- **0–2 phút.** Dự đoán trước khi chạy hai lệnh trên. Với x thuộc (0,1), x^0,65 > x. Trung bình M2 sẽ tăng so với gamma 1. ROI có thể tăng hoặc giảm vì hai đầu khoảng đều cố định. Dự đoán D0 nhỏ làm mất biên mảnh. Một mặt nạ xen kẽ có thể nở khi nén RLE.
- **2–3 phút.** Đọc qa_baseline.json. M1 đo trên xám trước khi chỉnh sáng. µ, phương sai tổng thể và G dùng x/255. G trung bình chuẩn Euclid của sai phân tiến, hướng thiếu tại biên bằng 0. E Shannon dùng log cơ số 2. Ngưỡng legacy từ M3 là đối chứng cố định. Nếu bỏ gamma, chọn 0,8 khi tối, 1,2 khi sáng và 1 trong trường hợp còn lại.
- **3–5 phút.** So ảnh âm, log, stretch phân vị 2–98 và LUT gamma. M2 chuyển ảnh gamma sang M3. Slicing 1 giữ ROI trắng trên đen, slicing 2 giữ nền gốc. Mặt nạ độ sáng khác mặt nạ tổn thương nghi ngờ tính từ RGB. Không diễn giải diện tích ROI là tỷ lệ bệnh.
- **5–6 phút.** Mở 03_cdf.csv. Mỗi dòng là một mức 0…255, hai CDF và LUT nghịch đảo trái. Đối chiếu 03_matched, AHE cục bộ và CLAHE 8×8 giới hạn 2. CLI dùng phân bố toàn khung của golden_ref.png, API nghiên cứu có ngân hàng histogram riêng. Ảnh hằng được giữ nguyên. Khi thiếu golden, CLI ghi missing_identity và bỏ matching.
- **6–8 phút.** Đọc location và M4 trong metrics.json. Cosine kết hợp ZNCC, tọa độ góc trái trên. Thiếu mẫu khác với đã dò nhưng không khớp. So PSNR bốn lọc trên từng ảnh nhiễu dùng chung. K²/(2K) chỉ là tỷ số phép nhân. Thời gian là trung vị 7 lượt. Nhánh thực áp Gaussian lên ảnh M3 chưa thêm nhiễu.
- **8–9 phút.** M5 đệm phản chiếu, FFT có dịch tâm, dựng H, nhân phổ, nghịch đảo và cắt. So ba họ thấp/cao, ảnh cao cộng 128 để hiển thị. Xem 05_ringing theo thứ tự lý tưởng, Gaussian, Butterworth với sai lệch bước nhân 3 cộng 128. Chuyển kết quả thấp Gaussian sang M6.
- **9–10 phút.** So sáu bản đồ biên. Canny 50/150 dùng ngưỡng kép. Năm toán tử còn lại dùng phân vị 75 và sàn 1. Xem G trước, thử Laplace và thực áp. Tọa độ M4 nếu có dùng để đếm biên trong hộp. Không suy luận độ chính xác bệnh. Chỉ làm nét bên trong lá, tránh vùng nghi tổn thương và chặn khi M2 yêu cầu rà soát hoặc thử nghiệm không an toàn.
- **10–12 phút.** So kích thước hai archive dự kiến và PNG ba mặt phẳng. Xem verified_planes. CLI tự gọi tiến trình giải mã mới chỉ nhận archive. Cr = byte gốc / byte toàn archive, Dr = 1 − 1/Cr. Dr âm nghĩa là tăng dung lượng. So sánh mảng sau M6, ROI và biên với kết quả giải mã, không suy rộng tính không mất mát về JPEG gốc.

## Định dạng ALF1

Header big-endian 26 byte gồm magic ALF1, H và W uint32, dtype 1 = uint8, codec 0 = Huffman hoặc 1 = LZW, ba độ dài uint32 theo byte. Tiếp theo là xám, ROI, biên theo thứ tự hàng. Huffman lưu số ký hiệu uint16 và các cặp ký hiệu uint8, tần số uint32. Phá hòa theo ký hiệu nhỏ nhất, đọc bit cao trước, đệm 0 cuối. LZW khởi đầu 256 byte, mã 16 bit, đóng băng khi đầy. Hai mặt nạ dùng AGRLE phiên bản 1, độ dài gốc 8 byte và cặp đếm/giá trị 1 byte mỗi trường. Có thể dùng modules.archive.decode(Path(...).read_bytes()).

Xem metrics.csv cho sáu bước, metrics.json cho tham số, mã băm, số liệu và lý do áp dụng. Không có bằng chứng đánh giá lâm sàng hay nhãn pixel chuyên gia.
