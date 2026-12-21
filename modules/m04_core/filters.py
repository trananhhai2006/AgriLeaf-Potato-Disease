"""Các bộ lọc trên mức xám. Mặt nạ chỉ dùng khi quyết định trộn."""

import cv2
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from .._image import check_image, Image
from .convolution import size, pad, byte, kernel, separable


def median(y: Image, k: int = 3, border: str = "replicate", weighted: bool = False) -> Image:
    """Trung vị cửa sổ, tùy chọn tăng phiếu tâm thêm hai lần."""
    check_image(y)
    windows = sliding_window_view(pad(y, (size(k), k), border), (k, k))
    out = np.empty(windows.shape[:2], np.uint8)
    for i in range(0, len(out), 16):
        block = windows[i : i + 16]
        flat = block.reshape(*block.shape[:2], -1)
        if weighted:
            flat = np.concatenate(
                [flat, np.repeat(block[..., k // 2, k // 2, None], 2, axis=-1)], axis=-1
            )
        out[i : i + 16] = np.median(flat, axis=-1)
    return out


def bilateral(y: Image, k: int, color: float, space: float) -> np.ndarray:
    """Tự tính trọng số trên đĩa tròn giống OpenCV."""
    check_image(y)
    if min(color, space) <= 0 or not np.isfinite([color, space]).all():
        raise ValueError("Sigma sai")
    r = size(k) // 2
    z = pad(y.astype(float), (k, k), "reflect")
    total = np.zeros(y.shape)
    weight = total.copy()
    for i in range(k):
        for j in range(k):
            d = (i - r) ** 2 + (j - r) ** 2
            if d > r * r:
                continue
            u = z[i : i + len(y), j : j + y.shape[1]]
            w = np.exp(-0.5 * (d / space**2 + ((u - y) / color) ** 2))
            total += u * w
            weight += w
    return total / weight


def guided(y: Image, r: int, eps: float, guide: Image | None = None) -> np.ndarray:
    """Mô hình tuyến tính, epsilon trên miền 0–255 bình phương."""
    check_image(y)
    if type(r) != int or r < 1 or eps <= 0 or not np.isfinite(eps):
        raise ValueError("Tham số dẫn sai")
    guide = y if guide is None else guide
    check_image(guide)
    if y.shape != guide.shape:
        raise ValueError("Sai hình học")
    x = guide.astype("float32")
    p = y.astype("float32")

    def box(z):
        return cv2.boxFilter(z, -1, (2 * r + 1,) * 2, borderType=cv2.BORDER_REFLECT_101)

    mx = box(x)
    mp = box(p)
    a = (box(x * p) - mx * mp) / (np.maximum(0, box(x * x) - mx * mx) + eps)
    return box(a) * x + box(mp - a * mx)


def adaptive_median(y: Image, k: int = 7) -> Image:
    """Hai giai đoạn kiểm tra trung vị rồi kiểm tra tâm, tăng cửa sổ khi cần."""
    check_image(y)
    if size(k) < 3:
        raise ValueError("Cửa sổ tối thiểu 3")
    out = y.copy()
    pending = np.ones(y.shape, bool)
    for j in range(3, k + 1, 2):
        m = cv2.medianBlur(y, j)
        box = np.ones((j, j), np.uint8)
        lo = cv2.erode(y, box)
        hi = cv2.dilate(y, box)
        ok = (lo < m) & (m < hi)
        change = pending & ok & ((y == lo) | (y == hi))
        out[change] = m[change]
        pending &= ~ok
        if not pending.any():
            break
    out[pending] = m[pending]
    return out


def apply(
    y: Image,
    name: str,
    k: int = 3,
    sigma: float = 1.0,
    *,
    color: float = 35,
    space: float = 2,
    eps: float = 100,
    h: float = 12,
) -> Image:
    """Đối chứng OpenCV và các công thức đã kiểm tra trên ảnh uint8."""
    check_image(y)
    size(k)
    if name == "identity":
        return y.copy()
    if name in ("mean", "binomial", "gaussian"):
        v = kernel(name, k, sigma)
        return byte(separable(y, v, v, engine="opencv"))
    if k < 3:
        raise ValueError("Cần cạnh từ 3")
    if name == "median":
        return cv2.medianBlur(y, k)
    if name == "adaptive_median":
        return adaptive_median(y, k)
    if name == "weighted":
        return median(y, k, weighted=True)
    if name == "bilateral":
        if min(space, color) <= 0 or not np.isfinite([space, color]).all():
            raise ValueError("Tham số sai")
        # Một số đường SIMD uint8 cắt phần lẻ và trả 254 trên ảnh toàn 255.
        if y.min() == y.max():
            return y.copy()
        return cv2.bilateralFilter(y, k, color, space)
    if name == "guided":
        return byte(guided(y, k // 2, eps))
    if name == "nlm":
        return cv2.fastNlMeansDenoising(y, None, h, 3, 11)
    if name == "wiener":
        x = y.astype("float32")
        mu = cv2.blur(x, (k, k))
        var = np.maximum(0, cv2.blur(x * x, (k, k)) - mu * mu)
        return byte(mu + (x - mu) * np.maximum(0, 1 - sigma**2 / (var + 1e-6)))
    raise ValueError(name)
