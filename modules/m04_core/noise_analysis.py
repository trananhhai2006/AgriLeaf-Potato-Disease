"""Chỉ báo nhiễu độc lập với nhãn ảnh. Đơn vị độ lệch trên thang 0–255."""

import cv2
import numpy as np
from .._image import check_image, Image


def mad(d: np.ndarray) -> float:
    """Độ lệch tuyệt đối trung vị hiệu chỉnh cho mẫu chuẩn."""
    return float(np.median(np.abs(d - np.median(d))) / 0.6745)


def detect_impulses(y: Image) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Kiểm cả độ lệch trung vị và cấu trúc lân cận để loại các vùng cực trị liên tục."""
    m = cv2.medianBlur(y, 3)
    z = y.astype("float32")
    d = z - m
    # Chỉ dùng tám láng giềng. Điểm lệch hơn hẳn cả dải xung quanh đáng nghi hơn một biên.
    ring = np.ones((3, 3), np.uint8)
    ring[1, 1] = 0
    lo = cv2.erode(z, ring, borderType=cv2.BORDER_REFLECT_101)
    hi = cv2.dilate(z, ring, borderType=cv2.BORDER_REFLECT_101)
    tol = cv2.medianBlur(cv2.absdiff(y, m), 3).astype("float32")
    isolated = (np.abs(d) > np.maximum(35, 5 * tol)) & ((z < lo - 13) | (z > hi + 13))
    extreme = ((y == 0) | (y == 255)) & (np.abs(d) > np.maximum(30, 4 * tol))
    return extreme, isolated & ~extreme, m


def analyze(y: Image) -> tuple[dict, np.ndarray, np.ndarray]:
    """Tính DCT trực tiếp bằng tích vô hướng các hàng cơ sở, không dùng bộ lọc tần số."""
    check_image(y)
    if min(y.shape) < 8:
        raise ValueError("Cần ít nhất 8×8")
    salt, random, m = detect_impulses(y)
    clean = np.where(salt | random, m, y).astype("float32")
    h, w = np.array(y.shape) // 8
    blocks = clean[: h * 8, : w * 8].reshape(h, 8, w, 8).transpose(0, 2, 1, 3).reshape(-1, 8, 8)
    f = np.cos(np.pi * np.outer([6, 7], np.arange(8) + 0.5) / 8).astype("float32") * 0.5
    details = (f @ blocks @ f.T)[:, [0, 1, 1], [1, 0, 1]]
    haar = (
        clean[::2, :][: h * 4, : w * 8 : 2]
        - clean[1::2, :][: h * 4, : w * 8 : 2]
        - clean[: h * 8 : 2, 1 : w * 8 : 2]
        + clean[1 : h * 8 : 2, 1 : w * 8 : 2]
    ) / 2
    smooth = blocks.reshape(-1, 4, 2, 4, 2).mean((2, 4))
    spread = smooth.std((1, 2))
    flat = spread <= np.quantile(spread, 0.25)
    g = cv2.magnitude(cv2.Sobel(clean, -1, 1, 0), cv2.Sobel(clean, -1, 0, 1))
    info = dict(
        sigma=mad(details),
        flat_sigma=mad(details[flat]),
        texture_sigma=mad(details[~flat]) if (~flat).any() else None,
        haar=mad(haar),
        residual_mad=mad((clean - m)[::2, ::2]),
        local_variance=float(np.mean(spread**2)),
        gradient90=float(np.percentile(g[::2, ::2], 90)),
        extreme=float(salt.mean()),
        isolated=float(random.mean()),
    )
    return info, salt, random


def classify(d: dict, cfg: dict) -> str:
    """Phân loại bằng dấu hiệu, không xem điểm số là xác suất."""
    s = d["extreme"] >= cfg["salt"]
    r = d["isolated"] >= cfg["random"] and d["sigma"] < cfg["gauss"]
    g = d["sigma"] >= cfg["gauss"]
    if g and d["extreme"] >= cfg["mixed"]:
        return "mixed"
    if r and d["isolated"] > 5 * d["extreme"]:
        return "random"
    if s and not g:
        return "impulse"
    if g:
        return "gaussian"
    if r:
        return "random"
    return "uncertain"
