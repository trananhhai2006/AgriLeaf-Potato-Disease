"""Tương quan, tích chập và mặt nạ tách được. Tích lũy float64, không lượng tử giữa hai lượt."""

from functools import lru_cache
from math import comb
import cv2
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

BORDERS = {
    "reflect": cv2.BORDER_REFLECT_101,
    "replicate": cv2.BORDER_REPLICATE,
    "zero": cv2.BORDER_CONSTANT,
}


def size(k: int) -> int:
    if type(k) is not int or k < 1 or k % 2 == 0:
        raise ValueError("Cạnh phải lẻ và dương")
    return k


def array(x: np.ndarray) -> np.ndarray:
    if (
        not isinstance(x, np.ndarray)
        or x.dtype.kind not in "uif"
        or x.ndim != 2
        or not x.size
        or not np.isfinite(x).all()
    ):
        raise ValueError("Cần ma trận hữu hạn")
    return x.astype(np.float64, copy=False)


def byte(x: np.ndarray) -> np.ndarray:
    """Giới hạn rồi làm tròn nửa lên."""
    return np.floor(np.clip(x, 0, 255) + 0.5).astype("uint8")


@lru_cache(maxsize=64)
def kernel(kind: str, k: int, sigma: float = 1.0) -> np.ndarray:
    """Trọng số một chiều bất biến. Dùng tích ngoài để tạo mặt nạ hai chiều."""
    size(k)
    if kind == "mean":
        v = np.ones(k)
    elif kind == "binomial":
        v = np.array([comb(k - 1, i) for i in range(k)], float)
    elif kind == "gaussian":
        if not np.isfinite(sigma) or sigma <= 0:
            raise ValueError("Sigma phải dương")
        v = np.exp(-0.5 * ((np.arange(k) - k // 2) / sigma) ** 2)
    else:
        raise ValueError(kind)
    v /= v.sum()
    v.flags.writeable = False
    return v


def factor(w: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Tách SVD, bác hạng 0 hoặc lớn hơn 1."""
    z = array(w)
    u, s, vt = np.linalg.svd(z, full_matrices=False)
    if np.linalg.matrix_rank(z) != 1:
        raise ValueError("Cần hạng một")
    return u[:, 0] * np.sqrt(s[0]), vt[0] * np.sqrt(s[0])


def pad(x: np.ndarray, shape: tuple[int, int], border: str) -> np.ndarray:
    """Phản chiếu không lặp điểm biên."""
    if border == "valid":
        if min(np.subtract(x.shape, shape)) < 0:
            raise ValueError("Mặt nạ vượt ảnh")
        return x
    modes = dict(zero="constant", reflect="reflect", replicate="edge")
    if border not in modes:
        raise ValueError(border)
    return np.pad(x, [(n // 2, n // 2) for n in shape], mode=modes[border])


def correlate(
    x: np.ndarray,
    w: np.ndarray,
    border: str = "reflect",
    engine: str = "numpy",
    *,
    convolve: bool = False,
) -> np.ndarray:
    """Ba cách thực hiện cùng quy ước tâm. Có thể lật hai trục để tích chập."""
    x = array(x)
    w = array(w)
    h, k = map(size, w.shape)
    if convolve:
        w = w[::-1, ::-1]
    if engine == "opencv" and border in BORDERS:
        return cv2.filter2D(x, -1, w, borderType=BORDERS[border])
    z = pad(x, w.shape, border)
    if engine == "opencv":
        return cv2.filter2D(z, -1, w)[h // 2 : z.shape[0] - h // 2, k // 2 : z.shape[1] - k // 2]
    if engine == "numpy":
        return np.einsum("ijuv,uv->ij", sliding_window_view(z, w.shape), w, optimize=False)
    if engine != "white":
        raise ValueError(engine)
    rows, cols = z.shape[0] - h + 1, z.shape[1] - k + 1
    out = np.zeros((rows, cols))
    for i in range(h):
        for j in range(k):
            out += w[i, j] * z[i : i + rows, j : j + cols]
    return out


def separable(
    x: np.ndarray, u: np.ndarray, v: np.ndarray, border: str = "reflect", engine: str = "numpy"
) -> np.ndarray:
    """K = u vᵀ, lọc ngang v trước, lọc dọc u sau."""
    if u.ndim != 1 or v.ndim != 1:
        raise ValueError("Cần hai vector")
    y = array(x)
    a, b = array(u[:, None]), array(v[None, :])
    size(len(u))
    size(len(v))
    if engine == "opencv" and border in BORDERS:
        return cv2.sepFilter2D(y, -1, b, a, borderType=BORDERS[border])
    return correlate(correlate(y, b, border, engine), a, border, engine)


def integral_mean(x: np.ndarray, k: int, border: str = "reflect") -> np.ndarray:
    """Tổng hình chữ nhật từ bốn góc ảnh tích phân."""
    z = pad(array(x), (size(k), k), border)
    p = np.pad(z.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    return (p[k:, k:] - p[:-k, k:] - p[k:, :-k] + p[:-k, :-k]) / (k * k)
