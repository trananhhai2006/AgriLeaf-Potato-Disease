"""Đối chứng giữ riêng. Mỗi nhánh nhận cùng suy giảm, chỉ bước chấm dùng ảnh đích."""

from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace

import cv2
import numpy as np

import json
from .data import CONFIG, LAB, M3, read, write, m, subset, load, sha
from .scenes import scene, CASES, byte
from modules.m05_frequency import process_frequency
from modules.m04_spatial_filter import process_spatial
from modules.m05_core.filters import notch, transfer, band
from modules.m05_core.policy import cutoff, centers, strength, reconstruct
from modules.m05_core.fourier import forward, invert

from modules.m05_core.config import locked, digest
from experiments.m03.evaluate import structural


def gradient(y):
    return cv2.magnitude(cv2.Sobel(y, cv2.CV_32F, 1, 0), cv2.Sobel(y, cv2.CV_32F, 0, 1))


def compare(y, u, a, b, g):
    d = abs(u.astype(float) - y)
    mse = np.mean(d**2)
    h = gradient(u)
    return dict(
        mae=d.mean(),
        mse=mse,
        rmse=np.sqrt(mse),
        psnr=10 * np.log10(255**2 / mse) if mse else np.inf,
        ssim=structural(y, u),
        leaf_mae=d[a].mean(),
        candidate_mae=d[b].mean() if b.any() else None,
        edge_error=abs((h[a].mean() + 1) / (g[a].mean() + 1) - 1),
        texture_error=abs((h[b].mean() + 1) / (g[b].mean() + 1) - 1) if b.any() else None,
    )


def error(items, truth, shape):
    if not items or not truth:
        return {}
    errors = []
    for y, x, _ in truth:

        def dist(p):
            return min(np.hypot(y - t * p["fy"], x - t * p["fx"]) for t in (-1, 1))

        best = min(items, key=dist)
        angle = abs(np.degrees(np.arctan2(y, x) - np.arctan2(best["fy"], best["fx"]))) % 180
        errors.append((dist(best), min(angle, 180 - angle)))
    freq, angle = np.mean(errors, axis=0)
    return dict(frequency_error=freq, bin_error=freq * shape[0], orientation_error=angle)


def arms(x, a, b, out, base):
    y = m.rgb_to_gray(x)
    f = forward(y)
    yield "identity", y
    yield "m4", process_spatial(x, a, b, base)["gray"]
    for family in ("ideal", "gaussian", "butterworth"):
        yield family + "_lp", byte(invert(f * transfer(y.shape, family, 0.18))[0])
    d0 = cutoff(out["spectrum_statistics"], base.get("estimate", 0.0))
    yield "adaptive_cutoff", byte(invert(f * transfer(y.shape, "gaussian", d0))[0])
    raw = out["spectral_peaks"]
    items = out["periodic_noise_evidence"]
    if raw:
        freq = centers(raw[:1])
        yield "raw_peak", byte(invert(f * notch(y.shape, freq, 1.5 / len(y)))[0])
    else:
        yield "raw_peak", y
    if items:
        coords = centers(items)
        for family in ("ideal", "gaussian", "butterworth"):
            yield family + "_notch", byte(
                invert(f * notch(y.shape, coords, 1.5 / len(y), family))[0]
            )
        center = np.hypot(*coords[0])
        yield "band_reject", byte(invert(f * band(y.shape, min(0.5, center), 1.5 / len(y)))[0])
        p = locked()["notch"]
        target = invert(f * notch(y.shape, coords, p["width"] / len(y), p["family"], p["order"]))[0]
        yield "adaptive_notch", byte(target)
        w = strength(x, a, b)
        yield "protected", byte(y + w * (target - y))
        yield "color", m.rgb_to_gray(reconstruct(x, y, target, w))
        z = m.rgb_to_gray(reconstruct(x, y, target, p["alpha"] * w))
        yield "blend", z
        tr = out["candidate_evaluations"]
        yield "ring_guard", (
            y if tr and set(tr[0]["reasons"]) & {"halo", "border", "overshoot", "undershoot"} else z
        )
        yield "first_gate", z if tr and not tr[0]["reasons"] else y
    else:
        for k in [
            "ideal_notch",
            "gaussian_notch",
            "butterworth_notch",
            "band_reject",
            "adaptive_notch",
            "protected",
            "color",
            "blend",
            "ring_guard",
            "first_gate",
        ]:
            yield k, y
    yield "policy", out["gray"]


def one(row):
    cv2.setNumThreads(1)
    r = SimpleNamespace(**row)
    x, y, a, b, q = load(r)
    g = gradient(y)
    cfg = locked()
    base = {
        k: v
        for k, v in read(M3 / r.m3_report).items()
        if k
        in ["module", "image_id", "version", "mask_trusted", "review_required", "config_sha256"]
    }
    meta = {
        k: q[k]
        for k in (
            "module",
            "version",
            "image_id",
            "config_sha256",
            "review_required",
            "mask_trusted",
            "m5_decision",
            "periodic_noise",
        )
    }
    logs = []
    reports = []
    hp = []
    for j, (kind, level, _, _) in enumerate(CASES):
        noisy, truth, seed = scene(x, r.image_id, j)
        v = m.rgb_to_gray(noisy)
        # Hồ sơ giả lập không kế thừa phép đo trên ảnh trước suy giảm.
        out = process_frequency(noisy, a, b, meta)
        ev = out["periodic_noise_evidence"]
        tag = dict(
            image_id=r.image_id,
            split=r.split,
            label=r.label,
            case=j,
            kind=kind,
            level=level,
            seed=seed,
            periodic=bool(truth),
            config_hash=digest(cfg),
        )
        trials = out["candidate_evaluations"]
        reports.append(
            dict(
                **tag,
                detected=bool(ev),
                n_peaks=len(out["spectral_peaks"]),
                accepted=out["selected_filter"] != "identity",
                review=out["review_required"],
                reasons="|".join(out["rejection_reasons"]),
                truth=json.dumps(truth),
                detected_peaks=json.dumps(ev),
                **error(ev, truth, y.shape),
                ms=out["processing_time_ms"],
                **out["color_preservation"],
                **out["texture_preservation"],
                **out["edge_preservation"],
                **out["ringing_metrics"],
                **(trials[-1]["spectral"] if trials else {}),
            )
        )
        f = forward(v)
        for family in ("ideal", "gaussian", "butterworth"):
            signal, err = invert(f * transfer(y.shape, family, 0.18, high=True))
            hp.append(
                dict(
                    **tag,
                    family=family,
                    minimum=signal.min(),
                    maximum=signal.max(),
                    rms=np.sqrt(np.mean(signal**2)),
                    imaginary=err,
                )
            )
        cache = {}
        from modules.m04_core.noise_analysis import analyze

        estimate = analyze(v)[0]["flat_sigma"]
        for name, u in arms(noisy, a, b, out, dict(base, estimate=estimate)):
            key = sha(u.tobytes())
            if key not in cache:
                cache[key] = compare(y, u, a, b, g)
            logs.append(dict(**tag, method=name, **cache[key]))
    for tit, content in [("scores", logs), ("decisions", reports), ("hp", hp)]:
        write(LAB / tit / (r.image_id + ".csv"), content)
    return r.image_id


def run():
    assert read(CONFIG) == read(LAB / "locked.json")
    d = subset("held")
    with ProcessPoolExecutor(2) as pool:
        for i, k in enumerate(pool.map(one, d.to_dict("records")), 1):
            print(i, k, flush=True)


if __name__ == "__main__":
    run()
