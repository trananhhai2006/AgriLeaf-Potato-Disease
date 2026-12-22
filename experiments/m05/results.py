"""Tổng hợp cùng biến thể, lấy lại mẫu theo mã nguồn thay vì từng ảnh nhiễu."""

import pandas as pd
import numpy as np
from .data import LAB, OUT, SEED, save, write, read, CONFIG

KEY = ["image_id", "case"]
MET = [
    "psnr",
    "ssim",
    "mae",
    "mse",
    "rmse",
    "edge_error",
    "texture_error",
    "leaf_mae",
    "candidate_mae",
    "win",
    "tie",
    "loss",
]


def collect(name):
    paths = sorted((LAB / name).glob("*.csv"))
    assert len(paths) == 40
    df = pd.concat([pd.read_csv(p) for p in paths], ignore_index=True)
    assert set(df.config_hash) == {read(CONFIG)["sha256"]}
    assert set(df.image_id) == set(pd.read_csv(LAB / "sources.csv").query("split=='held'").image_id)
    return df


def run():
    d = collect("scores")
    diag = collect("decisions").set_index(KEY)
    assert len(diag) == 1000 and diag.index.is_unique
    assert not d.duplicated(KEY + ["method"]).any() and d.groupby("method").size().eq(1000).all()
    assert not diag[diag.kind == "control"].accepted.any()
    d["ssim"] = d.ssim.clip(-1, 1)
    ref = d[d.method == "identity"].set_index(KEY)
    d = d.join(ref.mse.rename("base"), on=KEY)
    d["win"] = d.mse < d.base
    d["tie"] = d.mse == d.base
    d["loss"] = d.mse > d.base
    write(OUT / "synthetic_evaluation.csv", d)
    write(LAB / "highpass.csv", collect("hp"))
    write(LAB / "decisions.csv", diag.reset_index())
    g = d[d.periodic]
    tables = []
    for name, group in [
        ("periodic", g),
        ("non_periodic", d[~d.periodic & (d.kind != "control")]),
        ("all_degraded", d[d.kind != "control"]),
    ]:
        tab = group.groupby("method")[MET].mean().reset_index()
        tab["scope"] = name
        tables.append(tab)
        if name == "periodic":
            print(tab[["method", "psnr", "ssim", "mae", "loss"]].round(5).to_string(index=False))
    write(OUT / "ablation_results.csv", pd.concat(tables))
    for keys, name in [
        (["case", "kind", "level", "method"], "by_case"),
        (["label", "method"], "by_label"),
        (["image_id", "method"], "held_source_evaluation"),
    ]:
        sub = d[d.kind != "control"] if name == "by_case" else g
        write(OUT / (name + ".csv"), sub.groupby(keys)[MET].mean().reset_index())
    summary = g.groupby("method")[MET[:6]].agg(
        ["mean", "median", "std", lambda z: z.quantile(0.05), lambda z: z.quantile(0.95)]
    )
    summary.columns = [
        a + "_" + b.replace("<lambda_0>", "p05").replace("<lambda_1>", "p95")
        for a, b in summary.columns
    ]
    write(LAB / "distribution.csv", summary.reset_index())
    t = d[d.method == "policy"].set_index(KEY)
    best = d.loc[d.groupby(KEY).mse.idxmin()].set_index(KEY)
    paired = diag.join(t[["base", "mse", "psnr", "ssim", "win", "loss", "tie"]])
    paired["oracle"] = best.method
    paired["ideal_mse"] = best.mse
    paired["ideal_psnr"] = best.psnr
    paired["ideal_ssim"] = d.groupby(KEY).ssim.max()
    paired["structural_psnr"] = (
        d[(d.edge_error <= 0.15) | (d.method == "identity")].groupby(KEY).psnr.max()
    )
    paired["gap"] = paired.ideal_psnr - paired.psnr
    paired["excess"] = paired.mse - paired.base
    paired["opportunity"] = paired.ideal_mse < paired.base
    paired["missed"] = ~paired.accepted & paired.opportunity
    paired["false_accept"] = paired.accepted & paired.loss
    paired["cause"] = np.select(
        [
            paired.false_accept,
            paired.missed & ~paired.detected,
            paired.missed & paired.reasons.notna(),
            paired.missed,
            paired.gap > 0.5,
        ],
        ["harmful", "no_peak", "safety", "blocked", "weaker_candidate"],
        default="other",
    )
    write(OUT / "oracle_analysis.csv", paired.reset_index())
    write(
        OUT / "synthetic_failures.csv",
        paired[paired.loss | paired.missed | (paired.periodic != paired.detected)]
        .sort_values("excess", ascending=False)
        .reset_index(),
    )
    write(
        OUT / "spectral_peak_statistics.csv",
        diag.groupby(["case", "kind"])
        .agg(
            n=("periodic", "size"),
            hits=("detected", "sum"),
            accepted=("accepted", "sum"),
            error=("bin_error", "mean"),
            orientation=("orientation_error", "mean"),
        )
        .reset_index(),
    )
    pos = paired[paired.periodic]
    accepted = pos[pos.accepted]
    tp = int(pos.detected.sum())
    fp = int(paired[~paired.periodic].detected.sum())
    report = dict(
        tp=tp,
        fp=fp,
        fn=len(pos) - tp,
        tn=len(paired) - len(pos) - fp,
        precision=tp / (tp + fp),
        recall=tp / len(pos),
        f1=2 * tp / (tp + fp + len(pos)),
        fpr=fp / (len(paired) - len(pos)),
        fnr=1 - tp / len(pos),
        controls=int(paired[paired.kind == "control"].tie.sum()),
        opportunities=int(pos.opportunity.sum()),
        missed=int(pos.missed.sum()),
        accepted=len(accepted),
        false_accept=int(accepted.loss.sum()),
        win=int(pos.win.sum()),
        tie=int(pos.tie.sum()),
        loss=int(pos.loss.sum()),
        ideal=pos.ideal_psnr.mean(),
        gap=pos.gap.mean(),
        structural=pos.structural_psnr.mean(),
        mean_bin_error=pos.bin_error.mean(),
        mean_angle_error=pos.orientation_error.mean(),
        frequency_error=pos.frequency_error.mean(),
        total_loss=int(paired.loss.sum()),
        nonperiodic_accept=int(paired[~paired.periodic].accepted.sum()),
    )
    gate = d[d.method == "blend"].set_index(KEY)
    opportunities = gate[gate.win & gate.periodic]
    report.update(
        gate_beneficial=len(opportunities),
        gate_missed=int((~diag.loc[opportunities.index, "accepted"]).sum()),
    )
    rng = np.random.default_rng(SEED)
    samples = rng.integers(0, 40, (2000, 40))
    boot = []
    for k in ["ssim", "psnr", "mae", "loss"]:
        a = g.groupby(["image_id", "method"])[k].mean().unstack()
        for method in ["identity", "m4"]:
            delta = (a.policy - a[method]).to_numpy()
            lo, hi = np.percentile(delta[samples].mean(1), [2.5, 97.5])
            boot.append(dict(metric=k, base=method, mean=delta.mean(), p025=lo, p975=hi))
    write(LAB / "confidence.csv", boot)
    print(report)
    save(LAB / "synthetic.json", report)


if __name__ == "__main__":
    run()
