"""Quy ước trục (hàng, cột). Chỉ DFT ngược chia cho số phần tử."""

import numpy as np
from scipy import fft


def signal(x, ndim):
    a = np.asarray(x)
    if a.ndim != ndim or not a.size or a.dtype.kind not in "iufc" or not np.isfinite(a).all():
        raise ValueError("Sai tín hiệu")
    return a


def basis(n: int, inverse: bool = False) -> np.ndarray:
    k = np.arange(n)
    return np.exp((2j if inverse else -2j) * np.pi * np.outer(k, k) / n) / (n if inverse else 1)


def dft(x, inverse=False):
    a = signal(x, 1)
    return basis(len(a), inverse) @ a


def radix2(x):
    a = signal(x, 1)
    n = len(a)
    if n & (n - 1):
        raise ValueError("Độ dài phải là lũy thừa của hai")
    if n == 1:
        return a.astype(complex)
    e = radix2(a[::2])
    o = radix2(a[1::2]) * np.exp(-2j * np.pi * np.arange(n // 2) / n)
    return np.concatenate([e + o, e - o])


def dft2(x, inverse=False, direct=False):
    a = signal(x, 2)
    h, w = a.shape
    u, v = basis(h, inverse), basis(w, inverse)
    if direct:
        return np.array([[(a * r[:, None] * c).sum() for c in v] for r in u])
    return u @ a @ v.T


def shift(x, inverse=False):
    a = signal(x, 2)
    return np.roll(a, tuple((-1 if inverse else 1) * (n // 2) for n in a.shape), axis=(0, 1))


def forward(y: np.ndarray) -> np.ndarray:
    return fft.fftshift(fft.fft2(signal(y, 2).astype(np.float64), workers=1))


def invert(f: np.ndarray) -> tuple[np.ndarray, float]:
    z = fft.ifft2(fft.ifftshift(signal(f, 2)), workers=1)
    err = float(np.max(np.abs(z.imag)))
    if err > 1e-8 * max(1.0, float(np.max(np.abs(z.real)))):
        raise ValueError("Phổ không cho ảnh thực")
    return z.real, err


def pad(y, mode="reflect", width=None):
    y = signal(y, 2)
    if mode == "none":
        return y, (slice(None), slice(None))
    if mode not in ("reflect", "constant", "edge", "symmetric", "fast"):
        raise ValueError("Sai kiểu đệm")
    if width is not None and (type(width) != int or width < 0):
        raise ValueError("Độ rộng đệm không hợp lệ")
    extra = [
        fft.next_fast_len(n + 2) - n if mode == "fast" else n if width is None else 2 * width
        for n in y.shape
    ]
    pairs = [(k // 2, k - k // 2) for k in extra]
    return np.pad(y, pairs, mode="reflect" if mode == "fast" else mode), tuple(
        slice(p, n + p) for n, (p, _) in zip(y.shape, pairs)
    )
