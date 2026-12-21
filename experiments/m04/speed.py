"""Đo theo cặp, không tính khởi tạo hệ số vào thời gian lọc."""

from time import perf_counter
import cv2
import psutil
import numpy as np
from modules.m04_core.convolution import correlate, separable, kernel
from .data import write, OUT, ST, m


def run():
    cv2.setNumThreads(1)
    raw = m.rgb_to_gray(m.read_rgb(m.image_paths()[0]))
    mem = psutil.Process()
    rows = []
    for n in [256, 512, 1024, 2048]:
        y = cv2.resize(raw, (n, n)).astype(float)
        for k in [3, 5, 7, 9, 15]:
            for mode in ["mean", "binomial", "gaussian"]:
                v = kernel(mode, k, k / 5)
                w = np.outer(v, v)
                for engine in ["white", "numpy", "opencv"]:
                    a = []
                    b = []
                    f = lambda: correlate(y, w, engine=engine)
                    g = lambda: separable(y, v, v, engine=engine)
                    for i in range(3):
                        for fn, log in [(f, a), (g, b)] if i % 2 == 0 else [(g, b), (f, a)]:
                            t = perf_counter()
                            z = fn()
                            log.append(1000 * (perf_counter() - t))
                            if fn is f:
                                u = z
                            else:
                                r = z
                    err = np.abs(u - r)
                    assert err.max() < 1e-8
                    info = mem.memory_info()
                    rows.append(
                        dict(
                            size=n,
                            kernel=k,
                            kind=mode,
                            engine=engine,
                            direct_ms=np.median(a),
                            separable_ms=np.median(b),
                            speedup=np.median(a) / np.median(b),
                            direct_sd=np.std(a),
                            sep_sd=np.std(b),
                            max_error=err.max(),
                            mae=err.mean(),
                            peak_mib=getattr(info, "peak_wset", info.rss) / 2**20,
                        )
                    )
                    del u, r, z, err
            print(n, k, len(rows), flush=True)
            write(ST / "speed_partial.csv", rows)
    write(OUT / "separable_benchmark.csv", rows)


if __name__ == "__main__":
    run()
