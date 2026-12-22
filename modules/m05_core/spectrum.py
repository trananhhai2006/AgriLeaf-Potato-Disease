"""Phân tích phổ độc lập với phổ dùng tái tạo."""

from functools import lru_cache
import numpy as np
import cv2
from .fourier import forward
from .filters import grid


def display_spectrum(f):
    s = np.log1p(np.abs(f))
    return np.rint(255 * s / max(float(s.max()), 1e-12)).astype("uint8")


def profiles(f):
    """Năng lượng trên vành và theo hướng, loại DC."""
    v, u, r = grid(f.shape)
    power = np.abs(f) ** 2
    power[r == 0] = 0
    radial = np.bincount(np.rint(r * min(f.shape)).astype(int).ravel(), power.ravel())
    angular = np.bincount(
        (np.rad2deg(np.arctan2(v, u)) % 180).astype(int).ravel(), power.ravel(), minlength=180
    )
    scale = max(float(power.sum()), 1e-20)
    return radial / scale, angular / scale


def describe(f):
    r, t = profiles(f)
    n = min(f.shape)
    c = np.cumsum(r)
    return dict(
        dc=float(f[len(f) // 2, f.shape[1] // 2].real / f.size),
        high=float(r[int(np.ceil(n * 0.25)) :].sum()),
        low=float(r[: int(np.ceil(n * 0.08))].sum()),
        anisotropy=float(t.max()),
        r95=float(np.searchsorted(c, 0.95) / n) if c[-1] > 0.95 else 0.0,
    )


@lru_cache(6)
def _window(shape):
    h, w = shape
    return np.outer(np.hanning(h), np.hanning(w))


def _offset(left, mid, right):
    return np.clip(0.5 * (left - right) / min(-1e-10, left - 2 * mid + right), -0.5, 0.5)


def coherence(z, fy, fx):
    """Đồng thuận pha trên bốn góc phần tư rời nhau."""
    h, w = z.shape
    wave = np.exp(-2j * np.pi * fy * np.arange(h))[:, None] * np.exp(
        -2j * np.pi * fx * np.arange(w)
    )
    # Hiệu bậc nhất giảm ảnh hưởng vùng sáng rộng.
    axis = int(abs(fx) > abs(fy))
    a = np.diff(z, axis=axis) * np.diff(wave, axis=axis)
    values = np.array(
        [block.mean() for row in np.array_split(a, 2) for block in np.array_split(row, 2)]
    )
    phase = abs(values.sum()) / max(np.abs(values).sum(), 1e-12)
    uniform = np.min(np.abs(values)) / max(np.mean(np.abs(values)), 1e-12)
    return float(phase), float(uniform)


def peaks(y):
    """Ghép đỉnh trên nền phổ cục bộ và kiểm tra sự lặp lại theo vị trí."""
    h, w = y.shape
    if min(h, w) < 16 or y.max() == y.min():
        return []
    z = y.astype(float) - y.mean()
    win = _window(y.shape)
    f = forward(z * win)
    amp = np.abs(f) * 2 / win.sum()
    s = np.log(amp + 1e-8)
    v, u, r = grid(y.shape)
    maxima = s == cv2.dilate(s, np.ones((5, 5), "uint8"))
    valid = (
        maxima & (r >= max(0.025, 5 / min(h, w))) & ((v > 0) | ((v == 0) & (u > 0))) & (amp >= 1.0)
    )
    # Lân cận tuần hoàn, bỏ thùy chính của cửa sổ Hann.
    padded = np.pad(s, 7, mode="wrap")

    def box(k):
        return cv2.boxFilter(padded, -1, (k, k), normalize=False)[7:-7, 7:-7]

    score = np.where(valid, s - (box(15) - box(5)) / 200, -np.inf)
    ids = np.flatnonzero(score > 1.35)
    ids = ids[np.argsort(-score.ravel()[ids], kind="stable")[:12]]
    result = []
    for idx in ids:
        i, j = divmod(int(idx), w)
        pi, pj = (2 * (h // 2) - i) % h, (2 * (w // 2) - j) % w
        if (pi, pj) == (i, j) or not maxima[pi, pj]:
            continue
        patch = padded[i : i + 15, j : j + 15]
        ring = patch.copy()
        ring[5:10, 5:10] = np.nan
        bg = np.nanmedian(ring)
        scale = max(0.25, 1.4826 * np.nanmedian(abs(ring - bg)))
        prominence = s[i, j] - bg
        robust = prominence / scale
        if robust < 2.5:
            continue
        fy = v[i, 0] + _offset(s[i - 1, j], s[i, j], s[(i + 1) % h, j]) / h
        fx = u[0, j] + _offset(s[i, j - 1], s[i, j], s[i, (j + 1) % w]) / w
        fy, fx = [float((k + 0.5) % 1 - 0.5) for k in (fy, fx)]
        phase, coverage = coherence(z, fy, fx)
        result.append(
            dict(
                row=i,
                col=j,
                pair=[pi, pj],
                fy=fy,
                fx=fx,
                amplitude=float(amp[i, j]),
                prominence=float(prominence),
                z=float(robust),
                phase=phase,
                coverage=coverage,
            )
        )
    return result


def select(peaks, p):
    found = [
        b
        for b in peaks
        if b["z"] >= p["z"]
        and b["amplitude"] >= p["amplitude"]
        and b["phase"] >= p["phase"]
        and b["coverage"] >= p["coverage"]
    ]
    return sorted(found, key=lambda b: -b["amplitude"])[: p["max_pairs"]]
