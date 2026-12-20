"""Cửa sổ trượt, cân bằng theo ô và nội suy song tuyến tính."""

import cv2
import numpy as np

from .._image import Image, Mask, check_image
from .histogram import valid


def sliding(y: Image, size: int, mask: Mask | None = None) -> Image:
    """Tính CDF tại tâm bằng đếm theo từng độ lệch, bộ nhớ O(HW)."""
    check_image(y)
    valid(mask, y.shape)
    if type(size) != int or size < 1 or size % 2 == 0 or size > 255:
        raise ValueError("Cửa sổ lẻ từ 1 đến 255")
    r = size // 2
    h, w = y.shape
    x = np.pad(y, r, mode="reflect")
    a = None if mask is None else np.pad(mask, r, mode="reflect")
    total = np.zeros(y.shape, np.int32)
    count = total.copy()
    for i in range(size):
        for j in range(size):
            q = x[i : i + h, j : j + w] <= y
            if a is None:
                count += q
            else:
                v = a[i : i + h, j : j + w]
                total += v
                count += q & v
    if a is None:
        total.fill(size**2)
    lut = np.floor(255 * count / np.maximum(total, 1) + 0.5).astype("uint8")
    return lut if mask is None else np.where(mask, lut, y)


def redistribute(counts: np.ndarray, limit: int) -> np.ndarray:
    """Cắt rồi chia đều và rải phần dư cách đều từ mức 0."""
    h = np.asarray(counts)
    if (
        h.ndim != 1
        or not h.size
        or h.dtype.kind not in "iu"
        or (h < 0).any()
        or type(limit) != int
        or limit < 1
    ):
        raise ValueError("Tần số hay ngưỡng cắt sai")
    a = np.minimum(h, limit).astype(np.int64)
    extra = int(h.sum()) - int(a.sum())
    q, r = divmod(extra, len(a))
    a += q
    if r:
        a[np.arange(r) * (len(a) // r)] += 1
    return a


def interpolate(y: Image, tables: np.ndarray, tile: tuple[int, int]) -> Image:
    """Trộn bốn ánh xạ tại cùng mức vào, ghim tọa độ ngoài các tâm biên."""

    def axes(n, step, k):
        pos = np.arange(n, dtype=np.float32) / step - 0.5
        i = np.floor(pos).astype(int)
        return i.clip(0, k - 1), (i + 1).clip(0, k - 1), (pos - i).astype("float32")

    u, v, fx = axes(y.shape[1], tile[1], tables.shape[1])
    i, j, fy = axes(y.shape[0], tile[0], tables.shape[0])

    def row(t):
        return (1 - fx) * tables[t[:, None], u, y] + fx * tables[t[:, None], v, y]

    return np.rint((1 - fy[:, None]) * row(i) + fy[:, None] * row(j)).clip(0, 255).astype("uint8")


def tiled(
    y: Image, grid: int, clip: float | None, mask: Mask | None = None, *, optimized: bool = False
) -> Image:
    """AHE nếu clip=None. Dùng OpenCV cho lưới không mặt nạ khi yêu cầu."""
    check_image(y)
    valid(mask, y.shape)
    if type(grid) != int or not 1 <= grid <= min(y.shape):
        raise ValueError("Lưới không hợp lệ")
    if clip is not None and (type(clip) not in (int, float) or not np.isfinite(clip) or clip <= 0):
        raise ValueError("Giới hạn phải dương")
    if optimized and mask is None:
        return cv2.createCLAHE(float(clip or 0), (grid, grid)).apply(y)
    h, w = y.shape
    pad = (
        ((0, 0), (0, 0))
        if h % grid == w % grid == 0
        else ((0, grid - h % grid), (0, grid - w % grid))
    )
    x = np.pad(y, pad, mode="reflect")
    a = None if mask is None else np.pad(mask, pad, mode="reflect")
    dh, dw = x.shape[0] // grid, x.shape[1] // grid
    tables = np.empty((grid, grid, 256), np.uint8)
    for i in range(grid):
        for j in range(grid):
            sl = np.s_[i * dh : (i + 1) * dh, j * dw : (j + 1) * dw]
            roi = x[sl].ravel() if a is None else x[sl][a[sl]]
            if not roi.size:
                tables[i, j] = np.arange(256)
                continue
            counts = np.bincount(roi, minlength=256)
            if clip is not None:
                counts = redistribute(counts, max(1, int(clip * roi.size / 256)))
            tables[i, j] = np.rint(counts.cumsum().astype("float32") * np.float32(255 / roi.size))
    result = interpolate(y, tables, (dh, dw))
    return result if mask is None else np.where(mask, result, y)
