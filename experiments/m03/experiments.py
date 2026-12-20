"""Đối chứng cùng nguồn, không hồi tiếp thông số từ xác thực hoặc giữ riêng."""

from time import perf_counter

import cv2
import numpy as np
import pandas as pd
from skimage import exposure

from modules.m03_histogram import process_histogram
from modules.m03_core.config import locked
from modules.m03_core.histogram import distribution, distances, equal_lut, match_lut
from modules.m03_core.local import tiled
from modules.m03_core.transforms import render
from modules.m03_core.evaluation import restoration, compare, zones, span
from .data import OUT, STUDY, m, write, load, sources
from .synthetic import degrade, SEED, TYPES


def subset(n: int) -> pd.DataFrame:
    """Chọn cùng số nguồn không hậu kiểm mỗi tập, độc lập với nhãn và kết quả."""
    a = sources().query("not audit and split!='calibration'").sort_values("image_id")
    return pd.concat([g.sample(n, random_state=SEED) for _, g in a.groupby("split")])


def simulate(n: int = 5) -> None:
    """Nhiễu và bóng thêm sau M2, giữ mặt nạ và thông tin lịch sử M2 cố định."""
    cv2.setNumThreads(1)
    cfg = locked()
    rows = []
    for row in subset(n).itertuples():
        x, y, a, b, r = load(row)
        for kind in TYPES:
            for level in range(3):
                z = degrade(x, row.image_id, kind, level)
                raw = m.rgb_to_gray(z)
                decision = process_histogram(z, a, b, r)
                for method in ("identity", "match", "clahe", "leaf_clahe", "policy"):
                    if method == "policy":
                        target = decision["gray"]
                    elif method == "identity":
                        target = raw
                    else:
                        leaf = method == "leaf_clahe"
                        corrected = render(
                            z,
                            "clahe" if leaf else method,
                            cfg,
                            a,
                            b,
                            scope="soft" if leaf else "lut" if method == "match" else "global",
                            strength=cfg["strength"],
                        )
                        target = m.rgb_to_gray(corrected)
                    rows.append(
                        dict(
                            image_id=row.image_id,
                            split=row.split,
                            kind=kind,
                            level=level + 1,
                            method=method,
                            chosen=decision["method"] if method == "policy" else method,
                            review=decision["review_required"] if method == "policy" else None,
                            leaf_mae=float(np.abs(target[a].astype(float) - y[a]).mean()),
                            span_error=abs(span(target, a) - span(y, a)),
                            **restoration(y, target),
                        )
                    )
        print(row.split, row.image_id, len(rows), flush=True)
    df = pd.DataFrame(rows)
    assert df.groupby("image_id").split.nunique().max() == 1
    write(OUT / "synthetic_evaluation.csv", df)
    table = df.groupby(["split", "method"])[
        ["mae", "psnr", "ssim", "span_error", "leaf_mae"]
    ].mean()
    print(table.round(5))
    table.to_csv(STUDY / "restoration.csv")


def variants(x, a, b, r, cfg):
    """Các phép thử riêng biệt, giữ nguyên mặt nạ."""

    def test(key, method, scope="global", space="safe", weight=1.0, **kw):
        t = perf_counter()
        z = render(x, method, dict(cfg, **kw), a, b, scope=scope, space=space, strength=weight)
        return key, z, (perf_counter() - t) * 1000

    yield test("identity", "identity")
    yield test("equal", "equal")
    for mode in ("golden", "mean", "nearest", "median", "robust"):
        yield test("match_" + mode, "match", "lut", reference=mode)
    yield test("local", "local", window=cfg["window"])
    yield test("ahe", "ahe", grid=8)
    yield test("clahe_2_8", "clahe", grid=8, clip=2.0)
    yield test("clahe_opencv", "clahe", grid=8, clip=40.0)
    yield test("clahe_selected", "clahe")
    for scope in ("lut", "hard", "soft", "other"):
        yield test("leaf_" + scope, "equal", scope)
    yield test("leaf_clahe", "clahe", "soft")
    for space in ("gray", "RGB", "Y", "L", "V", "safe"):
        yield test("color_" + space, "clahe", space=space, weight=cfg["strength"])
    key, z, ms = test("adaptive_clip", "clahe", weight=cfg["strength"])
    # Giảm một lần giới hạn theo tỷ số nhiễu trên cùng vùng.
    t = perf_counter()
    stats = compare(x, z, a, b)
    if stats["noise_ratio"] > cfg["max"]["noise_ratio"]:
        z = render(x, "clahe", dict(cfg, clip=cfg["clip"] / 2), a, b, strength=cfg["strength"])
    ms += 1000 * (perf_counter() - t)
    yield key, z, ms
    t = perf_counter()
    metrics = compare(x, z, a, b)
    if any(metrics[k] > cfg["max"][k] for k in ("noise_ratio", "mad_ratio")):
        z = x
    yield "noise_guard", z, ms + 1000 * (perf_counter() - t)
    result = process_histogram(x, a, b, r, "research")
    yield "policy", result["rgb"], result["processing_time_ms"]


def study(n: int = 12) -> None:
    """Cấu trúc và màu trên cùng điểm. Không có nhãn tổn thương chuẩn."""
    cv2.setNumThreads(1)
    cfg = locked()
    rows = []
    checks = []
    for row in subset(n).itertuples():
        x, y, a, b, r = load(row)
        initial = zones(y, a, b)
        base = distribution(y, a)[1]
        for key, z, ms in variants(x, a, b, r, cfg):
            t = m.rgb_to_gray(z)
            watch = compare(x, z, a, b)
            detail = zones(t, a, b)
            reasons = []
            if key == "equal" and t.mean() / 255 > cfg["legacy"]["bright"]:
                reasons.append("bright_equal")
            if initial["cnr"] is not None and detail["cnr"] < initial["cnr"]:
                reasons.append("candidate_contrast")
            if (
                watch["candidate_edge"] is not None
                and watch["candidate_edge"] < cfg["min"]["candidate_edge"]
            ):
                reasons.append("candidate_edge")
            for k, v in cfg["max"].items():
                if watch[k] is not None and watch[k] > v:
                    reasons.append(k)
            if watch["edge_ratio"] < cfg["min"]["edge_ratio"]:
                reasons.append("edge_loss")
            if key == "ahe" and watch["gradient_ratio"] > cfg["max"]["noise_ratio"]:
                reasons.append("strong_ahe")
            if key.startswith("match") and watch["delta_ab"] > cfg["max"]["delta_ab"]:
                reasons.append("reference_risk")
            rows.append(
                dict(
                    image_id=row.image_id,
                    split=row.split,
                    method=key,
                    transform_ms=ms,
                    flags="|".join(reasons),
                    **m.measure(t),
                    **watch,
                    **detail,
                    light_span=span(t, a),
                    leaf_rms=t[a].std(),
                    **distances(base, distribution(t, a)[1]),
                )
            )
        h, p, _ = distribution(y)
        target = np.asarray(cfg["bank"][0])
        start = perf_counter()
        for _ in range(20):
            distribution(y)
        elapsed = (perf_counter() - start) * 50

        def err(x1, x2):
            return int(np.abs(x1.astype(int) - x2.astype(int)).max())

        ref = np.repeat(np.arange(256, dtype=np.uint8), target).reshape(1, -1)
        sk = exposure.match_histograms(y, ref)
        checks.append(
            dict(
                image_id=row.image_id,
                histogram_ms=elapsed,
                eq_cv=err(equal_lut(h)[y], cv2.equalizeHist(y)),
                direct_sk=err(
                    equal_lut(h, "direct")[y], np.floor(exposure.equalize_hist(y) * 255 + 0.5)
                ),
                inverse_sk=err(match_lut(h, target)[y], sk),
                interpolation_sk=err(match_lut(h, target, True)[y], sk),
                clahe_cv=err(tiled(y, 8, 2.0), tiled(y, 8, 2.0, optimized=True)),
            )
        )
    d = pd.DataFrame(rows)
    write(OUT / "method_comparison.csv", d)
    write(STUDY / "library_checks.csv", checks)
    groups = d.groupby(["split", "method"])
    agg = groups.agg(
        n=("image_id", "size"),
        median_ms=("transform_ms", "median"),
        p95_ms=("transform_ms", lambda x: x.quantile(0.95)),
        leaf_rms=("leaf_rms", "mean"),
        span=("light_span", "mean"),
        delta_ab=("delta_ab", "mean"),
        noise=("noise_ratio", "mean"),
        clip=("clip_gain", "mean"),
        edge=("edge_ratio", "mean"),
        candidate_edge=("candidate_edge", "mean"),
        cnr=("cnr", "mean"),
        failures=("flags", lambda x: int((x != "").sum())),
    )
    agg.to_csv(OUT / "ablation_results.csv")
    print(agg.loc["held"].round(4).to_string())


if __name__ == "__main__":
    study()
    simulate()
