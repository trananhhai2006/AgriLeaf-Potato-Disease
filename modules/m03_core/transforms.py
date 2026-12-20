"""Các đối chứng cường độ và chuyển đổi màu chỉ trong bộ nhớ."""

from __future__ import annotations
import cv2
import numpy as np

from .._image import Image, Mask, check_image
from ..m01_quality import rgb_to_gray
from .histogram import distribution, equal_lut, match_lut, normalize, valid
from .local import sliding, tiled

SPACES = {
    "Y": (cv2.COLOR_RGB2YCrCb, cv2.COLOR_YCrCb2RGB, 0),
    "L": (cv2.COLOR_RGB2LAB, cv2.COLOR_LAB2RGB, 0),
    "V": (cv2.COLOR_RGB2HSV, cv2.COLOR_HSV2RGB, 2),
}


def reference(bank: list, mode: str, p: np.ndarray) -> np.ndarray:
    """Chuẩn vàng, trung bình, trung vị, trung bình cắt ngọn hoặc gần nhất."""
    a = np.stack([normalize(v) for v in bank])
    if mode == "golden":
        return a[0]
    if mode == "mean":
        return a.mean(axis=0)
    if mode == "median":
        return normalize(np.median(a, axis=0))
    if mode == "robust":
        k = len(bank) // 5
        return normalize(np.sort(a, axis=0)[k : len(bank) - k].mean(axis=0))
    if mode == "nearest":
        return a[np.abs(np.cumsum(a - normalize(p), axis=1)).sum(axis=1).argmin()]
    raise ValueError("Loại tham chiếu không hợp lệ")


def channel(y: Image, method: str, cfg: dict, mask: Mask | None = None) -> Image:
    """Biến đổi một kênh. Mặt nạ chọn mẫu để tính phân bố."""
    check_image(y)
    valid(mask, y.shape)
    if method == "identity" or (mask is not None and not mask.any()):
        return y.copy()
    if method in ("equal", "match"):
        n, p, _ = distribution(y, mask)
        if np.count_nonzero(n) < 2:
            return y.copy()
        if method == "equal":
            lut = equal_lut(n)
        else:
            q = reference(cfg["bank"], cfg["reference"], p)
            lut = match_lut(p, q)
        return cv2.LUT(y, lut)
    if method == "local":
        return sliding(y, cfg["window"], mask)
    if method in ("clahe", "ahe"):
        return tiled(y, cfg["grid"], None if method == "ahe" else cfg["clip"], mask, optimized=True)
    raise ValueError("Phương pháp không hợp lệ")


def render(
    rgb: Image,
    method: str,
    cfg: dict,
    leaf: Mask,
    lesion: Mask,
    *,
    scope: str = "global",
    space: str = "safe",
    strength: float = 1.0,
) -> Image:
    """Tách miền tính phân bố và miền áp dụng. Giới hạn dịch sáng trong khối RGB."""
    check_image(rgb, rgb=True)
    valid(leaf, rgb.shape[:2])
    valid(lesion, rgb.shape[:2])
    if not 0 <= strength <= 1 or scope not in ("global", "lut", "hard", "soft", "other"):
        raise ValueError("Cường độ hoặc phạm vi không hợp lệ")
    if method == "identity" or strength == 0:
        return rgb.copy()
    sample = None if scope == "global" else leaf & ~lesion if scope == "other" else leaf
    alpha = np.float32(strength)
    if scope in ("hard", "soft", "other"):
        weight = leaf.astype("float32")
        if scope != "hard":
            weight = np.minimum(
                1.0, cv2.distanceTransform(leaf.astype("uint8"), cv2.DIST_L2, 5) / cfg["feather"]
            )
        alpha = alpha * weight

    def change(y):
        out = channel(y, method, cfg, sample)
        return np.rint(alpha * (out.astype("float32") - y)).astype(np.int16)

    if space == "safe":
        delta = change(rgb_to_gray(rgb))
        delta = np.clip(delta, -rgb.min(2).astype(np.int16), 255 - rgb.max(2).astype(np.int16))
        return (rgb + delta[..., None]).astype("uint8")
    if space == "gray":
        y = rgb_to_gray(rgb)
        return cv2.cvtColor((y + change(y)).astype("uint8"), cv2.COLOR_GRAY2RGB)
    if space == "RGB":
        return np.stack([(y + change(y)).astype("uint8") for y in cv2.split(rgb)], axis=2)
    if space not in SPACES:
        raise ValueError("Sai hệ màu")
    fwd, back, k = SPACES[space]
    x = cv2.cvtColor(rgb, fwd)
    delta = change(x[..., k])
    x[..., k] = (x[..., k] + delta).astype("uint8")
    return np.where((delta != 0)[..., None], cv2.cvtColor(x, back), rgb)
