"""Independent M6 kernels and M7 RLE teaching codec stay consistent."""

import numpy as np
import pytest

from experiments.m06_m07.benchmark import _opencv_numpy_errors
from experiments.m06_m07.reference import (
    correlate3x3_numpy,
    rle_decode,
    rle_encode,
)


def test_numpy_m6_reference_kernels_match_opencv():
    gray = np.random.default_rng(607).integers(0, 256, (37, 43), dtype=np.uint8)

    errors = _opencv_numpy_errors(gray)

    assert set(errors) == {
        "sobel_x_max_abs_error",
        "sobel_y_max_abs_error",
        "prewitt_x_max_abs_error",
        "prewitt_y_max_abs_error",
        "laplacian_max_abs_error",
    }
    assert max(errors.values()) < 1e-4


def test_m6_numpy_rejects_nonfinite_kernels():
    image = np.ones((4, 4), dtype=np.float32)
    with pytest.raises(ValueError):
        correlate3x3_numpy(image, np.full((3, 3), np.nan))


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"aaaaaaaa",
        bytes(range(256)),
        b"x" * 255 + b"y" * 256,
        np.random.default_rng(7).bytes(4096),
    ],
)
def test_m7_rle_round_trip_including_run_limit(data):
    encoded = rle_encode(data)

    assert rle_decode(encoded) == data


@pytest.mark.parametrize(
    "encoded",
    [b"", b"not-rle", b"AGRLE\x01" + bytes(8) + b"\x00x", b"AGRLE\x01" + bytes(8) + b"\x01"],
)
def test_m7_rle_rejects_malformed_streams(encoded):
    with pytest.raises(ValueError):
        rle_decode(encoded)
