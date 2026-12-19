"""Đề xuất, không gọi bộ lọc, không sửa ảnh và không dùng nhãn bệnh."""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import m01_quality as old
from . import m01_quality_calibration as cal

# Thứ tự bảo vệ dữ liệu trước khi đề xuất tăng cường.
RULES = {
    "mask": ("Review", "Kiểm tra đường bao", "Mặt nạ thiếu, cực đoan hoặc nhạy với dịch biên",
             "Xác nhận vùng lá trước khi diễn giải chỉ số trong lá"),
    "severe_blur": ("Review", "Xem ảnh gốc, cân nhắc chụp lại", "Đuôi thiếu nét nghiêm trọng",
                    "Người đánh giá xác nhận còn đủ chi tiết"),
    "clipping": ("Review", "Kiểm tra mất chi tiết", "Tỷ lệ mức cực trị vượt mốc hiệu chuẩn",
                 "Phân biệt nền, bóng, điểm phản sáng và vùng mất chi tiết"),
    "color": ("Review", "Đối chiếu vật chuẩn nếu có", "Sắc độ Lab hoặc độ bão hòa ngoại lệ",
              "Không tự cân bằng trắng khi thiếu vật chuẩn"),
    "jpeg": ("Review", "Kiểm tra bản ít nén", "Bước nhảy biên khối 8 × 8 cao",
             "So sánh với ảnh trước nén nếu có"),
    "low_entropy": ("Review", "Kiểm tra phân bố mức", "Lượng thông tin thấp theo M1",
                    "Kiểm tra chi tiết thật trên phiến lá"),
    "dark": ("M2", "Thử Gamma < 1", "Độ sáng dưới ngưỡng M1",
             "Gần đích hơn, không sinh cờ mới hoặc tăng mất chi tiết sáng"),
    "bright": ("M2", "Thử Gamma > 1", "Độ sáng trên ngưỡng M1",
               "Gần đích hơn, không làm bệt vùng tối"),
    "low_contrast": ("M2/M3", "Thử kéo giãn hoặc cân bằng cục bộ có giới hạn",
                     "Phương sai thấp theo M1", "Tăng tương phản trong lá, kiểm tra hai đuôi"),
    "uneven": ("M3", "So sánh xử lý histogram cục bộ", "Chênh lệch sáng tần số thấp cao",
               "Giảm chênh sáng mà không xóa màu đốm"),
    "impulse": ("M4", "Thử lọc trung vị", "Điểm cực trị lệch lớn so với trung vị lân cận",
                "Giảm xung mà vẫn giữ đốm nhỏ"),
    "noise": ("M4", "Kiểm tra nhiễu Gaussian trước khi thử lọc Gaussian",
              "Phần dư vùng ít biến thiên và Haar cùng cao",
              "Giảm phần dư mà không mất gân và chi tiết bệnh"),
    "periodic": ("M5", "Phân tích miền tần số", "Có bằng chứng tuần hoàn bổ sung từ người dùng",
                 "Tìm đỉnh đối xứng, tránh triệt kết cấu tự nhiên"),
    "blur": ("M6", "Thử làm nét có kiểm soát", "Chỉ số thiếu nét vượt ngưỡng",
             "Gân rõ hơn, không tạo viền giả hoặc khuếch đại nhiễu"),
    "keep": ("Keep", "Giữ nguyên", "Không có chỉ báo vượt ngưỡng đã áp dụng",
             "Giữ ảnh nguồn và theo dõi nếu điều kiện chụp thay đổi"),
}
FLAGS = [k for k in RULES if k not in ("mask", "severe_blur", "keep", "periodic")]


def classify(df: pd.DataFrame, params: dict, method: str | None = None,
             offset: float = 0.) -> pd.DataFrame:
    """Cờ sàng lọc. Điểm tổng không tham gia quyết định."""
    method = method or params["method"]
    stats = params["stats"]
    risk = cal.blur_evidence(df, params)[method]
    f = pd.DataFrame(old.diagnose(df, params["v1"]), index=df.index)
    f["blur"] = risk > params["cuts"][method] + offset
    f["severe_blur"] = f.blur & (risk > params["severe"]) if method == params["method"] else False
    f["mask"] = ~cal.reliable(df, params)
    def high(key: str, tail: int = 95) -> pd.Series:
        return df[key] > stats[key][f"p{tail}"]
    f["noise"] = high("noise_flat") & high("noise_haar")
    f["impulse"] = high("impulse", 99)
    f["clipping"] = high("black", 99) | high("white", 99)
    f["uneven"] = high("illumination") & high("local_brightness_spread")
    f["color"] = ((cal.z(df,"lab_a",params).abs() > 3) |
                  (cal.z(df,"lab_b",params).abs() > 3) | high("saturation",99))
    f["jpeg"] = high("jpeg_grid",99)
    return f


def recommend(flags: dict, *, missing: bool = False) -> dict:
    """Luôn kèm điều kiện nghiệm thu từng bước. Không coi thứ tự là lệnh chạy."""
    unknown = set(flags)-RULES.keys()
    if unknown or not all(isinstance(v, (bool, np.bool_)) for v in flags.values()):
        raise ValueError("Cờ không hợp lệ")
    if flags.get("dark") and flags.get("bright"):
        raise ValueError("Cờ phơi sáng mâu thuẫn")
    issues = [k for k in RULES if flags.get(k) and k != "keep"]
    if missing and "mask" not in issues:
        issues.insert(0,"mask")
    if "severe_blur" in issues and "blur" in issues:
        issues.remove("blur")
    steps = []
    for i, key in enumerate(issues or ["keep"], 1):
        module, action, reason, accept = RULES[key]
        severity = "high" if key in ("severe_blur", "clipping") else "review" if module == "Review" else "moderate"
        steps.append(dict(order=i, issue=key, target=module, action=action, reason=reason,
                          acceptance=accept, severity="none" if not issues else severity,
                          confidence="Uncertain" if issues else "Screening only"))
    review = any(s["target"] == "Review" for s in steps)
    return dict(issues=issues, steps=steps, review_required=review, uncertain=bool(issues),
                state="Review Required" if review else "Uncertain" if issues else "Keep",
                noise_type="Uncertain", executed=False,
                fallback="Giữ ảnh gốc nếu chưa đạt điều kiện hoặc chưa được rà soát")
