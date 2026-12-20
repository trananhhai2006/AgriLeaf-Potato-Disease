"""Biểu đồ, phân phối tích lũy và ánh xạ rời rạc."""

from __future__ import annotations

import numpy as np

from .._image import Image, Mask, check_image


def valid(mask: Mask | None, shape: tuple[int, ...]) -> None:
    """Mặt nạ chỉ nhận kiểu logic và kích thước khớp tuyệt đối."""
    if mask is not None and (
        not isinstance(mask, np.ndarray) or mask.dtype != bool or mask.shape != shape
    ):
        raise ValueError("Mặt nạ phải là ma trận logic cùng kích thước ảnh")


def distribution(y: Image, mask: Mask | None = None, levels: int = 256) -> tuple:
    """Tần số, xác suất và CDF. Miền rỗng không có phân bố."""
    check_image(y)
    valid(mask, y.shape)
    if type(levels) != int or not 2 <= levels <= 256 or y.max() >= levels:
        raise ValueError("Số mức không phù hợp")
    x = y.ravel() if mask is None else y[mask]
    counts = np.bincount(x, minlength=levels)
    if not x.size:
        return counts, None, None
    return counts, counts / x.size, counts.cumsum() / x.size


def summary(y: Image, mask: Mask | None = None) -> dict:
    """Tóm tắt mức xám. Phân vị rời rạc lấy giá trị đầu tiên đạt xác suất."""
    n, p, f = distribution(y, mask)
    if p is None:
        return dict(n=0, mean=None, rms=None, variance=None, entropy=None, span=None, spread=None)
    x = np.arange(256)
    mu = p @ x
    var = p @ ((x - mu) ** 2)
    v = p[p > 0]
    return dict(
        n=int(n.sum()),
        mean=float(mu),
        rms=float(np.sqrt(var)),
        variance=float(var),
        entropy=float(-v @ np.log2(v)),
        span=int(np.ptp(x[n > 0])),
        spread=int(np.diff(np.searchsorted(f, [0.05, 0.95]))[0]),
    )


def equal_lut(counts: np.ndarray, convention: str = "min", out_levels: int | None = None) -> Image:
    """Chọn CDF trực tiếp hoặc trừ CDF dương đầu tiên. Làm tròn nửa lên."""
    h = np.asarray(counts)
    if (
        h.ndim != 1
        or not 2 <= h.size <= 256
        or h.dtype.kind not in "iu"
        or (h < 0).any()
        or convention not in ("min", "direct")
    ):
        raise ValueError("Tần số hoặc quy ước không hợp lệ")
    L = h.size if out_levels is None else out_levels
    if type(L) != int or not 2 <= L <= 256:
        raise ValueError("Số mức đầu ra không hợp lệ")
    c = np.cumsum(h, dtype=np.float64)
    if not c[-1] or (convention == "min" and np.count_nonzero(h) == 1):
        return np.floor(np.arange(h.size) * (L - 1) / (h.size - 1) + 0.5).astype("uint8")
    first = c[h > 0][0] if convention == "min" else 0
    return np.floor((L - 1) * np.maximum(0, c - first) / (c[-1] - first) + 0.5).astype("uint8")


def normalize(hist: np.ndarray) -> np.ndarray:
    """Chuẩn hóa tần số hoặc trọng số, kể cả sau khi lấy trung vị."""
    p = np.asarray(hist, dtype=float)
    if p.shape != (256,) or not np.isfinite(p).all() or (p < 0).any() or not 0 < p.sum() < np.inf:
        raise ValueError("Cần phân bố hữu hạn không âm và có khối lượng")
    return p / p.sum()


def match_lut(source: np.ndarray, reference: np.ndarray, interpolate: bool = False) -> Image:
    """Nghịch đảo trái trên mức có khối lượng hoặc nội suy tuyến tính."""
    p, q = normalize(source), normalize(reference)
    f, g = p.cumsum(), q.cumsum()
    f /= f[-1]
    g /= g[-1]
    z = np.flatnonzero(q)
    if interpolate:
        return np.interp(f, g[z], z).astype("uint8")
    return z[np.searchsorted(g[z], f, side="left")].astype("uint8")


def distances(p: np.ndarray, q: np.ndarray) -> dict:
    """Khoảng cách trên trục xám có bước một. Logarit cơ số 2 cho JS."""
    p, q = normalize(p), normalize(q)

    def kl(a):
        v = a > 0
        return float(a[v] @ np.log2(2 * a[v] / (p + q)[v]))

    bc = min(1.0, float(np.sqrt(p * q).sum()))
    d = np.abs((p - q).cumsum())
    return dict(
        intersection=float(np.minimum(p, q).sum()),
        hellinger=float(np.sqrt(1 - bc)),
        bhattacharyya=float(-np.log(bc)) if bc > 0 else None,
        js=(kl(p) + kl(q)) / 2,
        wasserstein=float(d.sum()),
        cdf_max=float(d.max()),
    )
