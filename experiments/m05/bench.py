"""Đo cùng kiểu số, cùng biên. Định lượng gợn trước khi chặn miền."""

from time import perf_counter
import numpy as np
import cv2
from scipy import fft
from modules.m05_core.fourier import dft2, invert, forward
from modules.m05_core.filters import six_steps, transfer
from modules.m04_core.filters import apply
from .data import write, OUT, SEED


def bench():
    rows = []
    rng = np.random.default_rng(SEED)
    for n in [8, 16, 32, 64, 256, 512, 1024]:
        x = rng.uniform(0, 255, (n, n))
        ref = np.fft.fft2(x)
        methods = dict(
            numpy=np.fft.fft2,
            scipy=fft.fft2,
            opencv=lambda z: cv2.dft(z, flags=cv2.DFT_COMPLEX_OUTPUT).view("complex128")[..., 0],
        )
        if n <= 64:
            methods["separable"] = dft2
        if n <= 32:
            methods["direct"] = lambda a: dft2(a, direct=True)
        for name, fun in methods.items():
            f = fun(x)
            times = []
            for i in range(3):
                t = perf_counter()
                f = fun(x)
                times.append(1000 * (perf_counter() - t))
            err = abs(ref - f)
            rows.append(
                dict(
                    n=n,
                    method=name,
                    ms=np.median(times),
                    maximum=err.max(),
                    relative=err.max() / np.max(abs(ref)),
                    reconstruction=np.max(abs(np.fft.ifft2(f) - x)),
                )
            )
    write(OUT / "fft_benchmark.csv", rows)


def ring(z, ref):
    """Độ rộng gợn tính theo số mẫu vượt 1% biên độ trên toàn lát cắt."""
    a, b = ref.min(), ref.max()
    over = np.maximum(z - b, 0)
    under = np.maximum(a - z, 0)
    margin = 0.01 * (b - a)
    return dict(
        overshoot=over.max(),
        undershoot=under.max(),
        amplitude=max(over.max(), under.max()),
        width=int(((over + under) > margin).sum()),
        transition=int(((z > a + 0.1 * (b - a)) & (z < b - 0.1 * (b - a))).sum()),
        halo=np.mean(over + under),
    )


def compare():
    yy, xx = np.indices((256, 256))
    cases = dict(
        vertical=xx >= 128,
        horizontal=yy >= 128,
        diagonal=xx + yy >= 256,
        square=(abs(yy - 128) < 64) & (abs(xx - 128) < 64),
        impulse=(xx == 128) & (yy == 128),
        disk=(xx - 128) ** 2 + (yy - 128) ** 2 < 60**2,
    )
    rows = []
    for name, v in cases.items():
        x = v.astype(float) * 255
        f = forward(x)
        for d0 in [0.02, 0.04, 0.08, 0.12, 0.18, 0.25, 0.35]:
            for family, orders in [
                ("gaussian", [2]),
                ("ideal", [2]),
                ("butterworth", [1, 2, 3, 4, 6, 8, 10]),
            ]:
                for order in orders:
                    z, err = invert(f * transfer(x.shape, family, d0, order))
                    if name == "horizontal":
                        z = z.T
                        xref = x.T
                    else:
                        xref = x
                    sl = np.s_[128, 32:224]
                    rows.append(
                        dict(
                            shape=name,
                            method=family,
                            order=order,
                            cutoff=d0,
                            imaginary=err,
                            **ring(z[sl], xref[sl]),
                        )
                    )
    write(OUT / "ringing_comparison.csv", rows)
    rows = []
    for case, x in [
        ("constant", np.full((99, 131), 120.0)),
        ("border", np.where(xx < 18, 255.0, 0.0)),
        ("ramp", np.arange(127)[None, :] + np.zeros((81, 1))),
    ]:
        for mode in ("none", "reflect", "constant", "symmetric", "edge", "fast", "hann"):
            y = x * np.outer(np.hanning(len(x)), np.hanning(x.shape[1])) if mode == "hann" else x
            z = six_steps(y, "gaussian", 0.08, padding="none" if mode == "hann" else mode)[5]
            rows.append(
                dict(
                    case=case,
                    mode=mode,
                    mae=np.abs(z - x).mean(),
                    opposite=np.abs(z - x)[:, -5:].mean(),
                    max_error=np.abs(z - x).max(),
                )
            )
    write(OUT / "padding_comparison.csv", rows)
    y = np.random.default_rng(SEED).integers(0, 256, (256, 256), dtype="uint8")
    rows = []
    for d in [0.08, 0.12, 0.18, 0.25]:
        sig = 1 / (2 * np.pi * d)
        z = six_steps(y, "gaussian", d, padding="reflect")[5]
        b = apply(y, "gaussian", int(2 * np.ceil(4 * sig) + 1), sig)
        rows.append(dict(d=d, sigma=sig, mae=np.abs(z - b).mean(), max_error=np.abs(z - b).max()))
    write(OUT / "gaussian_spatial.csv", rows)


if __name__ == "__main__":
    cv2.setNumThreads(1)
    bench()
    compare()
