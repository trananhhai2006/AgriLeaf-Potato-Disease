"""Vùng đo cố định. Nhóm điểm có dấu xung được tách khỏi phép đo kết cấu."""

import numpy as np
import cv2
from .._image import Image, Mask
from ..m01_quality import rgb_to_gray
from .noise_analysis import mad


def gradient(y: Image) -> np.ndarray:
    return cv2.magnitude(cv2.Sobel(y, cv2.CV_32F, 1, 0), cv2.Sobel(y, cv2.CV_32F, 0, 1))


def mean(x: np.ndarray, mask: Mask) -> float | None:
    return float(cv2.mean(x, mask.astype("uint8"))[0]) if mask.any() else None


def ratio(x: np.ndarray, y: np.ndarray, mask: Mask) -> float | None:
    return (mean(y, mask) + 1) / (mean(x, mask) + 1) if mask.any() else None


def boundary(a: Mask) -> Mask:
    return a & ~cv2.erode(a.astype("uint8"), np.ones((3, 3), np.uint8)).astype(bool)


def colors(x: Image, z: Image, a: Mask, b: Mask) -> dict:
    """So sánh cùng tọa độ theo dải màu ở ảnh đầu vào."""
    a = a if a.any() else np.ones_like(a)

    def features(v):
        lab = cv2.cvtColor(v.astype("float32") / 255, cv2.COLOR_RGB2LAB)
        hsv = cv2.cvtColor(v, cv2.COLOR_RGB2HSV)
        return lab, hsv, float(((v[a] == 0) | (v[a] == 255)).mean())

    l, h, lo = features(x)
    p, t, hi = features(z)
    diff = l - p
    ab = cv2.magnitude(diff[..., 1], diff[..., 2])
    de = cv2.magnitude(diff[..., 0], ab)
    dh = cv2.absdiff(h[..., 0], t[..., 0])
    H, S, V = cv2.split(h)
    return dict(
        delta_e=mean(de, a),
        delta_ab=mean(ab, a),
        hue_shift=mean(2.0 * np.minimum(dh, 180 - dh), a & (S > 20) & (t[..., 1] > 20)),
        sat_shift=mean(cv2.absdiff(S, t[..., 1]), a),
        clip_before=lo,
        clip_after=hi,
        clip_gain=hi - lo,
        dark_ab=mean(ab, b & (V <= 50)),
        brown_ab=mean(ab, b & (H <= 25) & (S >= 35) & (V > 50) & (V <= 160)),
        yellow_ab=mean(ab, b & (H >= 20) & (H <= 35) & (S >= 35) & (V > 160)),
        candidate_ab=mean(ab, b),
        color_edge=ratio(
            gradient(l[..., 1]) + gradient(l[..., 2]),
            gradient(p[..., 1]) + gradient(p[..., 2]),
            boundary(b),
        ),
    )


def structure(x: Image, z: Image, a: Mask, b: Mask, bad: Mask) -> dict:
    """Đo biên ở tỷ lệ ba điểm, tránh nhầm xung đã thay với cấu trúc bị mất."""
    y = rgb_to_gray(x)
    u = rgb_to_gray(z)
    y = y.copy()
    y[bad] = u[bad]
    g, h = [gradient(cv2.blur(v, (3, 3))) for v in (y, u)]
    valid = a if a.any() else np.ones_like(a)
    low, high = np.percentile(g[valid], [25, 90])
    flat = valid & (g <= low) & ~bad
    sharp = valid & (g >= high)

    def detail(v):
        t = v.astype("float32")
        return np.sqrt(np.maximum(0, cv2.blur(t * t, (5, 5)) - cv2.blur(t, (5, 5)) ** 2))

    v, w = detail(y), detail(u)
    diff = cv2.absdiff(y, u)

    def level(im):
        vals = (im.astype("float32") - cv2.medianBlur(im, 3))[flat]
        return mad(vals) if vals.size else None

    return dict(
        edge_ratio=ratio(g, h, sharp),
        leaf_edge=ratio(g, h, boundary(a)),
        candidate_edge=ratio(g, h, boundary(b)),
        texture_ratio=ratio(v, w, valid),
        candidate_texture=ratio(v, w, b),
        flat_before=level(y),
        flat_after=level(u),
        halo=mean(diff, boundary(a)),
        vein_change=mean(diff, sharp & ~b & (y > cv2.blur(y, (7, 7)))),
        background_change=mean(diff, ~a),
        dark_change=int(np.count_nonzero((x.max(2) <= 50) & b & ~bad & np.any(x != z, axis=2))),
    )
