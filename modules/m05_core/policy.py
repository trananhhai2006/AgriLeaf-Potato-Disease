"""Tạo ứng viên, đánh giá trước lượng tử hóa và trên cùng mặt nạ."""

import cv2
import numpy as np
from ..m01_quality import rgb_to_gray
from .filters import notch


def cutoff(stats: dict, noise: float) -> float:
    """Giữ thêm chi tiết khi bán kính chứa 95% năng lượng lớn."""
    return float(np.clip(stats["r95"] + 0.08 - min(noise / 180, 0.1), 0.08, 0.35))


def centers(items):
    return [(p["fy"], p["fx"]) for p in items]


def strength(x, a, b):
    """Giảm mức dịch sáng trên cấu trúc tối và gần ranh giới, không cắt FFT theo mặt nạ."""
    d = cv2.distanceTransform((~b).astype("uint8"), 2, 5)
    rim = cv2.distanceTransform(a.astype("uint8"), 2, 5) + cv2.distanceTransform(
        (~a).astype("uint8"), 2, 5
    )
    return (
        (0.80 + 0.20 * np.minimum(1, d / 6))
        * (0.85 + 0.15 * np.minimum(1, rim / 6))
        * np.clip((x.max(2).astype(float) - 20) / 50, 0.3, 1.0)
    )


def reconstruct(x, y, target, alpha):
    """Dịch sáng chung, không cho bất kỳ kênh nào vượt miền."""
    alpha = np.asarray(alpha)
    if (
        alpha.shape not in ((), y.shape)
        or not np.isfinite(alpha).all()
        or alpha.min() < 0
        or alpha.max() > 1
    ):
        raise ValueError("Sai hệ số trộn")
    delta = np.rint((target - y) * alpha)
    delta = np.clip(delta, -x.min(2).astype(float), 255 - x.max(2).astype(float))
    return (x + delta[..., None]).astype("uint8")


def make_mask(shape, items, plan):
    radius = plan["width"] / min(shape)
    return notch(shape, centers(items), radius, plan["family"], plan["order"])


def region(v, a):
    return float(cv2.mean(v.astype("float32"), a.astype("uint8"))[0]) if a.any() else None


def edge(mask):
    return cv2.morphologyEx(mask.astype("uint8"), cv2.MORPH_GRADIENT, np.ones((3, 3), "uint8")) > 0


def measures(x, y, z, a, b):
    """Cùng tọa độ, phân vị và khoảng màu được xác định từ ảnh trước."""
    u = rgb_to_gray(z)
    if np.array_equal(x, z):
        H, S, V = cv2.split(cv2.cvtColor(x, cv2.COLOR_RGB2HSV))
        brown = b & (H <= 25) & (S >= 35) & (V > 50) & (V <= 160)
        yellow = b & (H >= 20) & (H <= 35) & (S >= 35) & (V > 160)
        dark = b & (V <= 50)
        return (
            dict(
                delta_e=0.0,
                delta_ab=0.0,
                hue=0.0,
                saturation=0.0,
                clip_gain=0.0,
                color_edge=1.0,
                brown_ab=0.0 if brown.any() else None,
                yellow_ab=0.0 if yellow.any() else None,
                dark_ab=0.0 if dark.any() else None,
            ),
            dict(
                strong=1.0,
                weak=1.0,
                leaf_edge=1.0,
                candidate_edge=1.0 if b.any() else None,
                vein=1.0,
            ),
            dict(
                texture=1.0,
                candidate=1.0 if b.any() else None,
                dark_change=0.0,
                background=0.0,
                contrast=1.0,
            ),
            dict(overshoot=0.0, undershoot=0.0, halo=0.0, border=0.0),
        )
    a = a if a.any() else np.ones_like(y, bool)

    def grad(v):
        return cv2.magnitude(cv2.Sobel(v, cv2.CV_32F, 1, 0), cv2.Sobel(v, cv2.CV_32F, 0, 1))

    def ratio(g, h, k):
        return (region(h, k) + 1) / (region(g, k) + 1) if k.any() else None

    def sd(v):
        f = v.astype("float32")
        return np.sqrt(np.maximum(0.0, cv2.blur(f * f, (5, 5)) - cv2.blur(f, (5, 5)) ** 2))

    g, h = grad(y), grad(u)
    lo, hi = np.percentile(g[a], [50, 90])
    leaf = edge(a)
    lesion = edge(b)
    high = a & (g >= hi)
    edges = dict(
        strong=ratio(g, h, high),
        weak=ratio(g, h, a & (g >= lo) & (g < hi)),
        leaf_edge=ratio(g, h, leaf),
        candidate_edge=ratio(g, h, lesion),
        vein=ratio(g, h, high & ~b & (y > cv2.blur(y, (7, 7)))),
    )
    d, e = sd(y), sd(u)
    diff = cv2.absdiff(y, u)
    dark = b & (x.max(2) <= 50)
    detail = dict(
        texture=ratio(d, e, a),
        candidate=ratio(d, e, b),
        dark_change=region(diff, dark),
        background=region(diff, ~a),
        contrast=float((u[a].std() + 1) / (y[a].std() + 1)),
    )
    l, t = [cv2.cvtColor(v.astype("float32") / 255, cv2.COLOR_RGB2LAB) for v in (x, z)]
    dl, da, db = cv2.split(l - t)
    ab = cv2.magnitude(da, db)
    H, S, V = cv2.split(cv2.cvtColor(x, cv2.COLOR_RGB2HSV))
    H1, S1, _ = cv2.split(cv2.cvtColor(z, cv2.COLOR_RGB2HSV))
    dh = cv2.absdiff(H, H1)

    def clip(v):
        return float(((v == 0) | (v == 255)).mean())

    color = dict(
        delta_e=region(cv2.magnitude(dl, ab), a),
        delta_ab=region(ab, a),
        hue=region(2 * np.minimum(dh, 180 - dh), a & (S > 20) & (S1 > 20)),
        saturation=region(cv2.absdiff(S, S1), a),
        clip_gain=clip(z) - clip(x),
        color_edge=ratio(
            grad(l[..., 1]) + grad(l[..., 2]), grad(t[..., 1]) + grad(t[..., 2]), lesion
        ),
        brown_ab=region(ab, b & (H <= 25) & (S >= 35) & (V > 50) & (V <= 160)),
        yellow_ab=region(ab, b & (H >= 20) & (H <= 35) & (S >= 35) & (V > 160)),
        dark_ab=region(ab, dark),
    )
    k = np.ones((5, 5), "uint8")
    border = np.ones_like(a)
    border[5:-5, 5:-5] = False
    change = u.astype("float32") - y
    residual = np.abs(change - cv2.blur(change, (5, 5)))
    ring = dict(
        overshoot=float(cv2.subtract(u, cv2.dilate(y, k)).max()),
        undershoot=float(cv2.subtract(cv2.erode(y, k), u).max()),
        halo=region(residual, leaf | lesion),
        border=region(residual, border),
    )
    return color, edges, detail, ring


def preservation(f, after, h, items):
    pos = tuple(zip(*[(p["row"], p["col"]) for p in items]))
    before = np.abs(f[pos]) ** 2
    remain = np.abs(after[pos]) ** 2
    other = h > 0.995
    other[len(h) // 2, h.shape[1] // 2] = False
    return dict(
        attenuation=1 - float(remain.sum() / max(before.sum(), 1e-8)),
        residual=float(remain.sum() / f.size**2),
        outside_error=float(
            np.sum(np.abs((after - f)[other]) ** 2) / max(1.0, np.sum(np.abs(f[other]) ** 2))
        ),
    )


def veto(metrics, spectral, limits):
    c, e, t, r = metrics
    reasons = []
    for key in ("strong", "weak", "candidate_edge", "leaf_edge"):
        if e[key] is not None and e[key] < limits["edge"]:
            reasons.append(key)
    for key in ("texture", "candidate"):
        if t[key] is not None and t[key] < limits["texture"]:
            reasons.append(key)
    for key in ("clip_gain", "delta_ab", "delta_e", "hue", "saturation"):
        if c[key] is not None and c[key] > limits[key]:
            reasons.append(key)
    for key in ("border", "halo", "overshoot", "undershoot"):
        if r[key] is not None and r[key] > limits[key]:
            reasons.append(key)
    if spectral["attenuation"] < limits["attenuation"]:
        reasons.append("residual_peak")
    if spectral["outside_error"] > limits["outside_error"]:
        reasons.append("off_target")
    return reasons
