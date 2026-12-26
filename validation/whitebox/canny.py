"""NumPy teaching path. Angles measured clockwise in image coordinates."""

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as windows


def conv(x, k):
    return (windows(np.pad(x, 1, mode="reflect"), (3, 3)) * k).sum((-2, -1))


def hysteresis(n, lo, hi):
    strong = n > hi
    weak = n > lo
    while True:
        linked = weak & windows(np.pad(strong, 1), (3, 3)).any((-2, -1))
        if np.array_equal(linked, strong):
            return strong
        strong = linked


def compass(x):
    """Explicit directional masks, ordered clockwise from north."""
    ring = np.array([0, 1, 2, 5, 8, 7, 6, 3])
    masks = []
    for i in range(8):
        k = np.full(9, -3)
        k[4] = 0
        k[np.roll(ring, -i)[:3]] = 5
        masks.append(conv(x.astype(float), k.reshape(3, 3)))
    return np.stack(masks)


def canny(x, lo=50, hi=150, smooth=False):
    if not 0 <= lo < hi:
        raise ValueError("thresholds")
    x = x.astype(float)
    if smooth:
        x = conv(x, np.outer([1, 2, 1], [1, 2, 1]) / 16)
    k = np.outer([1, 2, 1], [-1, 0, 1])
    dx, dy = conv(x, k), conv(x, k.T)
    m = np.hypot(dx, dy)
    angle = np.degrees(np.arctan2(dy, dx)) % 180
    bins = ((angle + 22.5) // 45) % 4
    n = np.zeros_like(m)
    for i, d in enumerate([(0, 1), (1, 1), (1, 0), (1, -1)]):
        mask = (
            (bins == i)
            & (m > np.roll(m, d, (0, 1)))
            & (m >= np.roll(m, tuple(-v for v in d), (0, 1)))
        )
        n[mask] = m[mask]
    n[[0, -1]] = 0
    n[:, [0, -1]] = 0
    return dx, dy, m, angle, n, hysteresis(n, lo, hi)
