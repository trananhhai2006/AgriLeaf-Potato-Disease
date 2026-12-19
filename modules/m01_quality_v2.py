"""M1 V2 độc lập với M2 khi chỉ đo toàn khung. Mặt nạ là đầu vào bổ sung."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from . import m01_quality as old
from . import m01_quality_metrics as q
from .m02_point_piecewise import Image as RGB, Mask, check_image

OUT = old.ROOT / "outputs/m01_v2"
SECOND = old.ROOT / "outputs/m02"


def image_id(name: str) -> str:
    """Mã mù để hiển thị khi rà soát, không chứa nhãn thư mục."""
    return sha256(("agrileaf-review-v2/"+name).encode()).hexdigest()[:16]


def load_mask(path: Path) -> Mask:
    """Đọc đúng mặt nạ nhị phân, không âm thầm chuyển ảnh đa mức."""
    with Image.open(path) as im:
        a = np.array(im)
    check_image(a)
    if not ((a == 0) | (a == 255)).all():
        raise ValueError("Mặt nạ không nhị phân")
    return a == 255


def leaf_status(mask: Mask | None) -> str:
    """Cảnh báo hình học kế thừa rà soát M2. Không phải xác suất đúng."""
    if mask is None or not mask.any():
        return "unavailable"
    if mask.all() or mask.mean() < .10 or not q.support(mask).any():
        return "uncertain"
    return "provisional"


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
    import pandas as pd
    from . import m01_quality_calibration as cal
    from . import m01_quality_policy as policy

    check_image(rgb, rgb=True)
    values, grids = features(rgb, leaf, window=min(params["window"], *rgb.shape[:2]))
    if leaf is not None:
        values.update(sensitivity(old.rgb_to_gray(rgb), leaf, values))
    frame = pd.DataFrame([values]).fillna(value=np.nan)
    frame["leaf_sharpness"] = pd.to_numeric(frame.leaf_sharpness)
    flags = policy.classify(frame, params).iloc[0].to_dict()
    if leaf is None:
        flags["mask"] = False
    return dict(metrics=values, grids=grids, flags=flags,
                scores=cal.score(frame, params).iloc[0].to_dict(),
                recommendation=policy.recommend(flags))
