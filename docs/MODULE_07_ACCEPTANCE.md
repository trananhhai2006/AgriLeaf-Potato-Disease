# M7 · Nén ảnh không mất dữ liệu

M7 nhận ảnh RGB từ M6 và mã hóa PNG bằng OpenCV. API
`modules.m07_compression.compress_image` trả về bytes PNG, ảnh giải mã RGB,
kích thước trước/sau, tỷ số nén và mức tiết kiệm dung lượng. Mỗi lần mã hóa
đều được giải mã lại và so sánh chính xác từng pixel; sai khác sẽ phát sinh
lỗi thay vì báo thành công. `decode_png` chỉ nhận dữ liệu có chữ ký PNG hợp
lệ. Không có thao tác ghi tệp trong API.

```python
from modules.m07_compression import compress_image, decode_png

m7 = compress_image(m6["rgb"], m6, compression_level=6)
assert m7["round_trip_exact"]
restored = decode_png(m7["encoded"])
```

Mức nén PNG hợp lệ từ 0 đến 9. Tỷ số có thể nhỏ hơn 1 vì PNG không đảm bảo
mọi ảnh đều nhỏ hơn ảnh thô; không có tổn hao chất lượng. Kiểm tra:
`python -m pytest -q tests/test_m06_m07.py`. Bài kiểm thử xác nhận vòng mã hóa
thực sự khớp từng pixel, tính đúng kích thước và từ chối dữ liệu/hợp đồng sai.

## Đo kích thước và giải thích tỷ số

Mẫu cố định gồm 36 ảnh màu PlantVillage, 12 ảnh mỗi lớp, seed 607. Qua chuỗi
M2–M5 chỉ để tạo đúng đầu vào cho M6, sau đó M6 dò biên và M7 mã hóa PNG mức
6. Tổng RGB thô là 7.077.888 byte, tổng PNG 4.494.107 byte; tỷ số gộp
`raw RGB / PNG` là **1,575**, trung bình tỷ số từng ảnh là **1,595**. Kích
thước PNG trung bình theo ảnh bằng **6,908 lần JPG nguồn** và **3,572 lần
JPEG chất lượng 95 mã hóa lại từ cùng đầu ra M6**. Đây là số đo của mẫu, không
phải bảo đảm cho toàn bộ tập hay mọi nội dung ảnh.

JPG nguồn vốn đã dùng nén mất dữ liệu. PNG của M7 không làm mất thêm dữ liệu
so với RGB đầu vào M7, nhưng không khôi phục thông tin đã mất khi tạo JPG.
Vì vậy không diễn giải tỷ số lớn hơn là suy giảm chất lượng của PNG; khác biệt
kích thước phản ánh một bên nén mất dữ liệu, một bên giữ nguyên pixel.

Để minh họa một mã hóa tự cài, `experiments/m06_m07/reference.py` có RLE dạng
cặp số lượng/byte và bộ giải mã kiểm tra được. RLE là codec dạy học đơn giản,
không phải cách PNG hoạt động và thường phình ảnh màu; PNG dùng DEFLATE. Xem
[notebook M7](../notebooks/07_compression.ipynb), [vấn đáp M6–M7](m06_m07/VAN_DAP.md)
và CSV chi tiết tạo cục bộ tại `outputs/research/m06_m07/sample_metrics.csv`.
