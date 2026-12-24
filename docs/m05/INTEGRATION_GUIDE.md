# Hợp đồng M4 → M5 → M6

API chính thức nằm tại [modules/m05_frequency.py](../../modules/m05_frequency.py). Ví dụ khi có kết quả M4 trong bộ nhớ và hai mặt nạ từ M2.

```python
from modules.m05_frequency import process_frequency

out = process_frequency(
    image=m04["rgb"],
    leaf_mask=leaf_mask,
    lesion_mask=lesion_mask,
    m04_report=m04,
    mode="adaptive",
)
```

Ảnh đầu vào RGB uint8 H×W×3, hai mặt nạ bool H×W. Mọi điểm ứng viên phải thuộc lá. Hồ sơ cần `module="M4"`, `version="2.0"`, `config_sha256` đúng, `image_id`, `review_required` và `mask_trusted`. Dùng nguyên báo cáo để bảo toàn cờ lịch sử, cảnh báo mờ và mã băm. Khi đọc tệp, bổ sung `m5_decision` từ CSV bằng mã ảnh. Chế độ `research` thêm phổ bán kính, hướng và luôn gọi M1 nghiên cứu. Không sửa mảng hay ghi đĩa trong API.

## Đọc một bản ghi đã nghiệm thu

```python
from experiments.m05.data import rows, load
from modules.m05_frequency import process_frequency

row = next(rows().itertuples())
rgb, gray, leaf, candidate, report = load(row, full=True)
out = process_frequency(rgb, leaf, candidate, report)
print(out["selected_filter"], out["review_required"], out["recommendations"])
```

Mã đọc thuộc phần thực nghiệm. API sản xuất không nhập thư mục đó. `identity` giữ nguyên từng điểm RGB. Trạng thái `uncertain` báo chưa đủ bằng chứng phổ. `accepted` chỉ ứng viên đã qua kiểm tra. `rejected` ghi lý do từ chối. `review_required` là cờ độc lập phải giữ kể cả khi trạng thái khác.

## Bàn giao

`outputs/m05/m06_handoff.csv` có 2.152 mã ảnh duy nhất. Đọc cột mã dưới dạng chuỗi. Cột không đo ghi NA, không chuyển thành 0. Nối đường dẫn tương đối theo bảng.

| Cột | Gốc đường dẫn và cách dùng |
|---|---|
| rgb_output, gray_output | `outputs/m05`. RGB PNG, xám `05_freq_clean.npy` uint8 256×256, đọc với `allow_pickle=False` |
| spectrum_path | `outputs/m05`. Phổ lôgarit đầu vào để quan sát, không có pha |
| m1_report | `outputs/m05`. `05_metrics.json` chứa `quality_before` và `quality_after`, phiên bản M1, cờ và thước đo |
| m4_report, m3_report | `outputs/m04` và `outputs/m03` tương ứng |
| leaf_mask, lesion_mask | `outputs/m02`. Mặt nạ chỉ đọc, giải mã thành bool |
| template_coordinates | Tọa độ khớp mẫu M4 nếu có, không phải nhãn tổn thương |

`selected_filter`, `cutoff`, `order`, `notch` và `centers` mô tả phép đã áp dụng. `evidence` là danh sách đỉnh đủ điều kiện, `peak_count` đếm đỉnh thô. `prior_periodic` là dữ liệu M4 chưa đo. `residual_noise` là năng lượng đỉnh sau phép được chấp nhận, `spatial_residual` kế thừa M4. Không coi giá trị trống là sạch nhiễu.

**Thứ tự ưu tiên M6**. Giữ `review_required` và đọc `review_reasons` trước. Trong 520 ca hậu kiểm có 518 kế thừa M3 và hai bất đồng `cb183430d7d4a9dc`, `bb8afc21170d60d4`. Nếu có `periodic`, `spectral_uncertainty`, `ringing_risk`, `texture_risk`, cờ nhiễu, xung hay JPEG, đối chiếu vùng trước khi tăng cường. Xem `edge`, `texture`, `delta_ab`, `delta_e` và cảnh báo mờ `blur`. `decision_m6` có 520 `review` và 1.632 `preserve`. Một ca cần rà soát phổ đã nằm trong nhóm 520. Chưa có chỉ định tự động làm nét.

Kiểm tra lại bằng `python tests/verify_m05.py`. [Cách chạy và giới hạn](EXPERIMENTS.md).

## Bàn giao M6 và M7

M6 nhận `rgb` từ kết quả M5 cùng hai mặt nạ gốc M2. Cờ rà soát, bất định phổ,
cảnh báo mờ, rủi ro ringing/kết cấu hoặc nhiễu tuần hoàn sẽ chặn làm nét; thao
tác làm nét cũng mặc định tắt. Xem [API và giới hạn M6](../MODULE_06_ACCEPTANCE.md).
M7 nhận RGB và báo cáo M6, mã hóa PNG, giải mã lại và yêu cầu khớp từng pixel
trước khi trả kết quả. Xem [API M7](../MODULE_07_ACCEPTANCE.md).
