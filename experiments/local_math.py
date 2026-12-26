"""Independent small-array checks pinned to the course exercises in tests/."""

from pathlib import Path

import numpy as np

from modules.m01_core.advanced_metrics import derivatives
from modules.m02_core import point_operations as op
from modules.m03_core.histogram import distribution, equal_lut
from modules.m04_core.convolution import correlate, separable
from modules.m05_core.filters import six_steps, transfer
from modules.m05_core.fourier import dft2


def verify():
    rows = [
        "# Đối chiếu NumPy",
        "",
        "Nguồn là các test trong tests/. Chưa có bản giáo trình để xác minh trang và ví dụ. Giá trị kỳ vọng tính tay hoặc từ đồng nhất thức độc lập.",
        "",
        "|Bài và dòng|Đầu vào|Kỳ vọng|Thực đo|Sai số tuyệt đối lớn nhất|",
        "|---|---|---|---|---|",
    ]

    def check(src, x, expected, actual):
        a = np.asarray(actual)
        err = float(np.max(abs(a - np.asarray(expected))))
        assert err < 1e-10
        rows.append(f"|{src}|{x}|{expected}|{np.round(a, 10).tolist()}|{err:.3g}|")

    x = np.arange(9.0).reshape(3, 3)
    lap, gx, gy = derivatives(x, False)
    check(
        "test_m01_quality_metrics.py:34",
        "0…8 hàng 3×3, Laplace và Sobel tâm",
        [8, 6, 4, 2, 0, -2, -4, -6, -8, 8, 24],
        [*lap.ravel(), gx[1, 1], gy[1, 1]],
    )
    np.testing.assert_allclose(derivatives(x), [lap, gx, gy])
    y = np.array([[0, 51], [102, 255]], np.uint8)
    for k, actual, target in [
        ("âm", op.negative(y), [255, 204, 153, 0]),
        ("log", op.logarithm(y), [0, 182, 213, 255]),
        ("gamma 2", op.gamma_correct(y, 2), [0, 10, 41, 255]),
        ("stretch 51–153", op.stretch(y, 51, 153), [0, 0, 128, 255]),
        ("slicing 1", op.slicing(y, 51, 102), [0, 255, 255, 0]),
        ("slicing 2", op.slicing(y, 51, 102, 2), [0, 255, 255, 255]),
    ]:
        check("test_m02_point_piecewise.py:20", f"{y.tolist()} {k}", target, actual.ravel())
    y = np.array([[5, 2, 1, 0], [1, 3, 4, 3], [3, 0, 3, 5], [2, 1, 0, 2]], np.uint8) * 51
    check(
        "test_m03_histogram.py:43",
        y.tolist(),
        [0, 1, 1, 2, 3, 3],
        equal_lut(distribution(y)[0], "min", 4)[::51],
    )
    check(
        "test_m04_spatial.py:28",
        "1…9 với 0…8, tâm 3×3",
        [240, 120],
        [correlate(x + 1, x)[1, 1], correlate(x + 1, x, convolve=True)[1, 1]],
    )
    v = np.array([0.25, 0.5, 0.25])
    check(
        "test_m04_spatial.py:53",
        "0…8, nhị thức tâm",
        [4, 4],
        [separable(x, v, v)[1, 1], correlate(x, np.outer(v, v))[1, 1]],
    )
    check(
        "test_m05_frequency.py:39",
        "DFT [[1,2],[3,4]]",
        [[10, -2], [-4, 0]],
        dft2([[1, 2], [3, 4]], direct=True),
    )
    check(
        "test_m05_frequency.py:85",
        "Butterworth 2×2, D0=0.5",
        [[0.2, 0.5], [0.5, 1]],
        transfer((2, 2), "butterworth", 0.5),
    )
    # Independent ideal DFT sum over the pass band at sample 4.
    step = np.tile(np.arange(8) >= 4, (2, 1)) * 255.0
    check(
        "test_m05_frequency.py:114",
        "bước 2×8, lý tưởng D0=0.2, x=4",
        191.25,
        six_steps(step, "ideal", 0.2, padding="none")[5][0, 4],
    )
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    Path("docs/audit/MATH.md").write_text(verify(), encoding="utf8")
