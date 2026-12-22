# Tích hợp M4 và bàn giao M5

## Gọi trong bộ nhớ

```python
from modules.m04_spatial_filter import process_spatial

# m3 là kết quả của process_histogram trên ảnh RGB đã qua M2.
m4 = process_spatial(
    image=m3["rgb"],
    leaf_mask=m3["leaf_mask"],
    lesion_mask=m3["lesion_mask"],
    m03_report=m3,
    mode="adaptive",
)
print(m4["selected_filter"], m4["template_matches"], m4["review_required"])
```

Ảnh RGB uint8 tối thiểu 8×8. Hai mặt nạ bool có cùng hình học và vùng ứng viên phải nằm trong lá. Báo cáo cần đúng mã M3, phiên bản 2.0, khóa cấu hình, định danh, `mask_trusted` và `review_required`. Kiểm tra ảnh và mặt nạ nếu chúng có trong báo cáo. Dữ liệu lô dùng tệp xám M3 đã được kiểm tra bằng phép chuyển RGB của M1. Không truyền ảnh minh họa. Không dùng lớp bệnh. Không tính lại diện tích nghi bệnh.

Chế độ `adaptive` đánh giá M1 thích ứng và chuyển sang nghiên cứu khi nghi nhiễu. `research` dùng M1 nghiên cứu cho mọi ảnh. Chế độ nghiên cứu còn trả kết quả xoay, kèm đối chứng đa tỷ lệ ở `template_baseline`. Chỉ nhận `config=None` hoặc tài liệu trùng cấu hình khóa. Dữ liệu đầu vào được bảo toàn. Tra cứu kết quả ở `selected_parameters`, `noise_estimate`, `residual_noise`, `candidate_evaluations`, `rejection_reasons`, `quality_before`, `quality_after`, `color_preservation`, `edge_preservation`, `texture_preservation` và `timings`.

Giữ `data/template.png` trên máy dữ liệu. Sau khi tải mã về và có cây đầu ra M3, chạy `python -m experiments.m04.restore_template`. API thiếu mẫu vẫn đánh giá lọc và ghi `no_match` kèm cảnh báo. Đợt chạy lô yêu cầu mẫu khớp mã băm. Mẫu khác khóa gây lỗi, không tự động ghi đè.

## Hợp đồng tệp

Bảng `outputs/m04/m05_handoff.csv` có 2.152 dòng duy nhất theo `image_id`. Không suy đường dẫn từ tên ảnh thô.

| Cột | Cách đọc |
|---|---|
| `folder` | Dưới `outputs/m04`, đọc `04_spatial_clean.npy` bằng `np.load(..., allow_pickle=False)`. Kiểu uint8, kích thước 256×256. `04_rgb.png` cùng kích thước, chuyển BGR sang RGB nếu dùng OpenCV |
| `m1_report` | Dưới `outputs/m04`, trỏ `04_metrics.json` chứa hai hồ sơ M1 và khớp mẫu. Hộp (x,y,width,height) bắt đầu từ 0, góc trái trên, loại trừ cạnh phải và dưới |
| `m3_report` | Dưới `outputs/m03`, hồ sơ gốc của M3 |
| `leaf_mask`, `lesion_mask` | Dưới `outputs/m02`. Chỉ đọc, giữ nguyên tọa độ và định danh |
| `filter`, `kernel`, `parameters`, `alpha` | Tham số thực dùng. Giữ nguyên có cạnh 1 và α=0. Trường σ trống nếu bộ lọc không có tham số này |
| `noise_type`, `noise_estimate`, `residual_noise` | Loại nghi ngờ và hai ước lượng DCT. Chi tiết tỷ lệ cô lập nằm trong JSON và `noise_statistics.csv` |
| `blur`, `jpeg`, `mixed`, `periodic_noise` | Cờ M1 sau lọc, thông tin hỗn hợp từ M3, nhiễu tuần hoàn chưa đo ghi NA |
| `inherited_review`, `m4_review`, `review_required` | 518 ca kế thừa và 2 ca mâu thuẫn lịch sử, tổng 520 |
| `inspect_before_m5` | 520 ca nên kiểm tra trước khi biến đổi tiếp, gồm 518 ca kế thừa và 2 ca phát hiện mâu thuẫn sau chạy |

Khi `inspect_before_m5` đúng, giữ liên kết nguồn M3 để đối chiếu thủ công. Xem riêng `noise_uncertainty`, `processing_uncertainty`, `upstream_uncertainty` và `template_uncertainty`. Không dùng `no_match` để tạo mặt nạ hoặc suy ra lớp bệnh. Chỉ đề nghị phân tích nhiễu tuần hoàn khi có bằng chứng lặp có hướng. Phần xử lý tần số nằm ngoài M4.

## Kiểm tra sau chạy

Chạy `python tests/verify_m04.py` để đọc lại ảnh PNG qua Pillow, mảng, JSON, các trường liên kết, điểm Cosine và tái chạy API trên mẫu. Sau khi có các bảng nghiên cứu, chạy `python -m experiments.m04.finish` để xác nhận chia nguồn, đối chiếu danh sách kiểm tra và kết quả phát hành sau phủ quyết. Quy trình đầy đủ trong [thực nghiệm](EXPERIMENTS.md).

## Những trường bổ sung trong bản 2.0

`rgb_output` và `gray_output` tương đối với `outputs/m04`. `m1_report` trỏ đến JSON có `quality_before` và `quality_after`. `filter_policy=guarded` dùng bộ chọn đã nghiệm thu cùng quyền phủ quyết. `noise_type` là nhánh định tuyến, `diagnostic_noise_type` là chẩn đoán bổ sung. `noise_estimate` và `residual_noise` trong CSV dùng DCT vùng phẳng. `dct_global` giữ ước lượng toàn khung. `review_reasons` và `cross_module_conflict` bảo toàn hai ca lịch sử. Cờ `template_uncertainty` không tự thay mặt nạ hoặc trạng thái rà soát.

M5 cần đọc `m5_decision` trước. Với `review` cần đối chiếu ảnh M3 và vùng có nguy cơ mất kết cấu. Với `insufficient_evidence` chưa có căn cứ để lọc tần số. `periodic_noise` để trống vì M4 chưa đo phổ. Chỉ chuyển ứng viên sang đánh giá tần số nếu có bằng chứng bổ sung. Không suy ra ảnh hoàn hảo từ việc M4 giữ nguyên.
