"""Các phép đo không cần nhãn. Cường độ và biên độ nhiễu dùng miền [0,1]."""

from __future__ import annotations

import cv2
import numpy as np
from numpy.typing import NDArray

from . import basic_metrics as basic
from .._image import Image, Mask, check_image

Array = NDArray[np.float64]
Values = dict[str, float | None]
LAPLACE = np.array([[0., 1, 0], [1, -4, 1], [0, 1, 0]])
# Tích chập thực sự lật nhân. Chọn hướng dấu trùng phép tương quan của OpenCV.
SOBEL = np.array([[1., 0, -1], [2, 0, -2], [1, 0, -1]])
BORDER = cv2.BORDER_REFLECT_101
MAD_SCALE = .6744897501960817


def validate_mask(mask: Mask, shape: tuple[int, ...]) -> None:
    """Không chấp nhận mảng mức xám thay thế mặt nạ logic."""
    if not isinstance(mask, np.ndarray) or mask.dtype != bool or mask.shape != shape:
        raise ValueError("Cần mặt nạ bool cùng kích thước ảnh xám")


def convolve(x: Array, kernel: Array) -> Array:
    """Tích chập 3 × 3 NumPy, phản chiếu không lặp điểm biên."""
    if x.ndim != 2 or not x.size or kernel.shape != (3, 3):
        raise ValueError("Cần ảnh hai chiều và nhân 3 × 3")
    if not np.isfinite(x).all() or not np.isfinite(kernel).all():
        raise ValueError("Giá trị không hữu hạn")
    windows = np.lib.stride_tricks.sliding_window_view(np.pad(x, 1, mode="reflect"), (3, 3))
    return np.einsum("ijkl,kl->ij", windows, kernel[::-1, ::-1])


def derivatives(x: Array, fast: bool = True) -> tuple[Array, Array, Array]:
    """Trả về Laplacian, Sobel ngang và dọc theo cùng quy ước."""
    if not fast:
        return tuple(convolve(x, k) for k in (LAPLACE, SOBEL, SOBEL.T))
    return (cv2.Laplacian(x, cv2.CV_64F, ksize=1, borderType=BORDER),
            cv2.Sobel(x, cv2.CV_64F, 1, 0, ksize=3, borderType=BORDER),
            cv2.Sobel(x, cv2.CV_64F, 0, 1, ksize=3, borderType=BORDER))


def support(mask: Mask) -> Mask:
    """Chỉ giữ tâm có đủ lân cận trong lá sau phản chiếu ở mép khung."""
    return cv2.erode(mask.astype(np.uint8), np.ones((3, 3), np.uint8),
                     borderType=BORDER).astype(bool)


def mad(x: Array) -> float:
    """Độ lệch tuyệt đối trung vị quanh trung vị."""
    return float(np.median(np.abs(x-np.median(x))))


def entropy(a: Image) -> float:
    """Entropy Shannon từ đúng 256 mức, bỏ ô tần suất 0."""
    h = np.bincount(a.ravel(), minlength=256)
    q = h[h > 0] / a.size
    return float(-(q*np.log2(q)).sum())


def haar_noise(x: Array, mask: Mask) -> float | None:
    """MAD hệ số Haar chéo trực chuẩn trên khối 2 × 2 hợp lệ."""
    h, w = (d//2*2 for d in x.shape)
    a = x[:h, :w]
    m = mask[:h, :w]
    inside = m[::2, ::2] & m[::2, 1::2] & m[1::2, ::2] & m[1::2, 1::2]
    hh = (a[::2, ::2]-a[::2, 1::2]-a[1::2, ::2]+a[1::2, 1::2])/2
    return mad(hh[inside])/MAD_SCALE if inside.sum() >= 4 else None


def light_field(x: Array, mask: Mask, width: int = 65) -> Array:
    """Trường tần số thấp bằng trung bình có chuẩn hóa trọng số vùng hợp lệ."""
    weight = mask.astype(float)
    box = (width, width)
    den = cv2.boxFilter(weight, -1, box, borderType=BORDER)
    num = cv2.boxFilter(x*weight, -1, box, borderType=BORDER)
    return np.divide(num, den, out=np.full_like(x, np.nan), where=den > 0)


def color(rgb: Image, mask: Mask) -> Values:
    """Tóm tắt RGB, HSV và CIELAB. Không ước lượng màu trắng chuẩn."""
    check_image(rgb, rgb=True)
    validate_mask(mask, rgb.shape[:2])
    keys = ("red", "green", "blue", "hue_deg", "saturation", "value", "lab_l", "lab_a", "lab_b")
    if not mask.any():
        return dict.fromkeys(keys)
    pixels = rgb[mask].reshape(-1, 1, 3)
    r, g, b = pixels.mean(axis=(0, 1))/255.
    hsv = cv2.cvtColor(pixels, cv2.COLOR_RGB2HSV).reshape(-1, 3)
    angles = hsv[:, 0] * (np.pi/90)
    vector = (hsv[:, 1]*np.exp(1j*angles)).mean()
    hue = float(np.degrees(np.angle(vector)) % 360) if abs(vector) > 1e-8 else None
    l, a, z = cv2.cvtColor(pixels, cv2.COLOR_RGB2LAB).mean(axis=(0, 1))
    return dict(zip(keys, (r, g, b, hue, hsv[:, 1].mean()/255, hsv[:, 2].mean()/255,
                           l*100/255, a-128, z-128)))


def focus(gray: Image, mask: Mask, parts: tuple | None = None) -> Values:
    """Đo G theo M2, hai toán tử 3 × 3 chỉ trên tâm hợp lệ."""
    check_image(gray)
    validate_mask(mask, gray.shape)
    keys = ("mean", "variance", "entropy", "sharpness", "rms", "lap", "ten", "g_norm",
            "lap_norm", "ten_norm")
    if not mask.any():
        return dict.fromkeys(keys)
    x = gray/255.
    xx = x[mask]
    # Trên hằng số như 120/255, sai số cộng dồn có thể làm std khác 0.
    sd = 0. if xx.min() == xx.max() else float(xx.std())
    dx, dy = basic.gradients(x)
    dx[:-1] *= mask[1:]
    dy[:, :-1] *= mask[:, 1:]
    g = float(np.sqrt(dx[mask]**2+dy[mask]**2).mean())
    lap, gx, gy = derivatives(x) if parts is None else parts
    valid = support(mask)
    l = float(lap[valid].var()) if valid.any() else None
    t = float((gx[valid]**2+gy[valid]**2).mean()) if valid.any() else None
    return dict(zip(keys, (float(xx.mean()), sd**2, entropy(gray[mask]), g, sd, l, t,
                           g/sd if sd else None, l/sd**2 if sd and l is not None else None,
                           t/sd**2 if sd and t is not None else None)))


def profile(gray: Image, rgb: Image | None = None, mask: Mask | None = None,
            parts: tuple | None = None) -> Values:
    """Đo toàn khung đúng V1 hoặc đo bổ sung trên vùng lá."""
    check_image(gray)
    whole = mask is None
    if whole:
        mask = np.ones(gray.shape, bool)
    validate_mask(mask, gray.shape)
    x = gray/255.
    parts = derivatives(x) if parts is None else parts
    data = focus(gray, mask, parts)
    if whole:
        data.update(basic.measure(gray))
    if rgb is not None:
        data.update(color(rgb, mask))
    extra = ("black", "white", "shadow", "highlight", "noise_hp", "noise_mad",
             "noise_haar", "noise_flat", "impulse", "illumination", "jpeg_grid")
    data.update(dict.fromkeys(extra))
    if not mask.any():
        return data
    values = gray[mask]
    field = light_field(x, mask)
    data.update(black=(values == 0).mean(), white=(values == 255).mean(),
                shadow=(values <= 5).mean(), highlight=(values >= 250).mean(),
                illumination=float(np.ptp(np.percentile(field[mask], [5, 95]))),
                noise_haar=haar_noise(x, mask))
    valid = support(mask)
    if valid.sum() >= 4:
        lap, gx, gy = parts
        residual = lap[valid]/np.sqrt(20.)
        energy = (gx**2+gy**2)[valid]
        # Chỉ dùng điểm trong mặt nạ. Vùng ít biến thiên vẫn có thể có kết cấu.
        quiet = energy <= np.quantile(energy, .25)
        med = cv2.medianBlur(gray, 3)
        impulse = ((gray == 0) | (gray == 255)) & (np.abs(x-med/255.) > .25)
        data.update(noise_hp=float(residual.std()), noise_mad=mad(residual)/MAD_SCALE,
                    noise_flat=mad(residual[quiet])/MAD_SCALE if quiet.sum() >= 4 else None,
                    impulse=float(impulse[valid].mean()))
    edges, other = [], []
    for a, inside in ((x, mask), (x.T, mask.T)):
        jump = np.abs(np.diff(a, axis=1))
        ok = inside[:, :-1] & inside[:, 1:]
        line = np.arange(1, a.shape[1]) % 8 == 0
        edges.append(jump[ok & line])
        other.append(jump[ok & ~line])
    u, v = np.concatenate(edges), np.concatenate(other)
    if u.size and v.size:
        data["jpeg_grid"] = float(u.mean()-v.mean())
    return data


def maps(gray: Image, mask: Mask | None = None, window: int = 32,
         stride: int | None = None, method: str = "sharpness") -> dict[str, Array]:
    """Bản đồ theo cửa sổ đầy đủ. NaN nếu ô có dưới 1/4 diện tích hợp lệ."""
    check_image(gray)
    if mask is None:
        mask = np.ones(gray.shape, bool)
    validate_mask(mask, gray.shape)
    stride = window if stride is None else stride
    if type(window) is not int or not 4 <= window <= min(gray.shape):
        raise ValueError("Kích thước cửa sổ không hợp lệ")
    if type(stride) is not int or not 1 <= stride <= window or method not in ("sharpness","ten","lap"):
        raise ValueError("Bước dịch hoặc phép đo không hợp lệ")
    x = gray/255.
    lap, gx, gy = derivatives(x)
    dx, dy = basic.gradients(x)
    dx[:-1] *= mask[1:]
    dy[:, :-1] *= mask[:, 1:]
    grad = np.sqrt(dx**2+dy**2) if method == "sharpness" else gx**2+gy**2
    valid = support(mask)
    field = light_field(x, mask)
    ys, xs = [range(0, n-window+1, stride) for n in x.shape]
    out = {k: np.full((len(ys), len(xs)), np.nan) for k in
           ("brightness", "contrast", "sharpness", "noise", "entropy", "illumination")}
    for i, r in enumerate(ys):
        for j, c in enumerate(xs):
            s = np.s_[r:r+window, c:c+window]
            m = mask[s]
            if m.sum() < window*window/4:
                continue
            y = x[s][m]
            out["brightness"][i,j] = y.mean()
            out["contrast"][i,j] = y.std()
            out["entropy"][i,j] = entropy(gray[s][m])
            out["illumination"][i,j] = field[s][m].mean()
            ok = valid[s]
            if ok.any():
                l = lap[s][ok]
                out["noise"][i,j] = mad(l)/(np.sqrt(20)*MAD_SCALE)
                out["sharpness"][i,j] = l.var() if method == "lap" else grad[s][ok].mean()
    return out


def summarize(grids: dict[str, Array]) -> Values:
    """Trung vị và khoảng P90−P10 giữa ô, không thay ô thiếu bằng 0."""
    result = {}
    for k, grid in grids.items():
        v = grid[np.isfinite(grid)]
        result[k] = float(np.median(v)) if v.size else None
        result[k+"_spread"] = float(np.ptp(np.percentile(v, [10,90]))) if v.size > 1 else None
    return result
