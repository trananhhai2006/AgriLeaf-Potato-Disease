# Tổng hợp sàng lọc trực quan hàng loạt M1–M4 (2026-12-29)

Báo cáo này ghi nhận kết quả phiên sàng lọc trực quan **1 người** bằng công cụ gắn tag hàng loạt (`outputs/research/m01_m04_batch/index.html`, bị Git ignore) cho các mục M1–M4 từ gói ảnh PlantVillage `archive.zip`.

- **Tệp kết quả cục bộ (bị Git ignore):** `outputs/research/m01_m04_batch/m01_m04_batch_review_completed.csv`
- **SHA-256:** `f906c5077259671952159558fee329e6c2b05517aa418acbcda3c29214916455`
- **Độ phủ:** `930 / 930` mục duy nhất (`M1: 260/260`, `M2: 150/150`, `M3/M4: 520/520`), `0` trùng lặp, `0` bỏ trống.

> **Phạm vi và giới hạn:** Đây là sàng lọc nhanh theo nhóm/tag của **1 người đánh giá**, không thay thế đánh giá độc lập nhiều chuyên gia hoặc gán nhãn mặt nạ pixel (`IoU/Dice` ground truth) của M2. Các tệp ánh xạ mã ẩn (`m1_private_map.csv`, `m2_private_map.csv`) và CSV kết quả thô được giữ cục bộ, không đưa lên Git.

## 1. M1 · Chất lượng ảnh (chấm mù `260/260`)

Ẩn tên lớp PlantVillage và ẩn cờ máy khi chấm.

| Tổ hợp tag | Số ảnh |
|---|---:|
| `ok` | **207** |
| `low_contrast\|noise` | **36** |
| `blur\|dark\|noise` | **16** |
| `dark` | **1** |
| **Tổng có vấn đề chất lượng (người chấm)** | **53** |

**Đối chiếu với cờ máy (`assess_quality`):**

| So sánh | TP | FP | FN | TN | Nhận xét |
|---|---:|---:|---:|---:|---|
| Người gắn lỗi vs **bất kỳ cờ lẻ M1 nào** | 53 | 0 | 204 | 3 | Không bỏ sót ảnh lỗi trực quan, nhưng cờ lẻ rất nhạy (mẫu lấy ưu tiên ca có cờ). |
| Người gắn lỗi vs **`m1_review_required`** | 4 | 49 | 27 | 180 | Có sự lệch rõ giữa ngưỡng cờ tổng hợp `review_required` và cảm nhận trực quan. |

## 2. M2 · Mặt nạ lá và hiện diện tổn thương (mã ẩn `150/150`, `50/50/50`)

| Tổ hợp tag | Số ảnh |
|---|---:|
| `lesion_yes\|mask_ok` | **95** |
| `lesion_no\|mask_ok` | **54** |
| `mask_under` | **1** (`20d64cb8805f` · `Late_blight`) |

- Ghi chú riêng: `2d52e6e519a5` (`mask_ok|lesion_yes`) có ghi chú *"viền xanh không ôm cả tổn thương"*.
- **Đối chiếu hiện diện tổn thương (mức ảnh) với nhãn lớp PlantVillage:**
  - `Potato___Early_blight` (`50`): `50 mask_ok`, `50 lesion_yes`
  - `Potato___Late_blight` (`50`): `49 mask_ok`, `1 mask_under`, `45 lesion_yes`, `4 lesion_no`
  - `Potato___healthy` (`50`): `50 mask_ok`, `50 lesion_no`
  - Khớp mức hiện diện: **`145/150` (`96,7%`)**; tỷ lệ mặt nạ lá đạt theo mắt thường: **`149/150` (`99,3%`)**.
- **Không suy rộng:** Chưa có mặt nạ pixel vẽ tay nên **không** báo cáo IoU/Dice tổn thương chuyên gia.

## 3. M3/M4 · Rà soát kế thừa (`520/520` ca `review_required`)

| Tổ hợp tag | Số ca |
|---|---:|
| `ok_keep` | **327** |
| `noise_issue\|ok_keep` | **126** |
| `mask_issue\|noise_issue` | **25** |
| `mask_issue` | **21** |
| `blur_damage\|mask_issue` | **19** |
| `uncertain` (`"Mất viền"`) | **2** (`0f8ae878502c4422`, `70f435e48ef62f93`) |

**Phân bố theo lớp PlantVillage:**
- `Potato___Early_blight` (`166`): `160 ok_keep`, `4 mask_issue`, `2 uncertain`
- `Potato___Late_blight` (`269`): `208 ok_keep`, `66 noise_issue`, `61 mask_issue`, `19 blur_damage`
- `Potato___healthy` (`85`): `85 ok_keep` đồng gắn `85 noise_issue`

*(Ghi chú kỹ thuật: `126` ca được gắn đồng thời `noise_issue|ok_keep`, nghĩa là vẫn chấp nhận giữ nguyên ảnh nhưng lưu ý có nhiễu hạt nền/lá.)*
