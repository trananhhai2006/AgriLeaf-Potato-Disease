# Từ M2 tới M3 và bàn giao M4

Từ thư mục gốc với môi trường `agrileaf`, có thể chạy trên một ảnh mới. Các tên trường giữ nguyên theo mã.

```python
from modules.m01_quality import image_paths, read_rgb
from modules.m02_point_piecewise import process_image
from modules.m03_histogram import process_histogram

up = process_image(read_rgb(image_paths()[0]), mode="adaptive")
out = process_histogram(image=up["rgb"], leaf_mask=up["leaf_mask"],
                        lesion_mask=up["lesion_mask"], m02_report=up)
print(out["method"], out["decision"], out["review_required"])
```

Cần RGB uint8 H×W×3 từ 8×8, hai mặt nạ logic cùng kích thước, ứng viên nằm trong lá và hồ sơ M2 2.0 khớp số điểm, mã cấu hình và mã ảnh. Dùng đúng thứ tự RGB khi đọc với OpenCV. Cấu hình tùy chọn phải khớp toàn bộ tài liệu khóa. Giao diện không ghi tệp. Lỗi hợp đồng gây `ValueError` hoặc lỗi kiểu. Không thay dữ liệu lỗi bằng ảnh đen. Chế độ `adaptive` (thích ứng) tự tăng mức đo khi có rủi ro hoặc nhu cầu. Chế độ `research` (nghiên cứu) đo M1 đầy đủ và các vùng trước, sau. Lô dùng chế độ thứ hai và đọc dữ liệu đã nghiệm thu.

### Trường bàn giao

- `outputs/m03/m04_handoff.csv` có một dòng theo `image_id`. Ghép `image` với `data/raw/color`, `folder` với `outputs/m03` và `m02_folder` với `outputs/m02`. Cờ hậu kiểm là `audit`, cờ rà soát tổng là `review`. Cả hai đều phải được tôn trọng.
- Tại thư mục M3, đọc `03_norm_local.npy` bằng `np.load(path, allow_pickle=False)`, ma trận xám uint8 256×256 theo M1. `03_rgb.png` là bản màu không mất dữ liệu. Tên tệp xám theo hợp đồng cả khi giữ nguyên. Đọc `03_metrics.json` để lấy `method`, `parameters`, `config_sha256`, `trials`, `preservation`, `m1_before`, `m1_after`, lý do và thời gian. Giá trị thiếu là null hoặc NA. API còn trả mảng RGB đầu vào, hai mặt nạ, biểu đồ và tích lũy hai phía.
- Đọc `02_leaf_mask.png` và `02_disease_candidate_mask.png` từ thư mục M2, so với 255 để tạo mặt nạ logic. Bảo toàn kích thước và tọa độ. Ảnh chồng lớp chỉ dùng để xem. Không dùng tên lớp hoặc tỷ lệ ứng viên để quyết định hiệu chỉnh.

### Điều kiện cho M4

Nếu cần rà soát, giữ M2 và lý do, không tự động lọc. `impulse` gợi ý thử trung vị, `noise` gợi ý so Gaussian với nhị thức, trung bình là đối chứng đơn giản. Ưu tiên so phương án giữ biên khi có nhiều chi tiết nhỏ. `jpeg`, `blur`, `mixed`, `clipping` và `uneven` gợi ý kiểm tra thêm. Xem cờ và chỉ số gốc của M1 trước khi suy ra nguyên nhân. Không coi cờ nhiễu là xác nhận phân bố Gaussian. So với giữ nguyên trên cùng vùng trơn, biên, màu và vành ứng viên. Bác phương án làm mất biên hoặc đổi sắc quá mức. Chưa triển khai lọc hoặc khớp mẫu.

### Bổ sung cho thuật toán 2.0

Chữ ký và hai chế độ không đổi. `method` và `selected_method` là cùng quyết định. `blending_alpha` là hệ số danh nghĩa, có thể nhỏ hơn theo vị trí do bảo vệ tối và chuyển tiếp biên. `selected_reference` là `median_32` khi khớp, trống cho các phương án không cần ngân hàng. Danh sách thành viên lấy từ `adaptive.ids` trong cấu hình khóa. Mã `regional` chỉ dịch độ sáng theo trung vị các vùng. Đọc `trials` để xem từng cường độ, lợi ích, lý do bác và các số đo đã tính. Xem thêm `illumination_metrics` và `preservation`. Khóa cũ chỉ phục vụ tái lập từ thẻ Git.

Bảng M4 thêm `alpha`, `reference_id`, `inherited_review` (kế thừa), `m3_review` (phát sinh ở M3), `processing_uncertainty` (đã thử nhưng thiếu bằng chứng), `noise_ratio`, `mad_ratio`, `haar_ratio`, `edge_ratio`, `candidate_edge` và `dark_change`. Hai trạng thái rà soát đầu được hợp thành `review`. Không dùng riêng cờ cuối để suy ra chất lượng đạt. Nếu cần khớp mẫu, chuẩn bị mẫu độc lập, giữ tọa độ và ghi lại phép biến đổi đã chọn. Chưa triển khai chức năng M4.
