# Bàn giao M1 V2.1 cho M2 V2

**Phạm vi.** Ví dụ dưới dùng mặt nạ V1 trong kho đối chứng. Với M2 hiện tại, xem [hợp đồng mới](../m02/INTEGRATION_GUIDE.md).

## Gọi từ Python

```python
from modules.m01_quality import SOURCE, ROOT, read_rgb, image_id, load_mask, assess_quality

SECOND = ROOT / "outputs/research/m02/v1"
path = sorted(SOURCE.glob("*/*"))[0]
name = path.relative_to(SOURCE).as_posix()
uid = image_id(name)
rgb = read_rgb(path)
initial = assess_quality(rgb, image_id=uid)
leaf = load_mask(SECOND / name / "02_leaf_mask.png")
detail = assess_quality(rgb, leaf, "research", image_id=uid)
```

Dùng `assess_quality(image, leaf_mask=None, mode="adaptive", config=None)` với RGB dạng uint8 và mặt nạ logic cùng kích thước. Có thể truyền thêm `image_id` và `mask_trusted` bằng tên. Đo đầu vào không cần kết quả của M2. Nếu đã có mặt nạ, đánh giá bổ sung trên RGB gốc. Không gọi M2 từ M1. [Cấu hình rút gọn](../../configs/m01_quality.json) chứa các hệ số được dùng, các mốc V2 cần thiết và mã băm 116 mặt nạ, không chứa đường dẫn ảnh hay phiếu. Có thể gọi API bằng cấu hình đóng gói khi chưa chạy thí nghiệm. API mặc định kiểm tra cấu hình đóng gói theo SHA-256 và không tra bảng thực nghiệm.

| Trường | Cách dùng |
|---|---|
| `quality_metrics` | Dùng μ, phương sai, lượng tin, G và hai tỷ lệ cực trị. Chế độ nghiên cứu bổ sung `leaf`, `global`, `maps` khi có vùng hợp lệ |
| `mask_status` | `provisional` là dùng tạm. `uncertain` và `unavailable` yêu cầu dùng toàn khung và kiểm tra trước khi suy ra chất lượng trong lá |
| `quality_flags`, `degradation_scores` | Tín hiệu nghiên cứu và điểm liên tục. Không lấy điểm mờ, nhiễu hoặc JPEG riêng làm kết luận |
| `policy_flags` | Cờ dùng cho điều phối. JPEG dựa trên mức nhảy khối P99 V2 |
| `uncertainty`, `review_required` | Đọc lý do, trường chưa đo và nhu cầu xem lại. Thiếu phép đo không được thay bằng 0 |
| `recommendations` | Danh sách có thứ tự, đích, hành động, lý do, điều kiện. `executed=false` cho mọi bước |
| `activated`, `methods`, `evidence` | Giải thích nhánh đã tính, điểm và ngưỡng. Dùng khi phân tích bất đồng |
| `quality_score` | Luôn để trống trong V2.1. Không sử dụng làm mục tiêu tối ưu |

## Hồ sơ bàn giao cục bộ

Báo cáo mới nằm tại `outputs/m01/assessment/`. Gọi `python -m experiments.m01.run` để tạo lại. Danh sách `m02_handoff.csv` mới cho biết mã ảnh và trạng thái mặt nạ. Để đọc thêm bốn cột nguyên nhân và các đối chứng chi tiết trong `outputs/research/m01/v21/`, ghép theo `image_id`, kiểm tra đường dẫn tương đối `image` trước khi đọc.

- `m02_handoff.csv` chứa 116 mặt nạ với bốn cột vấn đề, diện tích và độ nhạy. Giữ nguyên năm trường hợp hình học cực đoan để so sánh.
- `review_queue.csv` chứa 326 ca cần rà soát kỹ thuật. `late_blight_blur.csv` giữ 103 ca V1 nghi mờ trong lớp mốc sương. Tránh bỏ qua ca V1 nghi mờ chỉ vì V2.1 im lặng.
- `reports.jsonl` có 2.152 báo cáo theo ảnh. `recommendations.csv` chứa mỗi bước một hàng. `disagreements.csv` so tín hiệu thô với V2. `failure_cases.csv` chỉ liệt kê bất đồng với can thiệp giả lập.
- Giữ riêng [phiếu mù](../../experiments/m01/review_widget.py) và danh sách 260 mã V2. Không dùng hàng đợi kỹ thuật để tự điền nhãn.

## Quy tắc thử hiệu chỉnh

1. **Khóa đối chứng.** Giữ nguyên RGB, mã, cấu hình, phạm vi và mặt nạ so sánh cho mỗi cặp. Khi thay mặt nạ, ghi hai phép thử riêng để tránh gộp thay đổi hình học và ánh sáng.
2. **Chọn ứng viên.** Dưới mốc tối M1, thử Gamma dưới 1. Trên mốc sáng, thử Gamma trên 1. Luôn có ứng viên Gamma bằng 1. Nếu hai phép đo trong lá và toàn khung bất đồng, xem bản đồ và đường bao. Không dùng ngưỡng toàn khung như ngưỡng lá đã xác nhận.
3. **Kiểm tra trước.** Khi mờ kèm nhiễu, dùng chế độ nghiên cứu để đọc đủ bằng chứng. Gamma có thể làm hạt rõ hơn. Đánh giá thứ tự trên bản sao khi các module liên quan sẵn sàng. Không thay thứ tự bắt buộc hoặc tự chạy làm nét. Với mờ nặng, xem xét chụp lại.
4. **Đánh giá sau.** Đối chiếu độ sáng so với đích hiệu chuẩn M2, phương sai trong lá, tỷ lệ 0, 255, gần biên, G, MAD và màu ở cùng tọa độ. Đọc cả dấu thay đổi của màu Lab và tỷ số kênh. Không tự cân bằng trắng. Không coi tăng G hay lượng tin tự thân là cải thiện.
5. **Chấp nhận có điều kiện.** Ưu tiên ứng viên giảm sai lệch sáng, không sinh cờ nghiêm trọng, không làm tăng bão hòa tại vùng quan tâm và vẫn giữ ranh giới đốm cùng màu lá. Nếu không chứng minh được lợi ích, chọn ảnh gốc. Từ chối hoặc chuyển kiểm tra khi xuất hiện mảng bệt, đổi màu tổn thương, mất gân, khuếch đại nhiễu hoặc mặt nạ không ổn định. Các ngưỡng dung sai màu cần thiết kế trên tập hiệu chuẩn M2 V2 trước khi đánh giá giữ riêng.

Chế độ nhanh dùng để xem trước. Chế độ thích ứng phù hợp sàng lọc. Dùng chế độ nghiên cứu khi so ứng viên cuối hoặc khi nhiễu nhẹ có thể làm đổi quyết định. Không coi đây là điều phối đã xác nhận từ đầu tới cuối.
