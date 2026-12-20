"""Đo trên những tọa độ cố định trước và sau. Không xem ứng viên là nhãn."""

from __future__ import annotations
import cv2
import numpy as np
from skimage.metrics import structural_similarity

from .._image import Image, Mask, check_image
from ..m01_quality import rgb_to_gray
from .histogram import summary, valid


def restoration(truth: Image, test: Image) -> dict:
    """Chỉ dùng cho ảnh có đối chứng trước khi thêm suy giảm."""
    check_image(truth)
    check_image(test)
    if truth.shape != test.shape or min(truth.shape) < 7:
        raise ValueError("Cần hai ma trận cùng cỡ tối thiểu 7×7")
    d = truth.astype(float) - test
    mse = float((d * d).mean())
    return dict(
        mae=float(np.abs(d).mean()),
        mse=mse,
        psnr=float(10 * np.log10(255**2 / mse)) if mse else float("inf"),
        ssim=float(structural_similarity(truth, test, data_range=255)),
    )


def gradient(y: Image) -> np.ndarray:
    """Độ lớn Sobel 3×3, phản chiếu không lặp điểm biên."""
    return cv2.magnitude(cv2.Sobel(y, cv2.CV_32F, 1, 0), cv2.Sobel(y, cv2.CV_32F, 0, 1))


def zones(y: Image, leaf: Mask, lesion: Mask) -> dict:
    """Vùng ứng viên và vành bốn điểm trong lá, không đưa nền vào mẫu số."""
    ring = (
        cv2.dilate(lesion.astype("uint8"), np.ones((9, 9), np.uint8)).astype(bool) & leaf & ~lesion
    )
    edge = lesion & ~cv2.erode(lesion.astype("uint8"), np.ones((3, 3), np.uint8)).astype(bool)
    a, b = summary(y, lesion), summary(y, ring)
    x = y.astype("float32")
    v = cv2.blur(x * x, (5, 5)) - cv2.blur(x, (5, 5)) ** 2
    both = a["n"] and b["n"]
    return dict(
        candidate_mean=a["mean"],
        ring_mean=b["mean"],
        candidate_entropy=a["entropy"],
        local_var=float(v[lesion].mean()) if a["n"] else None,
        boundary=float(gradient(y)[edge].mean()) if edge.any() else None,
        cnr=(
            float(abs(a["mean"] - b["mean"]) / np.sqrt(a["variance"] + b["variance"] + 1e-8))
            if both
            else None
        ),
    )


def span(y: Image, leaf: Mask) -> float | None:
    """Chênh phân vị độ sáng các ô có ít nhất 25% diện tích lá."""
    h, w = y.shape
    a, b = min(h, 8), min(w, 8)

    def reduce(x):
        return cv2.resize(x.astype("float32"), (b, a), interpolation=cv2.INTER_AREA)

    weight = reduce(leaf)
    v = weight >= 0.25
    if v.sum() < 2:
        return None
    means = reduce(y * leaf)[v] / weight[v]
    return float(np.ptp(np.percentile(means, [10, 90])))


def compare(x: Image, z: Image, leaf: Mask, lesion: Mask) -> dict:
    """Đo sai màu, nhiễu, vành lá và biên ứng viên trên cùng tập điểm."""
    check_image(x, rgb=True)
    check_image(z, rgb=True)
    valid(leaf, x.shape[:2])
    valid(lesion, x.shape[:2])
    if x.shape != z.shape or (lesion & ~leaf).any():
        raise ValueError("Sai hình học")
    a = leaf if leaf.any() else np.ones_like(leaf)
    inside = cv2.erode(a.astype("uint8"), np.ones((3, 3), np.uint8)).astype(bool)
    if not inside.any():
        inside = a
    y, t = rgb_to_gray(x), rgb_to_gray(z)
    g, h = gradient(y), gradient(t)
    lo, hi = np.percentile(g[inside], [25, 90])
    flat = inside & (g <= lo)
    sharp = inside & (g >= hi)

    def probes(im, u):
        lab = cv2.cvtColor(im.astype("float32") / 255, cv2.COLOR_RGB2LAB)
        hsv = cv2.cvtColor(im, cv2.COLOR_RGB2HSV).astype("float32")
        lap = cv2.Laplacian(u, cv2.CV_32F)[flat]
        mad = float(np.median(np.abs(lap - np.median(lap))))
        energy = float(np.mean(lap * lap))
        clip = float(((im[a] == 0) | (im[a] == 255)).mean())
        return lab, hsv, mad, energy, clip

    l, s, n, e, c = probes(x, y)
    l2, s2, n2, e2, c2 = probes(z, t)
    color = np.linalg.norm((l - l2)[..., 1:], axis=2)
    chrom = a & (s[..., 1] >= 20) & (s2[..., 1] >= 20)
    angles = np.abs(s[..., 0][chrom] - s2[..., 0][chrom])
    rim = a & ~inside
    edge = lesion & ~cv2.erode(lesion.astype("uint8"), np.ones((3, 3), np.uint8)).astype(bool)

    def ratio(mask):
        return float((1 + h[mask].mean()) / (1 + g[mask].mean())) if mask.any() else None

    return dict(
        delta_e=float(np.linalg.norm((l - l2)[a], axis=1).mean()),
        delta_ab=float(color[a].mean()),
        candidate_ab=float(color[lesion].mean()) if lesion.any() else None,
        hue=float(2 * np.minimum(angles, 180 - angles).mean()) if angles.size else None,
        sat=float(np.abs(s[..., 1][a] - s2[..., 1][a]).mean()),
        clip_before=c,
        clip_after=c2,
        clip_gain=c2 - c,
        mad_before=n,
        mad_after=n2,
        energy_before=e,
        energy_after=e2,
        noise_ratio=float(np.sqrt((e2 + 1) / (e + 1))),
        mad_ratio=(n2 + 1) / (n + 1),
        edge_ratio=ratio(sharp),
        gradient_ratio=ratio(inside),
        candidate_edge=ratio(edge),
        rim_ratio=ratio(rim),
        halo=float(np.abs(h[rim] - g[rim]).mean()) if rim.any() else None,
    )
