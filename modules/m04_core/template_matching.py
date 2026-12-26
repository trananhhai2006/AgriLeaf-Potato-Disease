"""Khớp trên mức xám. Điểm (x,y) là góc trên trái, biên phải và dưới loại trừ."""

from __future__ import annotations

import cv2
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from .._image import Image, Mask, check_image


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    """Quy ước điểm bằng không khi một vector có chuẩn bằng không."""
    if a.shape != b.shape or not a.size:
        raise ValueError("Hai vector phải cùng hình học")
    x, y = a.astype(float).ravel(), b.astype(float).ravel()
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Vector không hữu hạn")
    d = np.linalg.norm(x) * np.linalg.norm(y)
    return float(np.clip(x @ y / d, -1, 1)) if d else 0.0


def similarity(y: Image, t: Image, method: str = "cosine", fast: bool = True) -> np.ndarray:
    """Điểm tại mọi cửa sổ hợp lệ. SSD và SAD là chi phí cần cực tiểu."""
    check_image(y)
    check_image(t)
    h, w = t.shape
    if h > len(y) or w > y.shape[1]:
        raise ValueError("Mẫu lớn hơn ảnh")
    if method not in ("cosine", "ncc", "zncc", "sad", "ssd"):
        raise ValueError(method)
    if fast and method != "sad":
        if method == "zncc" and t.min() == t.max():
            return np.zeros((len(y) - h + 1, y.shape[1] - w + 1), np.float32)
        mode = {"ssd": cv2.TM_SQDIFF, "zncc": cv2.TM_CCOEFF_NORMED}.get(method, cv2.TM_CCORR_NORMED)
        return cv2.matchTemplate(y, t, mode)
    windows = sliding_window_view(y, t.shape)
    scores = np.empty(windows.shape[:2])
    b = t.astype(float)
    if method == "zncc":
        b -= b.mean()
    for j, row in enumerate(windows):
        a = row.astype(float)
        if method in ("sad", "ssd"):
            scores[j] = np.sum(np.abs(a - b) if method == "sad" else (a - b) ** 2, axis=(1, 2))
        else:
            if method == "zncc":
                a -= a.mean((1, 2), keepdims=True)
            den = np.sqrt((a * a).sum((1, 2)) * (b * b).sum())
            scores[j] = np.divide((a * b).sum((1, 2)), den, where=den > 0, out=np.zeros_like(den))
    return scores


def iou(a: dict, b: dict) -> float:
    """Giao trên hợp của hai hộp, không dùng để chấm vùng bệnh."""
    d = [
        max(0, min(a[k] + a[s], b[k] + b[s]) - max(a[k], b[k]))
        for k, s in [("x", "width"), ("y", "height")]
    ]
    inter = d[0] * d[1]
    return inter / (a["width"] * a["height"] + b["width"] * b["height"] - inter)


def suppress(boxes: list[dict], threshold: float = 0.3, top: int = 3) -> list[dict]:
    """Loại các hộp đè lên hộp đã giữ có điểm cao hơn."""
    if top < 1 or not 0 <= threshold <= 1:
        raise ValueError("Sai điều kiện loại trùng")
    out = []
    for b in sorted(boxes, key=lambda v: (-v["zncc"], -v["similarity_score"])):
        if all(iou(b, x) <= threshold for x in out):
            out.append(b)
        if len(out) == top:
            break
    return out


def match(
    y: Image,
    t: Image,
    mask: Mask | None = None,
    *,
    scales: tuple = (0.75, 1.0, 1.25, 1.5),
    threshold: float = 0.7,
    min_cos: float = 0.8,
    top: int = 3,
    nms: bool = True,
) -> dict:
    """Kết hợp Cosine với điểm trừ trung bình để giảm khớp nhầm vùng nền sáng."""
    check_image(y)
    check_image(t)
    if mask is not None and (mask.dtype != bool or mask.shape != y.shape):
        raise ValueError("Sai mặt nạ")
    if (
        not len(scales)
        or not np.isfinite(scales).all()
        or min(scales) <= 0
        or not 0 <= threshold <= 1
        or not 0 <= min_cos <= 1
        or top < 1
    ):
        raise ValueError("Sai tham số khớp")
    peaks = []
    candidate = None
    best = 0.0
    score = 0.0
    integral = cv2.integral(mask.astype("uint8")) if mask is not None else None
    for scale in scales:
        h, w = [max(1, round(n * scale)) for n in t.shape]
        if h > len(y) or w > y.shape[1]:
            continue
        ref = cv2.resize(t, (w, h), interpolation=cv2.INTER_LINEAR)
        if ref.max() == ref.min():
            continue
        co = similarity(y, ref)
        z = similarity(y, ref, "zncc")
        if mask is None:
            r, c = map(int, np.unravel_index(z.argmax(), z.shape))
            if candidate is None or z[r, c] > candidate["zncc"]:
                candidate = {
                    "x": c,
                    "y": r,
                    "width": w,
                    "height": h,
                    "scale": scale,
                    "cosine": float(co[r, c]),
                    "zncc": float(z[r, c]),
                }
        ok = co >= min_cos
        if integral is not None:
            a = integral
            ok &= a[h:, w:] + a[:-h, :-w] - a[h:, :-w] - a[:-h, w:] >= 0.85 * h * w
        if not ok.any():
            continue
        score = max(score, float(co[ok].max()))
        z[~ok] = -2
        best = max(best, float(z.max()))
        iy, ix = np.where(
            (z >= threshold) & (z > 0) & (z == cv2.dilate(z, np.ones((3, 3), np.uint8)))
        )
        for j in np.argsort(-z[iy, ix], kind="stable")[: top * 4]:
            r, c = int(iy[j]), int(ix[j])
            peaks.append(
                {
                    "x": c,
                    "y": r,
                    "width": w,
                    "height": h,
                    "scale": scale,
                    "similarity_score": float(co[r, c]),
                    "zncc": float(z[r, c]),
                }
            )
    boxes = suppress(peaks, 0.3 if nms else 1, top)
    details = {}
    if mask is None:
        reason = (
            "constant_template"
            if candidate is None
            else "below_zncc"
            if candidate["zncc"] < threshold
            else "below_cosine"
            if candidate["cosine"] < min_cos
            else "zero_response"
            if candidate["zncc"] <= 0
            else "accepted"
        )
        details = {
            "candidate": candidate,
            "reason": reason,
            "thresholds": {"zncc": threshold, "cosine": min_cos},
        }
    return dict(
        **details,
        status="match" if boxes else "no_match",
        matches=boxes,
        peak_zncc=best,
        peak_cosine=score,
    )
