"""Đối chứng lịch sử chỉ dành cho kiểm thử và phân tích ngoài luồng M1."""
from __future__ import annotations

import cv2
import numpy as np
import pandas as pd

from modules import m01_quality as old
from modules._image import Image as RGB, Mask, check_image
from modules.m01_core import advanced_metrics as q
from modules.m01_core.mask_quality import leaf_status
from modules.m01_core.quality_policy import RULES
from . import calibration as cal

OUT = old.ROOT / "outputs/research/m01/v2"
SECOND = old.ROOT / "outputs/research/m02/v1"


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


def features(rgb: RGB, leaf: Mask | None = None, *, window: int = 32,
             detailed: bool = True) -> tuple[dict, dict]:
    """Đo ảnh gốc trước, sau đó bổ sung vùng lá nếu có. Không chạy M2."""
    y = old.rgb_to_gray(rgb)
    parts = q.derivatives(y/255.)
    result = q.profile(y, rgb, parts=parts)
    if leaf is not None:
        q.validate_mask(leaf, y.shape)
    status = leaf_status(leaf)
    result["mask_status"] = status
    result["leaf_area"] = float(leaf.mean()) if leaf is not None else None
    if status != "unavailable":
        info = (q.profile(y, rgb, leaf, parts) if detailed else q.focus(y, leaf, parts))
        result.update({"leaf_"+k: v for k, v in info.items()})
    else:
        result.update({"leaf_"+k: None for k in result if not k.startswith("leaf_") and k != "mask_status"})
    # Không dùng mặt nạ rỗng để suy luận toàn bộ lá tối.
    grids = q.maps(y, leaf if status != "unavailable" else None, window)
    result.update({"local_"+k: v for k, v in q.summarize(grids).items()})
    return result, grids


def sensitivity(y: RGB, leaf: Mask, original: dict) -> dict:
    """Độ lệch cực đại khi co, giãn bán kính 2 và dịch phải hai điểm."""
    q.validate_mask(leaf, y.shape)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    a = leaf.astype("uint8")
    shifted = np.zeros_like(leaf)
    shifted[:, 2:] = leaf[:, :-2]
    parts = q.derivatives(y/255.)
    changes = {}
    for variant, mask in [("erode", cv2.erode(a, k).astype(bool)),
                          ("dilate", cv2.dilate(a, k).astype(bool)), ("shift", shifted)]:
        info = q.focus(y, mask, parts)
        for key in ("mean", "variance", "entropy", "sharpness", "lap", "ten"):
            before, after = original.get("leaf_"+key), info[key]
            if before is not None and after is not None:
                changes[f"{variant}_{key}"] = abs(after-before)
    base = original.get("leaf_sharpness")
    deltas = [v for k,v in changes.items() if k.endswith("_sharpness")]
    changes["mask_delta"] = max(deltas)/base if base and len(deltas)==3 else None
    return changes


def regions(y: RGB, leaf: Mask, candidate: Mask) -> dict:
    """Entropy khối 16 × 16. Các đại diện màu và gân không phải nhãn chuẩn."""
    q.validate_mask(candidate, y.shape)
    q.validate_mask(leaf, y.shape)
    if (candidate & ~leaf).any():
        raise ValueError("Ứng viên ngoài lá")
    # Gờ sáng mảnh trong lá, dùng làm đại diện gân, không phải phân đoạn gân.
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7,7))
    ridge = cv2.morphologyEx(y, cv2.MORPH_TOPHAT, k)
    valid = cv2.erode(leaf.astype("uint8"), np.ones((13,13), np.uint8)).astype(bool)
    proxy = (ridge > np.quantile(ridge[valid], .90)) & valid if valid.any() else valid
    result = {}
    for key, region in {"background": ~leaf, "candidate": candidate, "ridge": proxy & ~candidate,
                        "remaining": leaf & ~candidate & ~proxy}.items():
        scores = []
        for r in range(0, y.shape[0], 16):
            for c in range(0, y.shape[1], 16):
                s = np.s_[r:r+16, c:c+16]
                v = y[s][region[s]]
                if v.size >= 16:
                    scores.append(q.entropy(v))
        result["block_entropy_"+key] = float(np.mean(scores)) if scores else None
        result["blocks_"+key] = len(scores)
    return result


def assess(rgb: RGB, params: dict, leaf: Mask | None = None) -> dict:
    """API ban đầu chỉ cần RGB và tham số. Có thể đo lại với mặt nạ sau M2."""
    check_image(rgb, rgb=True)
    values, grids = features(rgb, leaf, window=min(params["window"], *rgb.shape[:2]))
    if leaf is not None:
        values.update(sensitivity(old.rgb_to_gray(rgb), leaf, values))
    frame = pd.DataFrame([values]).fillna(value=np.nan)
    frame["leaf_sharpness"] = pd.to_numeric(frame.leaf_sharpness)
    flags = classify(frame, params).iloc[0].to_dict()
    if leaf is None:
        flags["mask"] = False
    return dict(metrics=values, grids=grids, flags=flags,
                scores=cal.score(frame, params).iloc[0].to_dict(),
                recommendation=recommend(flags))
