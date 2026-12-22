"""Tổng hợp ghép cặp và giới hạn chọn lý tưởng. Không gọi từ API."""

import numpy as np
import pandas as pd
from .data import OUT, write, read, CONFIG
from .protocol import W, OLD, SEED

KEY = ["image_id", "case_id"]
METRICS = [
    "mae",
    "mse",
    "rmse",
    "psnr",
    "ssim",
    "edge_error",
    "texture",
    "delta_e",
    "delta_ab",
    "clipping",
    "leaf_mae",
    "candidate_mae",
    "flat_mae",
    "win",
    "tie",
    "loss",
    "unchanged",
]


def collect(history=False):
    folder = W / ("regression" if history else "scores")
    df = pd.concat([pd.read_csv(p) for p in sorted(folder.glob("*.csv"))], ignore_index=True)
    assert df.config_hash.unique().tolist() == [read(CONFIG)["sha256"]]
    assert not df.duplicated(KEY + ["method"]).any()
    base = df[df.method == "identity"][KEY + ["mse", "output_hash"]].rename(
        columns=dict(mse="baseline", output_hash="original")
    )
    assert len(base) == (625 if history else 780)
    table = df.merge(base, on=KEY, validate="m:1")
    table["win"] = table.mse < table.baseline
    table["loss"] = table.mse > table.baseline
    table["tie"] = table.mse == table.baseline
    table["unchanged"] = table.original == table.output_hash
    assert table.query("method=='policy'").new_flags.sum() == 0
    return table


def detection(df):
    rates = []
    noise = []
    pure = df[df.kind.isin(["gaussian", "clean", "impulse", "random"])]
    for level, group in pure[pure.kind.isin(["clean", "gaussian"])].groupby("added"):
        for name in ["flat", "global_sigma", "haar"]:
            err = group[name] - level
            noise.append(
                dict(
                    sigma=level,
                    method=name,
                    n=len(err),
                    bias=err.mean(),
                    mae=err.abs().mean(),
                    rmse=np.sqrt((err**2).mean()),
                )
            )
    for name, states, target in [
        ("gaussian", ["gaussian", "mixed"], ["gaussian"]),
        ("impulse", ["impulse", "mixed", "random"], ["impulse", "random"]),
    ]:
        for method in ["old_detected", "detected"]:
            pos = pure[pure.kind.isin(target)]
            neg = pure[~pure.kind.isin(target)]
            for level, g in [("all", pos)] + list(
                pos.groupby("added" if name == "gaussian" else ["kind", "rate"])
            ):
                tp = int(g[method].isin(states).sum())
                fp = int(neg[method].isin(states).sum())
                fn = len(g) - tp
                rates.append(
                    dict(
                        family=name,
                        level=str(level),
                        detector=method,
                        tp=tp,
                        fp=fp,
                        tn=len(neg) - fp,
                        fn=fn,
                        precision=tp / (tp + fp) if tp + fp else None,
                        recall=tp / len(g),
                        f1=2 * tp / (2 * tp + fp + fn),
                        fpr=fp / len(neg),
                        fnr=fn / len(g),
                    )
                )
    write(OUT / "light_noise_evaluation.csv", rates)
    write(OUT / "noise_estimation.csv", noise)


def oracle(g):
    # Mọi nhánh chính đều có cùng số cơ hội. Chỉ áp điều kiện lên ứng viên thay đổi.
    assert g.groupby("method").size().eq(750).all()
    idx = g.groupby(KEY).psnr.idxmax()
    choices = (
        g.loc[idx]
        .set_index(KEY)[["method", "psnr"]]
        .rename(columns=dict(method="best", psnr="ideal"))
    )
    choices["ideal_ssim"] = g.groupby(KEY).ssim.max()
    for name, mask in [("edge", g.edge_error <= 0.15), ("color", g.delta_ab <= 2)]:
        choices[name] = g[mask | g.unchanged].groupby(KEY).psnr.max()
    for arm in ["policy", "prior", "identity"]:
        choices[arm] = g[g.method == arm].set_index(KEY).psnr
        choices[arm + "_gap"] = choices.ideal - choices[arm]
    chosen = g[g.method == "policy"].set_index(KEY)
    choices["missed"] = chosen.unchanged & (choices.policy_gap > 0)
    choices["reason"] = chosen.reason
    choices["kind"] = chosen.kind
    choices["loss"] = chosen.loss
    write(OUT / "oracle_analysis.csv", choices.reset_index())
    print("Oracle", choices.mean(numeric_only=True), choices.missed.sum())
    print("missed", choices[choices.missed].reason.value_counts().head(10))


def main():
    g = collect()
    history = collect(True)
    old = pd.read_csv(OLD / "synthetic_evaluation.csv").query("method=='policy' and split=='held'")
    hist = history.query("method=='prior'").merge(
        old, on=["image_id", "kind", "added", "rate"], validate="1:1"
    )
    assert len(hist) == 625
    assert (hist.mse_x == hist.mse_y).all()
    write(
        W / "historical_replay.csv", hist[["image_id", "kind", "added", "rate", "mse_x", "mse_y"]]
    )
    write(OUT / "synthetic_evaluation.csv", g)
    write(W / "historical_scores.csv", history)
    detection(g[g.method == "policy"])
    mixed = ["switch_guided", "median_bilateral", "bilateral_median", "regional"]
    ids = g[g.method == mixed[0]].case_id.unique()
    subset = g[g.case_id.isin(ids) & g.method.isin(mixed + ["identity", "policy", "prior"])]
    write(W / "mixed.csv", subset.groupby(["kind", "method"])[METRICS].mean().reset_index())
    core = g[(g.kind != "clean") & ~g.method.isin(mixed)]
    oracle(core)
    summary = core.groupby("method")[METRICS].mean()
    print(summary[["psnr", "ssim", "mae", "edge_error", "win", "tie", "loss"]])
    write(OUT / "ablation_results.csv", summary.reset_index())
    real = pd.concat([g, history]).query("method in ['identity','prior','policy']")
    clean = real.query("kind=='clean'").groupby(["split", "method"]).unchanged.agg(["sum", "size"])
    print(clean)
    write(W / "controls.csv", clean.reset_index())
    paired = real.query("kind!='clean'")
    by = paired.groupby(["split", "method"])[METRICS].mean()
    print(by[["psnr", "ssim", "mae", "win", "tie", "loss"]])
    write(OUT / "v1_v2_comparison.csv", by.reset_index())
    write(
        W / "losses.csv",
        paired[paired.loss]
        .assign(excess=lambda x: x.mse - x.baseline)
        .sort_values("excess", ascending=False),
    )
    held = paired[paired.split == "held"]
    for name, keys in [
        ("family", ["kind", "added", "rate"]),
        ("group", ["label"]),
        ("kind", ["kind"]),
    ]:
        write(W / (name + ".csv"), held.groupby(keys + ["method"])[METRICS].mean().reset_index())
    means = held.groupby(["image_id", "method"])[METRICS].mean()
    write(OUT / "held_source_evaluation.csv", means.reset_index())
    draws = np.random.default_rng(SEED).integers(30, size=(2000, 30))
    rows = []
    for arm in ("prior", "identity"):
        delta = means.xs("policy", level=1) - means.xs(arm, level=1)
        for key in ("psnr", "ssim", "mae", "loss", "edge_error"):
            values = delta[key].to_numpy()
            lo, hi = np.percentile(values[draws].mean(1), [2.5, 97.5])
            rows.append(dict(base=arm, metric=key, delta=values.mean(), lower=lo, upper=hi))
    write(W / "confidence.csv", rows)
    print(pd.DataFrame(rows))


if __name__ == "__main__":
    main()
