"""Phân vùng lá bằng tương phản màu với nền. Không đọc tên tệp hay nhãn."""
from __future__ import annotations

import cv2
import numpy as np

from .._image import Image, Mask, check_image
from .. import m01_quality as m
from .point_operations import clean, leaf_mask, otsu, _check_mask


def border(shape: tuple[int, int]) -> Mask:
    """Dải viền 1/32 chiều ngắn, dùng trung vị để hạn chế phần lá chạm mép."""
    width = max(1, min(shape)//32)
    out = np.ones(shape, bool)
    out[width:-width, width:-width] = False
    return out


def response(rgb: Image, method: str) -> np.ndarray:
    """Điểm màu cao ở vùng khác nền theo hướng lục hoặc vàng."""
    check_image(rgb, rgb=True)
    r, g, b = cv2.split(rgb.astype(np.float32))
    if method == "gb":
        return g - b
    if method == "gr":
        return g - r
    if method == "exg":
        return 2*g - r - b
    if method == "exr":
        return g - 1.4*r
    if method == "green":
        return 255*g/(r + g + b + 1)
    if method == "hsv":
        h, s, v = cv2.split(cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV))
        return s.astype(np.float32) * ((h <= 95) & (v > 20))
    if method in ("lab", "hybrid", "ab"):
        l, a, z = cv2.split(cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32))
        if method == "lab":
            return z - a
        if method == "hybrid":
            return z - a + (g-b)*.5 - .04*l
        edge = border(l.shape)
        return cv2.magnitude(a-np.median(a[edge]), z-np.median(z[edge]))
    raise ValueError("Phương pháp tách lá không hợp lệ")


def adaptive_seed(rgb: Image, method: str, fraction: float) -> tuple[np.ndarray, float]:
    """Nội suy giữa màu nền điển hình và Otsu trên đáp ứng đã làm trơn."""
    if not np.isfinite(fraction) or not 0 < fraction <= 2:
        raise ValueError("Hệ số ngưỡng không hợp lệ")
    field = cv2.GaussianBlur(response(rgb, method), (5, 5), 1)
    lo, hi = float(field.min()), float(field.max())
    if hi == lo:
        return field, hi
    scaled = np.rint((field-lo)*(255/(hi-lo))).clip(0, 255).astype(np.uint8)
    middle = lo + otsu(scaled)*(hi-lo)/255
    bg = float(np.median(field[border(field.shape)]))
    return field, bg + fraction*max(0., middle-bg)


def segment(rgb: Image, spec: dict, offset: float = 0.) -> Mask:
    """Lấy thành phần chính, khép lỗ. Không ép vùng lá vào một tỷ lệ đích."""
    method, size = spec["method"], spec["size"]
    if method == "v1":
        return leaf_mask(rgb, "rgb", int(10+offset), size)
    field, cut = adaptive_seed(rgb, method, spec["fraction"])
    return clean(field > cut+offset, size, largest=True, shape=spec["shape"])


def perturbations(mask: Mask) -> tuple[Mask, Mask, Mask]:
    """Cùng phép co, giãn và dịch hai điểm của nghiên cứu M1."""
    _check_mask(mask)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    a = mask.astype("uint8")
    shift = np.zeros_like(mask)
    shift[:, 2:] = mask[:, :-2]
    return cv2.erode(a, k).astype(bool), cv2.dilate(a, k).astype(bool), shift


def sensitivity(gray: Image, mask: Mask) -> float | None:
    """Độ đổi G lớn nhất tương đối, không tạo cạnh giả ở biên mặt nạ."""
    check_image(gray)
    if mask.shape != gray.shape:
        raise ValueError("Mặt nạ không cùng kích thước")
    dx, dy = m.gradients(gray/255.)
    def sharp(a: Mask) -> float:
        u, v = dx.copy(), dy.copy()
        u[:-1] *= a[1:]
        v[:, :-1] *= a[:, 1:]
        return float(np.sqrt(u[a]**2 + v[a]**2).mean())
    group = (mask, *perturbations(mask))
    if not all(a.any() for a in group):
        return None
    base, *other = map(sharp, group)
    return max(abs(x - base) for x in other)/base if base else None


def compare(a: Mask, b: Mask, tolerance: int = 2) -> dict:
    """Độ chồng lấn và F1 đường biên với dung sai theo khoảng cách Euclid."""
    _check_mask(a)
    _check_mask(b)
    if a.shape != b.shape or type(tolerance) is not int or tolerance < 0:
        raise ValueError("Kích thước hoặc dung sai không hợp lệ")
    u, n = int((a | b).sum()), int((a & b).sum())
    def edge(x: Mask) -> Mask:
        return x & ~cv2.erode(x.astype("uint8"), np.ones((3, 3), np.uint8)).astype(bool)
    x, y = edge(a), edge(b)
    def cover(s: Mask, t: Mask) -> float:
        dist = cv2.distanceTransform((~t).astype("uint8"), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
        return float((dist[s] <= tolerance).mean()) if s.any() and t.any() else 0.
    precision, recall = cover(x, y), cover(y, x)
    return dict(iou=n/u if u else None, dice=2*n/(u+n) if u else None,
                boundary_f1=2*precision*recall/(precision+recall) if precision+recall else 0.,
                difference=float((a ^ b).mean()), area_error=float(a.mean()-b.mean()),
                missed=float((b & ~a).mean()), spill=float((a & ~b).mean()))


def reliability(rgb: Image, gray: Image, mask: Mask, cfg: dict) -> dict:
    """Kiểm tra riêng trên ảnh đầu vào, không truy cập ảnh tham khảo."""
    delta = sensitivity(gray, mask)
    area = float(mask.mean())
    reasons = []
    if not mask.any() or mask.all() or area < .1:
        reasons.append("Hình học cực đoan")
    if delta is None or delta > cfg["delta_limit"]:
        reasons.append("Độ nét nhạy với đường biên")
    spec = cfg["leaf"]
    if spec["method"] == "v1":
        lo, hi = (segment(rgb, spec, s) for s in (-2, 2))
    else:
        field, t = adaptive_seed(rgb, spec["method"], spec["fraction"])
        lo, hi = (clean(field > t+s, spec["size"], largest=True, shape=spec["shape"]) for s in (-2, 2))
    drift = float((lo ^ hi).mean())
    if drift > cfg["drift_limit"]:
        reasons.append("Mặt nạ nhạy với ngưỡng màu")
    return dict(status="uncertain" if reasons else "provisional", reasons=reasons,
                area=area, mask_delta=delta, threshold_delta=drift)


def fallback(rgb: Image, gray: Image, primary: Mask, status: dict, cfg: dict) -> tuple[Mask, dict, str]:
    """Chỉ thay đường bao khi hai ước lượng gần nhau và V1 qua cùng kiểm tra."""
    if status["reasons"]:
        alt = dict(cfg, leaf=dict(method="v1", size=5))
        other = segment(rgb, alt["leaf"])
        if float((primary ^ other).mean()) <= cfg["ref_limit"]:
            check = reliability(rgb, gray, other, alt)
            if not check["reasons"]:
                return other, check, "v1"
    return primary, status, cfg["leaf"]["method"]
