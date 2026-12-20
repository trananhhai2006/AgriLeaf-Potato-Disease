# API M2 và hợp đồng dữ liệu cho M3

```python
from modules.m01_quality import image_paths, read_rgb
from modules.m02_point_piecewise import process_image

rgb = read_rgb(image_paths()[0])
result = process_image(image=rgb, mode="adaptive")
if result["review_required"]:
    print(result["uncertainty"])
print(result["gamma"], result["severity_pct"], result["m03"])
```

Hàm nhận mảng RGB ba kênh `uint8` từ 8×8, không nhận BGR. Kích thước đã kiểm chứng trên bộ ảnh thật là 256×256. Tùy chọn `image_id` chỉ dùng để nhận diện, mặc định băm nội dung. `config=None` đọc cấu hình đã khóa. Chế độ `adaptive` sàng lọc, `research` luôn gọi hồ sơ M1 nghiên cứu. API không ghi tệp và không thay đổi mảng đầu vào. M2 gọi M1 một chiều. Các tên phép điểm cũ được giữ cho thực hành và kiểm thử.

## Đọc dữ liệu lô

Tra `image_id` và `folder` trong `outputs/m02/m03_handoff.csv`. Ghép với gốc `outputs/m02`. Đối chiếu cấu hình và `verification.json` trước khi dùng. Bảy tệp tương ứng một nguồn.

| Tệp | Trường API | Ý nghĩa |
|---|---|---|
| `02_photo.npy` | `gray` | Xám 8 bit sau hiệu chỉnh, nạp bằng `np.load(path, allow_pickle=False)` |
| `02_rgb.png` | `rgb` | Ảnh màu sau lựa chọn Gamma. Đổi BGR sang RGB nếu đọc bằng OpenCV |
| `02_roi_mask.png` | `roi_mask` | Cắt mức xám [33,78], có thể gồm nền |
| `02_leaf_mask.png` | `leaf_mask` | Mặt nạ lá, dùng kèm trạng thái |
| `02_disease_candidate_mask.png` | `lesion_mask` | Ứng viên trên màu gốc, nằm trong lá |
| `02_overlay.png` | `overlay` | Lớp màu để xem, không dùng làm dữ liệu tính toán |
| `02_metrics.json` | các trường báo cáo | M1 trước/sau, Gamma, cờ, diện tích từng vùng, lý do và thời gian |

Mặt nạ trong bộ nhớ là logic. PNG một kênh dùng 0/255. `severity_pct` có thể là `null`. Kết quả M1 trong `m1_before` và `m1_after` gồm `quality_metrics`, `policy_flags` và khuyến nghị. Chỉ số chưa đo là giá trị thiếu. `proposal_metrics` mô tả ảnh thử, kể cả khi bị từ chối. `gamma` mới là giá trị đã áp dụng. Tổng hợp mười mức trong `gamma_experiments.csv`.

## Điều kiện bàn giao

- Đọc `m03_audit.csv` trước khi xử lý hàng loạt. 483 mã cần kiểm tra gồm 390 yêu cầu trực tiếp, các bất đồng lớn với tham khảo và ảnh mất toàn bộ ứng viên V1, có giao nhau. Đây là hậu kiểm trên dữ liệu cũ. API trên ảnh mới không cần V1 hay ảnh tham khảo.
- Khi `review` hoặc mặt nạ `uncertain`, giữ bản màu và xem lại đường bao trước khi đo cục bộ. Trạng thái `provisional` chỉ cho phép sử dụng tạm. Đặc biệt không dùng kết quả khi đã biết có bất đồng lớn mà chưa kiểm tra.
- Nếu `keep` và không có cờ bổ sung, giữ nguyên. `contrast_check` yêu cầu kiểm tra tương phản, `local_check` gợi ý khảo sát sáng không đều. Cờ `uneven` có thể đi cùng yêu cầu rà soát ưu tiên cao hơn.
- Đối chiếu `clipping`, `noise`, `impulse`, `blur`, `dark` và `bright`. Không lặp Gamma hay tăng tương phản ở vùng đã bão hòa. Không suy ra ảnh rõ chỉ từ độ dốc cao. Giữ RGB gốc để đối chiếu mô nâu, vàng, tối. Đo trước và sau trên cùng điểm lá với cùng cấu hình M1. Từ chối khi tăng cắt mức, nhiễu, biến dạng sắc hoặc làm mất biên ngoài giới hạn đã nêu trong [quy tắc](ALGORITHMS.md).

Chưa triển khai phép xử lý biểu đồ mức xám của M3.
