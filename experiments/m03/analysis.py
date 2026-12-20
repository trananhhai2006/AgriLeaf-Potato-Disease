"""Chấm sau khóa, ghép cặp theo biến thể, lấy mẫu lại theo nguồn."""

from __future__ import annotations
import json
import numpy as np
import pandas as pd
from .cohort import WORK, OLD, SEED, check_lock
from .data import OUT, STUDY, write, save
from .evaluate import KEYS

METRICS = [
    "mae",
    "mse",
    "rmse",
    "psnr",
    "ssim",
    "leaf_mae",
    "delta_ab",
    "delta_e",
    "dark_ab",
    "edge",
    "clip_gain",
    "noise",
    "span_error",
]


def oracle(d: pd.DataFrame, policy: str) -> pd.DataFrame:
    """Tính cực trị riêng từng chỉ số. Không truyền kết quả về bộ chọn."""
    tables = []
    for k in ["psnr", "ssim", "mae"]:
        w = d.pivot(index=KEYS, columns="method", values=k)
        assert w.notna().all().all()
        # Khi hòa, ưu tiên giữ nguyên rồi đến các phương pháp còn lại theo tên.
        w = w[["identity", *sorted(set(w) - {"identity"})]]
        score = w if k != "mae" else -w
        tables.append(
            pd.DataFrame(
                {
                    "best_" + k: score.idxmax(axis=1),
                    "oracle_" + k: score.max(axis=1) * (1 if k != "mae" else -1),
                    "regret_" + k: score.max(axis=1) - score[policy],
                }
            )
        )
    return pd.concat(tables, axis=1).reset_index()


def bootstrap(d: pd.DataFrame) -> list:
    """Lấy 2.000 mẫu lại, mỗi cụm là mọi biến thể của một ảnh gốc."""
    out = []
    rng = np.random.default_rng(SEED)
    means = d.groupby(["image_id", "method"])[["mae", "psnr", "ssim"]].mean()
    for other in ("identity", "v1", "match_v1", "match_v2"):
        diff = means.xs("v2", level=1) - means.xs(other, level=1)
        samples = diff.to_numpy()[rng.integers(0, len(diff), (2000, len(diff)))].mean(1)
        for i, k in enumerate(diff):
            lo, hi = np.percentile(samples[:, i], [2.5, 97.5])
            out.append(
                dict(
                    other=other, metric=k, delta=diff[k].mean(), low=lo, high=hi, sources=len(diff)
                )
            )
    return out


def synth():
    cfg = check_lock()
    src = pd.read_csv(WORK / "sources.csv")

    def join(area):
        return pd.concat(
            [pd.read_csv(WORK / area / (uid + ".csv")) for uid in src.image_id], ignore_index=True
        )

    d = join("measured")
    notes = join("notes")
    assert len(notes) == 3300 and len(d) == 3300 * 16
    assert not d.duplicated(KEYS + ["method"]).any() and not notes.duplicated(KEYS).any()
    base = d[d.method == "identity"][KEYS + ["psnr", "mae", "ssim"]]
    d = d.merge(base, on=KEYS, validate="m:1", suffixes=("", "_base"))
    d["delta_psnr"] = d.psnr - d.psnr_base
    d["improved"] = d.delta_psnr > 1e-8
    d["worse"] = d.delta_psnr < -1e-8
    d["equal_psnr"] = ~(d.worse | d.improved)
    d["kept"] = d.chosen == "identity"
    write(OUT / "synthetic_evaluation.csv", d)
    limit = oracle(d, "v2")
    for k in ("psnr", "mae", "ssim"):
        v = d.pivot(index=KEYS, columns="method", values=k)
        for method in (
            "identity",
            "v1",
            "v2",
            "match_v1",
            "clahe_v1",
            "match_v2",
            "adaptive_blend",
            "regional",
            "adaptive_clahe",
        ):
            limit = limit.join(v[method].rename(method + "_" + k), on=KEYS)
    notes = notes.merge(limit, on=KEYS, validate="1:1")
    notes["missed_v1"] = (notes.v1 == "identity") & (notes.oracle_psnr > notes.identity_psnr + 1e-8)
    notes["missed_v2"] = (notes.v2 == "identity") & (notes.oracle_psnr > notes.identity_psnr + 1e-8)
    notes["v1_regret"] = notes.oracle_psnr - notes.v1_psnr
    notes["v2_worse"] = notes.v2_psnr < notes.identity_psnr - 1e-8
    notes["match_vs_clahe"] = (notes.v1 == "match") & (notes.clahe_v1_psnr > notes.match_v1_psnr)
    notes["clahe_vs_match"] = notes.v1.str.contains("clahe") & (
        notes.match_v1_psnr > notes.clahe_v1_psnr
    )
    fields = ["alpha", "reference", "delta_ab", "delta_e", "edge", "noise", "clip_gain"]
    for version in ("v1", "v2"):
        info = d[d.method == version].set_index(KEYS)[fields].add_prefix(version + "_")
        notes = notes.join(info, on=KEYS, validate="1:1")
    notes["v2_decision"] = np.select(
        [notes.review, notes.issues.isna(), notes.v2.eq("identity")],
        ["Giữ để rà soát", "Không có nhu cầu", "Bác các ứng viên"],
        default="Chấp nhận",
    )
    write(OUT / "policy_comparison.csv", notes)
    write(
        WORK / "oracle_history.csv", oracle(pd.read_csv(OLD / "synthetic_evaluation.csv"), "policy")
    )
    scores = d.groupby(["split", "method"])
    means = scores[METRICS + ["improved", "worse", "kept", "equal_psnr"]].mean()
    means["median_ms"] = scores.ms.median()
    means["process_rss_max_mib"] = scores.working_mib.max()
    means["n"] = scores.size()
    write(OUT / "ablation_results.csv", means.reset_index())
    summary = []
    for (split, method), g in scores:
        for metric in METRICS:
            u = g[metric].dropna()
            if len(u):
                summary.append(
                    dict(
                        split=split,
                        method=method,
                        metric=metric,
                        n=len(u),
                        mean=u.mean(),
                        median=u.median(),
                        std=u.std(),
                        p05=u.quantile(0.05),
                        p95=u.quantile(0.95),
                        minimum=u.min(),
                        maximum=u.max(),
                    )
                )
    write(WORK / "distributions.csv", summary)
    for key in ("kind", "level", "label", "chosen", "image_id"):
        t = (
            d.groupby(["split", "method", key])[METRICS + ["improved", "worse", "equal_psnr"]]
            .mean()
            .reset_index()
        )
        write(WORK / ("by_" + key + ".csv"), t)
        if key == "image_id":
            write(OUT / "held_source_evaluation.csv", t[t.split == "held"])
    for k, sub in [
        ("illumination", ["uneven", "shadow", "highlight"]),
        ("noise", ["uneven_gaussian", "uneven_impulse", "uneven_blur", "uneven_jpeg"]),
    ]:
        write(
            OUT / (k + "_evaluation.csv"),
            d[d.kind.isin(sub)]
            .groupby(["split", "kind", "level", "method"])[METRICS + ["worse", "improved"]]
            .mean()
            .reset_index(),
        )
    write(WORK / "worst.csv", d.sort_values("delta_psnr").groupby(["split", "method"]).head(5))
    held = d[d.split == "held"]
    write(WORK / "confidence.csv", bootstrap(held))
    h = means.loc["held"]
    print(h[["mae", "psnr", "ssim", "noise", "worse", "improved"]])
    wins = all(
        h.at["v2", "mae"] < h.at[key, "mae"]
        and h.at["v2", "psnr"] > h.at[key, "psnr"]
        and h.at["v2", "ssim"] > h.at[key, "ssim"]
        for key in ("identity", "v1")
    )
    save(WORK / "research_gate.json", dict(plan=cfg["adaptive"]["plan"], beats_both=bool(wins)))
    val = pd.read_csv(WORK / "validation.csv")
    rerun = val[val.plan == cfg["adaptive"]["plan"]].merge(
        d[(d.split == "validation") & (d.method == "v2")],
        on=KEYS,
        suffixes=("_old", "_new"),
        validate="1:1",
    )
    assert len(rerun) == 825 and (rerun.method_old == rerun.chosen).all()
    assert np.allclose(rerun.psnr_old, rerun.psnr_new, atol=1e-5)


def audit_reviews():
    """Hậu kiểm trên cùng mã, không suy ra chẩn đoán bệnh."""
    old = pd.read_csv(OLD / "quality_comparison.csv")
    new = pd.read_csv(OUT / "quality_comparison.csv")
    hand = pd.read_csv(OUT / "m04_handoff.csv")
    assert set(old[old.review].image_id) <= set(new[new.review].image_id)
    compare = old.merge(
        new, on=["image_id", "label", "split"], suffixes=("_old", "_new"), validate="1:1"
    )
    write(WORK / "paired_real.csv", compare)
    base = pd.read_csv(STUDY / "input.csv")
    q = hand[hand.review].merge(
        base[["image_id", "dispute", "lost_all", "api_review"]], validate="1:1"
    )
    assert len(q) == int(hand.review.sum())
    write(OUT / "review_queue.csv", q)
    fit = pd.read_csv(WORK / "search_v2.csv")
    for family, target in (
        ("reference", "reference_evaluation"),
        ("blend", "blending_experiments"),
        ("clahe", "clahe_experiments"),
    ):
        write(OUT / (target + ".csv"), fit[fit.family == family].dropna(axis=1, how="all"))
    for key in ("golden_reference.json", "reference_selection.csv"):
        (OUT / key).write_bytes((OLD / key).read_bytes())
    risk = hand[hand.processing_uncertainty]
    write(WORK / "uncertain.csv", risk)
    print(hand.groupby(["method", "alpha"]).size())
    print(q.groupby(["inherited_review", "m3_review"]).size())


if __name__ == "__main__":
    synth()
    audit_reviews()
