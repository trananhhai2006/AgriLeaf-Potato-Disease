"""Independent demonstrations. All arithmetic on grayscale except RGB mask estimation."""

from time import perf_counter_ns

import cv2
import numpy as np

from .m04_core.config import TEMPLATE, locked, template
from .m04_core.convolution import byte, correlate, kernel, separable
from .m04_core.template_matching import match
from .m05_core.filters import transfer
from .m05_core.fourier import forward, invert, pad


def locate(y):
    if not TEMPLATE.exists():
        return {"status": "missing_template", "matches": []}
    opt = locked()["matching"]
    target = template()
    scale = min(opt["scales"])
    if any(n < round(m * scale) for n, m in zip(y.shape, target.shape)):
        return {"status": "no_match", "reason": "template_too_large", "matches": []}
    return match(y, target, scales=opt["scales"], threshold=opt["threshold"], min_cos=opt["min_cos"])


def spatial(y, k, seed, save, sigma=1.0):
    rng = np.random.default_rng(seed)
    u = rng.random(y.shape)
    cases = {
        "salt_pepper": np.where(u < 0.025, 0, np.where(u > 0.975, 255, y)).astype("uint8"),
        "gaussian": byte(y + rng.normal(0, 15, y.shape)),
    }
    scores = {}
    for name, x in cases.items():
        save("04_noise_" + name, x)
        scores[name] = {}
        for kind in ("mean", "binomial", "gaussian", "median"):
            if kind == "median":
                z = cv2.medianBlur(x, k)
            else:
                v = kernel(kind, k, sigma)
                z = byte(separable(x, v, v, engine="opencv"))
            save("04_" + name + "_" + kind, z)
            mse = np.mean((z.astype(float) - y) ** 2)
            scores[name][kind] = float(10 * np.log10(255**2 / mse)) if mse else "inf"
    v = kernel("gaussian", k, sigma)

    def timed(f):
        a = f()
        times = []
        for _ in range(7):
            t = perf_counter_ns()
            f()
            times.append(perf_counter_ns() - t)
        return a, float(np.median(times)) / 1e6

    w = np.outer(v, v)
    full, t1 = timed(lambda: correlate(y, w, engine="opencv"))
    split, t2 = timed(lambda: separable(y, v, v, engine="opencv"))
    return byte(split), {
        "psnr_db": scores,
        "applied": f"gaussian sigma={sigma:g} on clean input",
        "theoretical_gain": k * k / (k + k),
        "max_abs_error": float(np.max(abs(full - split))),
        "timing": {"full_ms": t1, "separable_ms": t2, "gain": t1 / t2 if t2 else None},
    }


def frequency(y, d0, save, order=2, selected="gaussian"):
    # All six filters share the same padded image and forward transform.
    padded, region = pad(y)
    spectrum = forward(padded)
    step = np.tile((np.arange(256) >= 128) * 255.0, (64, 1))
    step_spectrum = forward(step)
    trace, rows = {}, []
    for family in ("ideal", "gaussian", "butterworth"):
        response, _ = invert(transfer(step.shape, family, d0, order) * step_spectrum)
        rows.append(byte(128 + 3 * (response - step)))
        trace[family] = {"min_step": float(response.min()), "max_step": float(response.max())}
        for high, key in ((False, "low"), (True, "high")):
            mask = transfer(padded.shape, family, d0, order, high)
            filtered = mask * spectrum
            inverse, err = invert(filtered)
            crop = inverse[region]
            image = byte(crop + 128 if high else crop)
            save(f"05_{family}_{key}", image)
            trace[family][key] = {"imag_error": float(err), "rms": float(np.sqrt(np.mean(crop**2)))}
            if family == selected and not high:
                clean = image
                for name, values in [
                    ("05_pad", padded),
                    ("spectrum", np.log1p(abs(spectrum))),
                    ("05_transfer", mask),
                    ("05_filtered_spectrum", np.log1p(abs(filtered))),
                    ("05_inverse", inverse),
                ]:
                    save(name, byte(cv2.normalize(values, None, 0, 255, cv2.NORM_MINMAX)))
    save("05_ringing", np.vstack(rows))
    return clean, trace
