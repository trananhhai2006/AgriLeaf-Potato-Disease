"""Small NumPy reference implementations for the M6/M7 course demonstration."""

from __future__ import annotations

import numpy as np
from modules.rle import rle_encode as rle_encode, rle_decode as rle_decode

_SOBEL_X = np.array(
    [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float32
)
_PREWITT_X = np.array(
    [[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]], dtype=np.float32
)
_LAPLACIAN = np.array(
    [[0, 1, 0], [1, -4, 1], [0, 1, 0]], dtype=np.float32
)



def correlate3x3_numpy(image: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """Apply 3×3 correlation with REFLECT_101 borders using NumPy only."""
    values = np.asarray(image)
    weights = np.asarray(kernel)
    if (
        values.ndim != 2
        or min(values.shape) < 2
        or not np.issubdtype(values.dtype, np.number)
        or not np.isfinite(values).all()
    ):
        raise ValueError("Image must be a finite numeric 2D array at least 2×2")
    if (
        weights.shape != (3, 3)
        or not np.issubdtype(weights.dtype, np.number)
        or not np.isfinite(weights).all()
    ):
        raise ValueError("Kernel must be a numeric 3×3 array")
    padded = np.pad(values.astype(np.float32), 1, mode="reflect")
    windows = np.lib.stride_tricks.sliding_window_view(padded, (3, 3))
    return np.einsum("ijxy,xy->ij", windows, weights.astype(np.float32), optimize=True)


def sobel_numpy(image: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return 3×3 Sobel x/y derivatives."""
    return correlate3x3_numpy(image, _SOBEL_X), correlate3x3_numpy(
        image, _SOBEL_X.T
    )


def prewitt_numpy(image: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return 3×3 Prewitt x/y derivatives."""
    return correlate3x3_numpy(image, _PREWITT_X), correlate3x3_numpy(
        image, _PREWITT_X.T
    )


def laplacian_numpy(image: np.ndarray) -> np.ndarray:
    """Return the four-neighbour, 3×3 Laplacian response."""
    return correlate3x3_numpy(image, _LAPLACIAN)
