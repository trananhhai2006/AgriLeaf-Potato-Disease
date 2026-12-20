"""Xét ứng viên trên cùng vùng đo trước và sau."""

import numpy as np

from .._image import Image, Mask
from .. import m01_quality as m
from .histogram import summary, distribution
from .evaluation import span, compare
from .transforms import render, reference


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


def screen(
    rgb: Image, mask: Mask, lesion: Mask, before: dict, issues: list, cfg: dict
) -> tuple[list, dict]:
    """Xếp hạng cải thiện tương đối, từ chối riêng từng điều kiện an toàn."""
    rows = []
    candidates = {}
    old = gains(before, cfg)
    for method in cfg["methods"]:
        if method == "equal" and "contrast" not in issues:
            continue
        if method.endswith("clahe") and issues == ["exposure"]:
            continue
        leaf = method == "leaf_clahe"
        z = render(
            rgb,
            "clahe" if leaf else method,
            cfg,
            mask,
            lesion,
            scope="soft" if leaf else "lut" if method == "match" else "global",
            strength=cfg["strength"],
        )
        d = profile(m.rgb_to_gray(z), mask, cfg)
        new = gains(d, cfg)
        benefit = {k: (old[k] - new[k]) / max(old[k], 1.0) for k in issues}
        reasons = []
        if max(benefit.values()) <= 0 or sum(benefit.values()) <= 0:
            reasons.append("no_gain")
        if any(new[k] > old[k] + 1 for k in issues):
            reasons.append("conflict")
        if d["distance"] >= before["distance"] and (
            "lighting" not in issues
            or new["lighting"] >= old["lighting"]
            or d["rms"] < before["rms"]
        ):
            reasons.append("distribution")
        metrics = {}
        if not reasons:
            metrics = compare(rgb, z, mask, lesion)
            for key, limit in cfg["max"].items():
                if metrics[key] is not None and metrics[key] > limit:
                    reasons.append(key)
            for key, limit in cfg["min"].items():
                if metrics[key] is not None and metrics[key] < limit:
                    reasons.append(key)
        score = float(np.mean(list(benefit.values())))
        rows.append(dict(method=method, benefit=score, profile=d, reasons=reasons, metrics=metrics))
        if not reasons:
            candidates[method] = z
    rows.sort(key=lambda r: -r["benefit"])
    return rows, candidates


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
