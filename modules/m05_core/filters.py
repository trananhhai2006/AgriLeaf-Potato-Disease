"""Hàm truyền thực, chẵn theo tọa độ tần số tuần hoàn. Đơn vị chu kỳ/điểm ảnh."""

from functools import lru_cache
import numpy as np
from .fourier import pad, forward, invert


@lru_cache(12)
def grid(shape: tuple[int, int], bins=False):
    if len(shape) != 2 or min(shape) < 1:
        raise ValueError("Sai kích thước")
    fy, fx = [np.fft.fftshift(np.fft.fftfreq(n)) * (n if bins else 1.0) for n in shape]
    v, u = fy[:, None], fx[None, :]
    r = np.hypot(v, u)
    for a in (v, u, r):
        a.flags.writeable = False
    return v, u, r


def low(r, d0, family, order=2):
    if not np.isfinite(d0) or not 0 < d0 <= np.sqrt(0.5):
        raise ValueError("Sai tần số cắt")
    if type(order) != int or not 1 <= order <= 32:
        raise ValueError("Bậc không hợp lệ")
    if family == "ideal":
        return (r <= d0).astype(float)
    if family == "gaussian":
        return np.exp(-0.5 * (r / d0) ** 2)
    if family == "butterworth":
        with np.errstate(over="ignore"):
            return 1 / (1 + (r / d0) ** (2 * order))
    raise ValueError("Sai họ bộ lọc")


@lru_cache(16)
def transfer(shape, family, d0, order=2, high=False):
    h = low(grid(shape)[2], d0, family, order)
    if high:
        h = 1 - h
    h.flags.writeable = False
    return h


def notch(shape, centers, radius, family="gaussian", order=2):
    """Mỗi tâm (fy,fx) tạo cả cặp, dùng khoảng cách vòng kể cả tại Nyquist."""
    v, u, r = grid(shape)
    h = np.ones_like(r)
    unique = set()
    for cy, cx in centers:
        if (
            not np.isfinite([cy, cx]).all()
            or max(abs(cy), abs(cx)) > 0.5
            or np.hypot(cy, cx) <= radius
        ):
            raise ValueError("Tâm sai hoặc quá gần DC")
        for sign in (-1, 1):
            y, x = [(sign * f + 0.5) % 1 - 0.5 for f in (cy, cx)]
            key = round(y, 13), round(x, 13)
            if key in unique:
                continue
            unique.add(key)
            dy, dx = abs(v - y), abs(u - x)
            h *= 1 - low(
                np.hypot(np.minimum(dy, 1 - dy), np.minimum(dx, 1 - dx)), radius, family, order
            )
    # Tại đúng bán kính, sai số float có thể làm hai phép so sánh lệch một ULP.
    if family == "ideal":
        raw = np.fft.ifftshift(h)
        h = np.fft.fftshift(np.minimum(raw, np.roll(raw[::-1, ::-1], (1, 1), axis=(0, 1))))
    h[shape[0] // 2, shape[1] // 2] = 1
    return h


def band(shape, center, width, *, reject=True, angle=None):
    v, u, r = grid(shape)
    if not 0 < width < center <= 0.5:
        raise ValueError("Sai dải")
    z = np.exp(-0.5 * ((r - center) / width) ** 2)
    if angle is not None:
        z *= np.cos(np.arctan2(v, u) - angle) ** 8
        raw = np.fft.ifftshift(z)
        z = np.fft.fftshift((raw + np.roll(raw[::-1, ::-1], (1, 1), axis=(0, 1))) / 2)
    z[r == 0] = 0
    return 1 - z if reject else z


def six_steps(y, family, d0, order=2, high=False, padding="reflect", emphasis=None):
    a, crop = pad(y, padding)
    f = forward(a)
    h = transfer(a.shape, family, d0, order, high)
    if emphasis is not None:
        h = emphasis[0] + emphasis[1] * h
    g = h * f
    z, err = invert(g)
    return a, f, h, g, z, z[crop], err
