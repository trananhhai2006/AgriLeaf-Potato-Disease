"""Xét ứng viên trên cùng vùng đo trước và sau."""

import numpy as np

from .._image import Image, Mask

from .histogram import summary, distribution
from .evaluation import span
from .transforms import reference


def profile(y: Image, mask: Mask, cfg: dict) -> dict:
    """Đo độ lệch so với vùng hiệu chuẩn. Không ép phân bố phải giống hệt."""
    d = summary(y, mask)
    if not d["n"]:
        return d
    p = distribution(y, mask)[1]
    target = reference(cfg["bank"], cfg["reference"], p)
    d["distance"] = float(np.abs((p - target).cumsum()).sum())
    d["light_span"] = span(y, mask)
    return d


def problems(d: dict, flags: dict, cfg: dict) -> list[str]:
    """Kích hoạt từ độ sáng, tương phản và chênh sáng theo ô."""
    issues = []
    if not d["n"]:
        return issues
    if not cfg["mean"][0] <= d["mean"] <= cfg["mean"][2] or flags["dark"] or flags["bright"]:
        issues.append("exposure")
    if d["rms"] < cfg["std"][0] or flags["low_contrast"]:
        issues.append("contrast")
    if flags["uneven"] or (d["light_span"] is not None and d["light_span"] > cfg["span"][2]):
        issues.append("lighting")
    return issues


def gains(d: dict, cfg: dict) -> dict:
    """Khoảng cách tới mốc giữa hoặc phần vượt quá dải điển hình."""
    return dict(
        exposure=abs(d["mean"] - cfg["mean"][1]),
        contrast=max(0.0, cfg["std"][1] - d["rms"]),
        lighting=max(0.0, (d["light_span"] or 0) - cfg["span"][1]),
    )


def suggest(flags: dict, review: bool) -> list[str]:
    """Bàn giao đề xuất, không tự thực thi M4."""
    notes = []
    if review:
        notes.append("Rà soát trước khi xử lý")
    if flags.get("impulse"):
        notes.append("M4 thử trung vị trên bản sao, kiểm tra đốm nhỏ")
    if flags.get("noise"):
        notes.append("M4 so sánh Gauss, nhị thức và lọc bảo toàn biên")
    if flags.get("blur") or flags.get("jpeg"):
        notes.append("Kiểm tra độ nét và vết khối trước khi làm trơn")
    if flags.get("clipping"):
        notes.append("Kiểm tra vùng cắt mức trên RGB gốc")
    return notes or ["Giữ nguyên, chưa có chỉ định lọc tự động"]
