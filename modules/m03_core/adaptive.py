"""Bảng lượng tử, cường độ và trường sáng. Không nhận ảnh đích hay nhãn bệnh."""

from functools import lru_cache
import cv2
import numpy as np
from .histogram import normalize
from .transforms import reference
from .._image import Image, Mask

ALPHAS = (0.0, 0.1, 0.15, 0.25, 0.35, 0.5, 0.65, 0.75, 1.0)


def bank_matrix(bank: list) -> np.ndarray:
    """Chuẩn hóa, không nhân trọng số cho phân bố lặp."""
    if not bank:
        raise ValueError("Ngân hàng trống")
    a = np.stack([normalize(x) for x in bank])
    if len(np.unique(a, axis=0)) != len(a):
        raise ValueError("Phân bố lặp")
    return a


@lru_cache(maxsize=8)
def _tables(rows: tuple) -> tuple:
    h = bank_matrix(rows)
    c = h.cumsum(axis=1)
    q = np.stack([np.searchsorted(t, np.arange(0.05, 1, 0.05)) for t in c])
    return h, c, q


def select_reference(bank: list, mode: str, p: np.ndarray) -> np.ndarray:
    """So sánh vị trí lượng tử, không khớp ba kênh màu riêng."""
    h, c, q = _tables(tuple(map(tuple, bank)))
    f = normalize(p).cumsum()
    if mode == "weighted":
        weights = 1 / (1 + np.abs(c - f).sum(axis=1))
        return np.average(h, weights=weights, axis=0)
    if mode == "quantile":
        return normalize(np.bincount(np.rint(np.median(q, axis=0)).astype(int), minlength=256))
    if mode == "nearest":
        return h[np.abs(c - f).sum(axis=1).argmin()].copy()
    if mode == "golden":
        return h[0].copy()
    return reference(bank, mode, p)


def soft_match(y: Image, mask: Mask, target: np.ndarray) -> Image:
    """Nội suy 19 mốc, giới hạn độ dốc và ngoại suy bằng dịch hằng."""
    p = normalize(np.bincount(y[mask], minlength=256))
    if np.count_nonzero(p) < 2:
        return y.copy()
    q = np.arange(0.05, 1, 0.05)
    s = np.searchsorted(p.cumsum(), q)
    t = np.searchsorted(normalize(target).cumsum(), q)
    x, ix = np.unique(s, return_index=True)
    u = np.arange(256)
    lut = u + np.interp(u, x, t[ix] - x)
    # Chặn sai phân quanh mốc trung vị để không phóng đại bậc lượng tử.
    k = s[len(s) // 2]
    curve = np.r_[0, np.cumsum(np.clip(np.diff(lut), 0.6, 1.6))]
    curve += lut[k] - curve[k]
    return cv2.LUT(y, np.rint(curve).clip(0, 255).astype("uint8"))


def regional(y: Image, leaf: Mask, candidate: Mask, grid: int = 6) -> Image:
    """Dịch trung vị từng vùng về trung vị chung, nội suy giữa tâm ô."""
    if not 1 <= grid <= min(y.shape):
        raise ValueError("Lưới không hợp lệ")
    keep = leaf & ~candidate
    if not keep.any():
        return y.copy()
    shifts = np.zeros((grid, grid), np.float32)
    target = np.median(y[keep])
    edges = [np.linspace(0, n, grid + 1, dtype=int) for n in y.shape]
    for i in range(grid):
        for j in range(grid):
            s = np.s_[edges[0][i] : edges[0][i + 1], edges[1][j] : edges[1][j + 1]]
            valid = keep[s]
            if valid.mean() >= 0.25:
                shifts[i, j] = target - np.median(y[s][valid])
    field = cv2.resize(shifts, y.shape[::-1], interpolation=cv2.INTER_LINEAR)
    return np.rint(y + field).clip(0, 255).astype("uint8")


def blend(
    rgb: Image, y: Image, enhanced: Image, alpha: float | np.ndarray, dark: bool = True
) -> Image:
    """Cộng cùng dịch chuyển cho ba kênh, chặn theo phần còn lại trong miền màu."""
    a = np.asarray(alpha, dtype=np.float32)
    if a.shape not in ((), y.shape) or not np.isfinite(a).all() or (a < 0).any() or (a > 1).any():
        raise ValueError("Cường độ trộn sai")
    if y.shape != enhanced.shape or y.shape != rgb.shape[:2]:
        raise ValueError("Kích thước không khớp")
    r, g, b = cv2.split(rgb)
    top = cv2.max(cv2.max(r, g), b).astype(np.int16)
    bottom = cv2.min(cv2.min(r, g), b).astype(np.int16)
    delta = (enhanced.astype(np.int16) - y) * a
    if dark:
        # Miền tối V ≤ 50 được bảo vệ hoàn toàn, chuyển mềm tới V = 115.
        u = np.clip((top.astype(np.float32) - 50) / 65, 0, 1)
        delta *= u * u * (3 - 2 * u)
    shift = np.clip(np.rint(delta).astype(np.int16), -bottom, 255 - top)
    return (rgb + shift[..., None]).astype(np.uint8)


def haar(y: Image, mask: Mask) -> float | None:
    """MAD hệ số Haar chéo trên các khối 2×2 hoàn toàn hợp lệ."""
    h, w = (n // 2 * 2 for n in y.shape)
    a = y[:h, :w].astype(np.int16)
    m = mask[:h, :w]
    pairs = a[::2] - a[1::2]
    ok = m[::2] & m[1::2]
    diff = (pairs[:, ::2] - pairs[:, 1::2])[ok[:, ::2] & ok[:, 1::2]]
    return float(np.median(np.abs(diff)) / (2 * 0.6745)) if diff.size else None
