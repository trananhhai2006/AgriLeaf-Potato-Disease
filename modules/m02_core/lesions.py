"""Vùng ứng viên từ sắc ấm, kết cấu, hình học và vị trí. Không xác nhận bệnh."""
from __future__ import annotations

import cv2
import numpy as np

from .._image import Image, Mask, check_image
from .point_operations import _check_mask, clean


def texture(gray: Image) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Phương sai 7×7, biên Sobel và mẫu nhị phân cục bộ theo tám hướng."""
    check_image(gray)
    x = gray.astype(np.float32)
    var = np.maximum(cv2.blur(x*x, (7, 7)) - cv2.blur(x, (7, 7))**2, 0.)
    edge = cv2.magnitude(cv2.Sobel(x, -1, 1, 0), cv2.Sobel(x, -1, 0, 1))
    padded = np.pad(gray, 1, mode="reflect")
    code = np.zeros_like(gray)
    h, w = gray.shape
    for i, (dy, dx) in enumerate(((0,0),(0,1),(0,2),(1,2),(2,2),(2,1),(2,0),(1,0))):
        code |= (padded[dy:dy+h, dx:dx+w] >= gray).astype(np.uint8) << i
    return var, edge, code


def evidence(rgb: Image, gray: Image, leaf: Mask, cfg: dict) -> dict:
    """Đặc trưng chỉ dựa trên ảnh. Tách tối trung tính khỏi vùng ấm có đổi sắc."""
    check_image(rgb, rgb=True)
    check_image(gray)
    _check_mask(leaf)
    if leaf.shape != gray.shape or leaf.shape != rgb.shape[:2] or not leaf.any():
        raise ValueError("Cần ảnh và mặt nạ cùng kích thước, có vùng lá")
    h, s, v = cv2.split(cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV))
    l, a, b = cv2.split(cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB))
    var, grad, lbp = texture(gray)
    saturation = max(cfg["sat"], float(np.percentile(s[leaf], 10)))
    warm = (h <= cfg["hue"]) & (s >= saturation) & (v >= 30) & leaf
    lab = (a >= cfg["a"]) & (b >= cfg["b"]) & leaf
    # Trung tính và tối đơn thuần không đủ. Giữ tín hiệu nâu trong bóng.
    dark = (l < np.median(l[leaf])) & (b >= 132) & (a >= 130) & (s >= 20) & leaf
    rich = var > np.median(var[leaf])
    strong = (a >= cfg["strong"]) & (b >= cfg["b"]) & (v >= 30)
    joint = (warm & (lab | rich)) | (dark & rich) | (strong & warm)
    return dict(hsv=warm, lab=lab, joint=joint, strong=strong, variance=var, grad=grad, lbp=lbp)


def refine(seed: Mask, leaf: Mask, strong: Mask, cfg: dict) -> tuple[Mask, dict]:
    """Tìm nét mảnh, cuống và dải sát mép. Cụm nhỏ có lõi sắc mạnh được giữ."""
    for a in (seed, leaf, strong):
        _check_mask(a)
        if a.shape != leaf.shape:
            raise ValueError("Mặt nạ không cùng kích thước")
    k = cfg["kernel"]
    if type(k) is not int or k < 1 or k % 2 == 0:
        raise ValueError("Cần kích thước lẻ dương")
    if type(cfg["min_area"]) is not int or cfg["min_area"] < 1:
        raise ValueError("Diện tích không hợp lệ")
    base = clean(seed & leaf, k) & leaf
    # Phục hồi điểm liền nhau có màu mạnh, ngay cả khi nhỏ hơn phần tử mở.
    raw = base | (seed & strong & leaf)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(raw.astype("uint8"), connectivity=8)
    depth = cv2.distanceTransform(leaf.astype("uint8"), cv2.DIST_L2, 5)
    widths = cv2.distanceTransform(raw.astype("uint8"), cv2.DIST_L2, 5)
    keep = np.zeros(n, bool)
    counts = dict(thin=0, rim=0, weak=0, rescued=0)
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        crop = np.s_[y:y+h, x:x+w]
        a = labels[crop] == i
        radius = float(widths[crop][a].max())
        inner = float(depth[crop][a].max())
        support = int(strong[crop][a].sum())
        # Trị riêng của hiệp phương sai giúp đo độ dài theo hướng thực của cụm.
        mu = cv2.moments(a.astype("uint8"), binaryImage=True)
        trace = mu["mu20"]+mu["mu02"]
        diff = np.hypot(mu["mu20"]-mu["mu02"], 2*mu["mu11"])
        aspect = np.sqrt((trace+diff+1)/(trace-diff+1))
        robust = support >= max(3, .5*area) and radius >= 1.4
        if area < cfg["min_area"] and not robust:
            counts["weak"] += 1
        elif inner <= cfg["rim"] and radius < 3 and not robust:
            counts["rim"] += 1
        elif aspect >= cfg["aspect"] and radius < 4 and not robust:
            counts["thin"] += 1
        elif radius < 2.2 and not robust and area < 16:
            counts["weak"] += 1
        else:
            keep[i] = True
            counts["rescued"] += int(robust and area < cfg["min_area"])
    return keep[labels] & leaf, counts


def regions(mask: Mask) -> dict:
    """Đếm thành phần tám liên thông, trả số đo thiếu nếu không có vùng."""
    _check_mask(mask)
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask.astype("uint8"), connectivity=8)
    sizes = stats[1:, cv2.CC_STAT_AREA]
    return dict(regions=len(sizes), largest=int(sizes.max()) if sizes.size else 0,
                mean_area=float(sizes.mean()) if sizes.size else None, areas=sizes.tolist())


def detect(rgb: Image, gray: Image, leaf: Mask, cfg: dict) -> tuple[Mask, dict]:
    """Giao lại với lá sau mọi biến đổi, cả khi mất mặt nạ."""
    _check_mask(leaf)
    if not leaf.any():
        if rgb.shape[:2] != leaf.shape or gray.shape != leaf.shape:
            raise ValueError("Mặt nạ không cùng kích thước")
        return np.zeros_like(leaf), {}
    f = evidence(rgb, gray, leaf, cfg)
    return refine(f["joint"], leaf, f["strong"], cfg)
