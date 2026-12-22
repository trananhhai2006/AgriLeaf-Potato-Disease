"""Đối chiếu độc lập các bảng, kết quả sau phủ quyết và dấu vết đầu ra."""

import numpy as np
import pandas as pd
from .protocol import W, OLD
from .data import read, save, write, OUT, CONFIG, sha
from .results import KEY, METRICS


def finish():
    report = read(W / "batch_check.json")
    assert report["sha256_config"] == read(CONFIG)["sha256"] == read(W / "locked.json")["sha256"]
    assert read(OUT / "parameters.json") == read(CONFIG)
    sources = pd.read_csv(W / "sources.csv")
    assert len(sources) == sources.image_id.nunique() == sources.m3_hash.nunique() == 120
    checks = pd.read_csv(W / "output_sha.csv")
    hand = pd.read_csv(OUT / "m05_handoff.csv")
    assert len(checks) == checks.image_id.nunique() == len(hand) == hand.image_id.nunique() == 2152
    assert set(checks.image_id) == set(hand.image_id)
    assert set(pd.read_csv(OLD / "inspection_queue.csv").image_id) <= set(
        hand[hand.review_required].image_id
    )
    assert hand.new_flags.isna().all()
    assert len(list((OUT / "processing").rglob("04_metrics.json"))) == 2152
    assert checks.iloc[:, -3:].apply(lambda x: x.str.fullmatch("[0-9a-f]{64}")).all().all()
    data = pd.read_csv(OUT / "synthetic_evaluation.csv")
    raw = data.query("method=='identity'").set_index(KEY)
    g = pd.read_csv(W / "fallback.csv").set_index(KEY)
    assert len(g) == 780 and g.index.is_unique and set(g.index) == set(raw.index)
    assert set(g.index.get_level_values(0)) == set(sources.query("split=='held'").image_id)
    assert g.config_hash.eq(report["sha256_config"]).all()
    g["unchanged"] = g.output_hash == raw.output_hash.reindex(g.index)
    diff = g.mse - raw.mse.reindex(g.index)
    g["win"] = diff < 0
    g["tie"] = diff == 0
    g["loss"] = diff > 0
    assert g[g.kind == "clean"].unchanged.all()
    new = g[g.kind != "clean"].copy()
    oracle = pd.read_csv(OUT / "oracle_analysis.csv").set_index(KEY)
    oracle["guarded"] = new.psnr
    oracle["guarded_gap"] = oracle.ideal - oracle.guarded
    oracle["guarded_missed"] = new.unchanged & (oracle.guarded_gap > 0)
    assert (oracle.guarded_gap >= -1e-6).all()
    write(OUT / "oracle_analysis.csv", oracle.reset_index())
    write(W / "release_failures.csv", new[new.loss].reset_index())
    write(
        W / "release_family.csv",
        new.groupby(["kind", "added", "rate"])[METRICS].mean().reset_index(),
    )
    summary = pd.read_csv(OUT / "v1_v2_comparison.csv")
    summary = summary[summary.method != "guarded"]
    extra = dict(split="replay", method="guarded", **new[METRICS].mean().to_dict())
    write(OUT / "v1_v2_comparison.csv", pd.concat([summary, pd.DataFrame([extra])]))
    frame = pd.read_csv(OUT / "held_source_evaluation.csv")
    write(
        OUT / "held_source_evaluation.csv",
        pd.concat(
            [
                frame[frame.method != "guarded"],
                new.groupby(["image_id", "method"])[METRICS].mean().reset_index(),
            ]
        ),
    )
    q = pd.read_csv(OUT / "template_rotation_evaluation.csv").query("method=='official'")
    assert len(q) == 840 and set(q.image_id) == set(g.index.get_level_values(0))
    write(
        W / "by_class.csv",
        hand.groupby("label")
        .agg(
            n=("image_id", "size"),
            identity=("filter", lambda x: (x == "identity").sum()),
            review=("review_required", "sum"),
            inherited=("inherited_review", "sum"),
            before=("m1_before", "sum"),
            after=("m1_after", "sum"),
            matches=("template_status", lambda x: (x == "match").sum()),
            noise=("noise_estimate", "mean"),
            after_noise=("residual_noise", "mean"),
            edge=("edge_ratio", "mean"),
            texture=("texture_ratio", "mean"),
            delta_e=("delta_e", "mean"),
        )
        .reset_index(),
    )
    upstream = read(W / "protected.json")
    assert upstream["count"] == 34561
    report.update(
        upstream=upstream,
        manifest_hash=sha((W / "output_sha.csv").read_bytes()),
        review=int(hand.review_required.sum()),
        synthetic_sources=len(sources),
        new_flags=int(hand.new_flags.notna().sum()),
        release_replay=extra,
        missed=int(oracle.guarded_missed.sum()),
        gap=oracle.guarded_gap.mean(),
        policy="guarded",
        research="PARTIAL",
    )
    save(OUT / "verification.json", report)
    print(report)


if __name__ == "__main__":
    finish()
