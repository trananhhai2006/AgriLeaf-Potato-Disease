"""Phép biến đổi điểm và mặt nạ M2. Không dùng nhãn bệnh hay ghi dữ liệu."""

from collections.abc import Callable
from numbers import Real
from typing import Literal

import cv2
import numpy as np
from numpy.typing import NDArray

from .._image import Image, Mask, check_image

GAMMAS = (0.3, 0.5, 0.7, 0.9, 1.0, 1.2, 1.5, 2.0, 2.5, 3.0)


def _number(x: Real) -> bool:
    return isinstance(x, Real) and not isinstance(x, (bool, np.bool_)) and np.isfinite(x)


def _limits(lo: float, hi: float, maximum: float) -> None:
    if not (_number(lo) and _number(hi) and 0 <= lo <= hi <= maximum):
        raise ValueError(f"Cần 0 ≤ cận dưới ≤ cận trên ≤ {maximum}")


def _byte(x: NDArray) -> Image:
    """Làm tròn nửa lên, sau khi chặn miền."""
    return np.floor(np.clip(x, 0, 255) + .5).astype(np.uint8)


def negative(a: Image) -> Image:
    """Âm bản 8 bit."""
    check_image(a)
    return 255 - a


def logarithm(a: Image) -> Image:
    """Ánh xạ logarit tự nhiên, cố định hai đầu 0 và 255."""
    check_image(a)
    return _byte(255 / np.log(256.) * np.log1p(a.astype(float)))


def gamma_correct(a: Image, gamma: float) -> Image:
    """Lũy thừa trên miền chuẩn hóa, gamma hữu hạn và dương."""
    check_image(a)
    if not _number(gamma) or gamma <= 0:
        raise ValueError("Gamma phải hữu hạn và lớn hơn 0")
    return _byte(255 * (a / 255.) ** gamma)


def endpoints(a: Image, low: float = 2, high: float = 98) -> tuple[float, float]:
    """Nội suy phân vị theo thứ hạng trên bảng tần số tích lũy."""
    check_image(a)
    _limits(low, high, 100)
    cumulative = np.cumsum(np.bincount(a.ravel(), minlength=256))
    ranks = np.array([low, high]) / 100 * (a.size - 1)
    left = np.floor(ranks).astype(int)
    u = np.searchsorted(cumulative, left, side="right")
    v = np.searchsorted(cumulative, np.ceil(ranks), side="right")
    p, q = u + (v - u) * (ranks - left)
    return float(p), float(q)


def stretch(a: Image, p: float, q: float) -> Image:
    """Kéo giãn theo hai mức xám đã tính trên ảnh, giữ nguyên nếu trùng."""
    check_image(a)
    _limits(p, q, 255)
    if p == q:
        return a.copy()
    return _byte(255 * (a.astype(float) - p) / (q - p))


def slicing(a: Image, low: int, high: int, kind: int = 1) -> Image:
    """Cắt khoảng đóng, loại 1 xóa nền, loại 2 giữ nền."""
    check_image(a)
    _limits(low, high, 255)
    if not all(isinstance(i, (int, np.integer)) and not isinstance(i, bool)
               for i in (kind, low, high)) or kind not in (1, 2):
        raise ValueError("Cận phải nguyên, loại phải là 1 hoặc 2")
    return np.where((a >= low) & (a <= high), np.uint8(255),
                    np.uint8(0) if kind == 1 else a)


def make_lut(transform: Callable[..., Image], *args: float) -> Image:
    """Tính trước 256 kết quả, tham số ảnh phải được xác định trước."""
    table = transform(np.arange(256, dtype=np.uint8)[None, :], *args)
    check_image(table)
    if table.shape != (1, 256):
        raise ValueError("Phép biến đổi phải bảo toàn kích thước")
    return table.ravel()


def apply_lut(a: Image, table: Image) -> Image:
    """Dùng mức xám làm chỉ số vào bảng."""
    check_image(a)
    if not isinstance(table, np.ndarray) or table.shape != (256,) or table.dtype != np.uint8:
        raise ValueError("Cần đúng 256 giá trị uint8")
    return table[a]


def rgb_gamma(rgb: Image, gamma: float) -> Image:
    """Đổi kênh Y trong YCrCb, giữ hai thành phần màu trước khi đổi ngược."""
    check_image(rgb, rgb=True)
    if _number(gamma) and gamma == 1:
        return rgb.copy()
    ycc = cv2.cvtColor(rgb, cv2.COLOR_RGB2YCrCb)
    ycc[:, :, 0] = apply_lut(ycc[:, :, 0], make_lut(gamma_correct, gamma))
    return cv2.cvtColor(ycc, cv2.COLOR_YCrCb2RGB)


def otsu(a: Image) -> int:
    """Tối đa hóa phương sai giữa hai lớp, lấy cực đại đầu tiên."""
    check_image(a)
    h = np.bincount(a.ravel(), minlength=256).astype(float)
    n = h.cumsum()
    total = (h * np.arange(256)).cumsum()
    den = n * (a.size - n)
    score = np.divide((a.size * total - n * total[-1])**2, den,
                      out=np.zeros_like(n), where=den > 0)
    return int(score.argmax())


def _kernel(size: int) -> Image:
    if type(size) is not int or size < 1 or size % 2 == 0:
        raise ValueError("Đường kính phải là số nguyên dương lẻ")
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))


def _check_mask(a: Mask) -> None:
    if not isinstance(a, np.ndarray) or a.ndim != 2 or not a.size or a.dtype != bool:
        raise ValueError("Cần mặt nạ logic hai chiều không rỗng")


def clean(mask: Mask, size: int, *, largest: bool = False, shape: str = "ellipse") -> Mask:
    """Mở rồi đóng, tùy chọn giữ thành phần 8 liên thông lớn nhất và lấp lỗ."""
    _check_mask(mask)
    _kernel(size)
    shapes = {"ellipse": cv2.MORPH_ELLIPSE, "rect": cv2.MORPH_RECT, "cross": cv2.MORPH_CROSS}
    if shape not in shapes:
        raise ValueError("Sai hình phần tử cấu trúc")
    k = cv2.getStructuringElement(shapes[shape], (size, size))
    opened = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_OPEN, k)
    closed = cv2.morphologyEx(opened, cv2.MORPH_CLOSE, k)
    if not largest or not closed.any():
        return closed.astype(bool)
    _, labels, stats, _ = cv2.connectedComponentsWithStats(closed, connectivity=8)
    main = labels == 1 + stats[1:, cv2.CC_STAT_AREA].argmax()
    return fill_holes(main)


def fill_holes(main: Mask) -> Mask:
    """Lấp miền bù không nối ra vành đệm ngoài bằng liên thông bốn hướng."""
    _check_mask(main)
    exterior = np.pad(main.astype(np.uint8), 1)
    cv2.floodFill(exterior, None, (0, 0), 2)
    return exterior[1:-1, 1:-1] != 2


def leaf_mask(rgb: Image, method: Literal["rgb", "hsv", "otsu"], threshold: int = 10,
              size: int = 5) -> Mask:
    """Tách lá từ chênh lục–lam, bão hòa hoặc ngưỡng Otsu tự động."""
    check_image(rgb, rgb=True)
    _limits(threshold, threshold, 255)
    r, g, b = cv2.split(rgb)
    diff = cv2.subtract(g, b)
    if method == "rgb":
        seed = diff > threshold
    elif method == "hsv":
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
        seed = (hsv[..., 1] > threshold) & (hsv[..., 0] <= 95) & (g > b)
    elif method == "otsu":
        seed = diff > otsu(diff)
    else:
        raise ValueError("Chọn rgb, hsv hoặc otsu")
    return clean(seed, size, largest=True)


def candidate_mask(rgb: Image, leaf: Mask, hue: tuple[int, int] = (0, 25),
                   sat: int = 35, value: int = 30, size: int = 3) -> Mask:
    """Tìm mảng nâu ấm trong lá, không suy ra bệnh từ nhãn."""
    check_image(rgb, rgb=True)
    _check_mask(leaf)
    if leaf.shape != rgb.shape[:2]:
        raise ValueError("Mặt nạ và ảnh khác kích thước")
    _limits(*hue, 179)
    _limits(sat, sat, 255)
    _limits(value, value, 255)
    h, s, v = cv2.split(cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV))
    seed = (h >= hue[0]) & (h <= hue[1]) & (s >= sat) & (v >= value)
    return clean(seed & leaf, size) & leaf


def severity(leaf: Mask, candidate: Mask) -> float | None:
    """Phần trăm diện tích nghi bệnh trong lá, không xác định nếu thiếu lá."""
    _check_mask(leaf)
    _check_mask(candidate)
    if candidate.shape != leaf.shape:
        raise ValueError("Kích thước mặt nạ không khớp")
    n = np.count_nonzero(leaf)
    return 100 * np.count_nonzero(leaf & candidate) / n if n else None


def overlay(rgb: Image, leaf: Mask, candidate: Mask) -> Image:
    """Viền lá xanh ngọc, chồng màu đỏ lên ứng viên, không sửa mảng gốc."""
    check_image(rgb, rgb=True)
    severity(leaf, candidate)
    if leaf.shape != rgb.shape[:2]:
        raise ValueError("Kích thước ảnh không khớp")
    out = rgb.copy()
    edge = leaf & ~cv2.erode(leaf.astype(np.uint8), _kernel(3)).astype(bool)
    out[edge] = (0, 230, 215)
    region = leaf & candidate
    out[region] = _byte(.45 * rgb[region] + .55 * np.array([255, 40, 20]))
    return out
