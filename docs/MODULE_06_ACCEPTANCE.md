# M6 · Dò biên và làm nét

M6 nhận ảnh RGB và báo cáo M5 cùng hai mặt nạ M2. API chính thức là
`modules.m06_edges.process_edges`. Bộ dò chọn một trong bốn phép Canny,
Sobel, Prewitt hoặc Laplacian; bản đồ biên toàn ảnh và trong vùng lá được
trả về dạng mặt nạ logic, kèm độ lớn gradient chuẩn hóa để hiển thị.

Làm nét là tùy chọn và mặc định tắt. Khi bật, M6 dùng unsharp mask hoặc
Laplacian trên độ sáng; chỉ các điểm thuộc lá nhưng không thuộc mặt nạ tổn
thương mới được đổi. Mọi cờ rà soát và rủi ro M5 được bảo toàn, đồng thời
chặn làm nét. Nếu mức cường độ yêu cầu gây clipping quá mức, M6 thử các mức
thấp hơn; ứng viên vẫn không an toàn hoặc không có tác dụng sẽ bị từ chối.
Đầu vào không bị sửa và API không ghi tệp.

```python
from modules.m06_edges import process_edges

m6 = process_edges(
    m5["rgb"], leaf_mask, lesion_mask, m5,
    detector="canny",
    sharpen=False,
)
```

Kiểm tra: `python -m pytest -q tests/test_m06_m07.py`. Bộ kiểm thử bao gồm bốn
bộ dò, bảo vệ vùng tổn thương, chặn theo cờ M5, đầu vào sai hợp đồng và ca
làm nét không tạo thay đổi. Chưa có nhãn biên độc lập; bản đồ biên và quyết
định làm nét cần được xem trực quan, không phải chẩn đoán bệnh.
