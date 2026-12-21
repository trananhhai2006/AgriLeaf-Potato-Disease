"""Bảng kết quả theo nguồn, đối chứng thành phần và giới hạn lựa chọn sau dự đoán."""

import pandas as pd
import numpy as np
from .data import ST, OUT, write, read, CONFIG, save, SEED
from .evaluate import FIXED, KEYS
from .noise import CASES


def analyze():
    assert read(ST / "locked.json") == read(CONFIG)
    src = pd.read_csv(ST / "sources.csv")

    def stack(folder):
        return pd.concat(
            [pd.read_csv(ST / folder / (uid + ".csv")) for uid in src.image_id], ignore_index=True
        )

    d = stack("scores")
    est = stack("estimates")
    assert not d.duplicated(KEYS + ["method"]).any() and len(d) == len(CASES) * 100 * 17
    assert not est.duplicated(KEYS).any() and len(est) == len(CASES) * 100
    assert d.groupby("image_id").split.nunique().max() == 1
    assert d.groupby(KEYS).method.nunique().eq(17).all()
    assert (d.ssim.abs() <= 1.00001).all()
    d["ssim"] = d.ssim.clip(-1, 1)
    b = d[d.method == "identity"].set_index(KEYS)
    d = d.join(b[["mse", "flat_mae"]].add_prefix("input_"), on=KEYS, validate="m:1")
    d["flat_reduction"] = d.input_flat_mae - d.flat_mae
    d["win"] = d.mse < d.input_mse
    d["loss"] = d.mse > d.input_mse
    d["tie"] = d.mse == d.input_mse
    d["delta_psnr"] = np.where(
        d.kind == "clean",
        np.nan,
        d.psnr - d.input_mse.map(lambda m: 10 * np.log10(255**2 / m) if m > 0 else np.inf),
    )
    write(OUT / "synthetic_evaluation.csv", d)
    write(OUT / "noise_estimation.csv", est)
    clean = d[d.kind == "clean"]
    write(
        ST / "clean.csv",
        clean.groupby(["split", "method"])[["mse", "mae", "ssim", "loss"]].mean().reset_index(),
    )
    d = d[d.kind != "clean"].copy()
    assert np.isfinite(d.psnr).all()
    metrics = [
        "mae",
        "mse",
        "rmse",
        "psnr",
        "ssim",
        "leaf_mae",
        "candidate_mae",
        "edge",
        "edge_error",
        "texture",
        "delta_e",
        "delta_ab",
        "clipping",
        "flat_reduction",
        "win",
        "loss",
        "tie",
        "filter_ms",
        "rss",
    ]

    def grouped(keys):
        g = d.groupby(keys)
        t = g[metrics].mean()
        t["n"] = g.size()
        return t.reset_index()

    summary = grouped(["split", "method"])
    write(OUT / "ablation_results.csv", summary)
    for name in ["image_id", "label", "kind", "chosen"]:
        t = grouped(["split", "method", name])
        write(ST / ("by_" + name + ".csv"), t)
        if name == "image_id":
            write(OUT / "held_source_evaluation.csv", t[t.split == "held"])
    write(ST / "by_level.csv", grouped(["split", "method", "kind", "added", "rate"]))
    desc = d.groupby(["split", "method"])[metrics[:-5]].describe(percentiles=[0.05, 0.5, 0.95])
    desc.columns = ["_".join(k) for k in desc.columns]
    write(ST / "distributions.csv", desc.reset_index())
    write(ST / "worst.csv", d.nsmallest(len(d), "delta_psnr").groupby(["split", "method"]).head(5))
    oracle = b[["split", "label"]].reset_index().query('kind!="clean"').set_index(KEYS)
    for key, direction in [("psnr", 1), ("ssim", 1), ("mae", -1), ("edge_error", -1)]:
        table = d.pivot(index=KEYS, columns="method", values=key)
        table = table[["identity", *sorted(set(table) - {"identity"})]]
        oracle[key] = (direction * table).max(axis=1) * direction
        oracle["best_" + key] = (direction * table).idxmax(axis=1)
        oracle["gap_" + key] = direction * (oracle[key] - table.policy)
    oracle = oracle.join(
        d[d.method == "policy"].set_index(KEYS)[["chosen", "alpha", "kernel", "loss"]]
    )
    oracle["missed"] = (oracle.chosen == "identity") & (oracle.gap_psnr > 1e-8)
    write(OUT / "oracle.csv", oracle.reset_index())
    calibration = summary[(summary.split == "validation") & summary.method.isin(FIXED)]
    fixed = calibration.nlargest(1, "psnr").iloc[0].method
    means = d[d.split == "held"].groupby(["image_id", "method"])[["psnr", "ssim", "mae"]].mean()
    rng = np.random.default_rng(SEED)
    ci = []
    for control in ("identity", fixed):
        diff = means.xs("policy", level=1) - means.xs(control, level=1)
        samples = diff.to_numpy()[rng.integers(0, len(diff), (2000, len(diff)))].mean(1)
        for i, k in enumerate(diff):
            lo, hi = np.percentile(samples[:, i], [2.5, 97.5])
            ci.append(dict(control=control, metric=k, delta=diff[k].mean(), low=lo, high=hi))
    write(ST / "confidence.csv", ci)
    errors = []
    for split, t in est.groupby("split"):
        for kind in ["gaussian", "impulse"]:
            subset = t[t.kind == kind]
            for field in (
                ["sigma", "flat_sigma", "texture_sigma", "haar"]
                if kind == "gaussian"
                else ["extreme"]
            ):
                truth = subset.added if kind == "gaussian" else subset.rate
                e = subset[field] - truth
                errors.append(
                    dict(
                        split=split,
                        kind=kind,
                        field=field,
                        mae=e.abs().mean(),
                        rmse=np.sqrt((e**2).mean()),
                        bias=e.mean(),
                        r=truth.corr(subset[field]),
                        spearman=truth.corr(subset[field], method="spearman"),
                    )
                )
    write(ST / "estimation_error.csv", errors)
    write(
        ST / "estimation_levels.csv",
        est.groupby(["split", "kind", "added", "rate"])[
            ["sigma", "flat_sigma", "texture_sigma", "haar", "extreme", "isolated"]
        ]
        .mean()
        .reset_index(),
    )
    save(
        ST / "summary.json",
        dict(fixed=fixed, methods=d.method.nunique(), sources=len(src), variants=len(est)),
    )
    print(
        summary.query('split=="held"')[["method", "psnr", "ssim", "mae", "win", "loss", "tie"]]
        .round(5)
        .to_string(index=False)
    )
    print(oracle.groupby("split")[["mae", "psnr", "ssim", "gap_psnr", "missed"]].mean())
    print(ci)


if __name__ == "__main__":
    analyze()
