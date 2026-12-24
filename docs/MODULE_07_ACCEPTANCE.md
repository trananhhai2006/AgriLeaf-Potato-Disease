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
