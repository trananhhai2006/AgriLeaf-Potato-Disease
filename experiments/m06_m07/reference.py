"""Small NumPy reference implementations for the M6/M7 course demonstration."""

from __future__ import annotations

import numpy as np

_SOBEL_X = np.array(
    [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float32
)
_PREWITT_X = np.array(
    [[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]], dtype=np.float32
)
_LAPLACIAN = np.array(
    [[0, 1, 0], [1, -4, 1], [0, 1, 0]], dtype=np.float32
)
_RLE_MAGIC = b"AGRLE\x01"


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


def rle_encode(data: bytes | bytearray | memoryview) -> bytes:
    """Encode a byte string as count/value pairs for a transparent RLE example."""
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError("RLE input must be bytes-like")
    source = bytes(data)
    encoded = bytearray(_RLE_MAGIC)
    encoded.extend(len(source).to_bytes(8, "big"))
    if not source:
        return bytes(encoded)
    run_value = source[0]
    run_length = 1
    for value in source[1:]:
        if value == run_value and run_length < 255:
            run_length += 1
        else:
            encoded.extend((run_length, run_value))
            run_value = value
            run_length = 1
    encoded.extend((run_length, run_value))
    return bytes(encoded)


def rle_decode(encoded: bytes | bytearray | memoryview) -> bytes:
    """Decode and validate the count/value representation from :func:`rle_encode`."""
    if not isinstance(encoded, (bytes, bytearray, memoryview)):
        raise TypeError("RLE data must be bytes-like")
    source = bytes(encoded)
    header_size = len(_RLE_MAGIC) + 8
    if len(source) < header_size or not source.startswith(_RLE_MAGIC):
        raise ValueError("Invalid RLE header")
    expected_size = int.from_bytes(source[len(_RLE_MAGIC) : header_size], "big")
    payload = source[header_size:]
    if len(payload) % 2:
        raise ValueError("Invalid RLE count/value payload")
    decoded = bytearray()
    for offset in range(0, len(payload), 2):
        count, value = payload[offset : offset + 2]
        if count == 0 or len(decoded) + count > expected_size:
            raise ValueError("Invalid RLE run length")
        decoded.extend([value] * count)
    if len(decoded) != expected_size:
        raise ValueError("RLE decoded length does not match header")
    return bytes(decoded)
