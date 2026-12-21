"""Đối chiếu sau xử lý. Ghi chú mâu thuẫn M1 và bảo toàn quyết định đã khóa."""

import cv2
import numpy as np
import pandas as pd
from modules.m04_spatial_filter import process_spatial
from modules.m04_core.evaluation import structure
from .data import ST, OUT, CONFIG, read, save, load, records, write, m
from .noise import CASES, degrade


def finish():
    cv2.setNumThreads(1)
    doc = read(CONFIG)
    batch = read(ST / "batch_check.json")
    assert doc == read(OUT / "parameters.json") == read(ST / "locked.json")
    assert doc["sha256"] == batch["sha256_config"] == read(OUT / "run.json")["config"]

    def table(name):
        return pd.read_csv(OUT / (name + ".csv"))

    h = table("m05_handoff")
    inputs = records().set_index("image_id", drop=False)
    assert set(h.image_id) == set(inputs.index) and h.image_id.is_unique
    for name in [
        "noise_statistics",
        "filter_selection",
        "template_matching",
        "color_preservation",
        "structure_preservation",
        "benchmark",
    ]:
        df = table(name)
        assert set(df.image_id) == set(h.image_id) and df.image_id.is_unique
    assert set(table("review_queue").image_id) == set(h[h.review_required].image_id)
    assert set(table("failure_cases").image_id) >= set(h[h.review_required].image_id)
    assert not (h.inherited_review & (~h.review_required | h["filter"].ne("identity"))).any()
    full = (
        h.merge(table("color_preservation"))
        .merge(table("structure_preservation"))
        .merge(table("benchmark"))
    )
    assert len(full) == len(h)
    full["changed"] = full["filter"].ne("identity")
    full["matched"] = full.template_status.eq("match")
    for key in ("label", "inherited_review"):
        groups = full.groupby(key)
        t = groups[["changed", "matched", "review_required", "m1_before", "m1_after"]].sum()
        t["images"] = groups.size()
        t = t.join(
            groups[
                [
                    "noise_estimate",
                    "residual_noise",
                    "delta_e",
                    "delta_ab",
                    "edge_ratio",
                    "texture_ratio",
                    "api_ms",
                ]
            ].mean()
        )
        write(ST / ("real_" + key + ".csv"), t.reset_index())
    # Đo lại trên toàn bộ điểm, kể cả điểm có dấu hiệu xung.
    diagnostics = []
    for row in h[h["filter"] != "identity"].itertuples():
        x, a, b, _ = load(inputs.loc[row.image_id])
        after = m.read_rgb(OUT / row.folder / "04_rgb.png")
        q = read(OUT / row.folder / "04_metrics.json")
        changed = (x != after).any(2)
        diagnostics.append(
            dict(
                image_id=row.image_id,
                changed=changed.sum(),
                inside_leaf=(changed & a).sum(),
                inside_candidate=(changed & b).sum(),
                new_flags="|".join(
                    k
                    for k, v in q["quality_after"]["policy_flags"].items()
                    if v and not q["quality_before"]["policy_flags"][k]
                ),
                **structure(x, after, a, b, np.zeros_like(a)),
            )
        )
    write(OUT / "changed_pixels.csv", diagnostics)
    h["inspect_before_m5"] = (
        h.review_required
        | (h.m1_after & ~h.m1_before)
        | (h.noise_uncertainty & h["filter"].ne("identity"))
    )
    write(OUT / "m05_handoff.csv", h)
    write(OUT / "inspection_queue.csv", h[h.inspect_before_m5])
    src = pd.read_csv(ST / "sources.csv")
    data = table("synthetic_evaluation")
    assert len(data) == 100 * len(CASES) * 17 and data.method.nunique() == 17
    assert data.split.equals(data.image_id.map(src.set_index("image_id").split))
    assert len(table("noise_estimation")) == 2500 and len(table("oracle")) == 2400
    assert (
        len(table("held_source_evaluation")) == 25 * 17 and len(table("ablation_results")) == 3 * 17
    )
    assert len(table("template_evaluation")) == 25 * 12 * 3
    speed = table("separable_benchmark")
    assert len(speed) == 180 and speed.max_error.max() < 1e-8
    # Chỉ dùng dữ liệu quan sát được tại thời điểm lọc.
    replay = 0
    for r in src.groupby("split").head(1).itertuples():
        x, a, b, q = load(r)
        meta = {
            k: q[k]
            for k in [
                "image_id",
                "version",
                "module",
                "config_sha256",
                "review_required",
                "mask_trusted",
            ]
        }
        for kind, s, p in [CASES[i] for i in (0, 4, 10, 19)]:
            noisy = degrade(x, r.image_id, kind, s, p)
            result = process_spatial(noisy, a, b, meta)
            run = data[
                (data.image_id == r.image_id)
                & (data.method == "policy")
                & (data.kind == kind)
                & (data.added == s)
                & (data.rate == p)
            ].iloc[0]
            assert result["selected_filter"] == run.chosen
            assert np.isclose(
                np.mean((result["gray"].astype(float) - m.rgb_to_gray(x)) ** 2), run.mse, rtol=1e-10
            )
            replay += 1
    check = ST / "upstream_check.json"
    result = dict(
        **batch,
        upstream=read(check) if check.exists() else None,
        benchmark_rows=len(speed),
        sources=len(src),
        synthetic_rows=len(data),
        replayed=replay,
        handoff=len(h),
        inspect_before_m5=int(h.inspect_before_m5.sum()),
        template_scenes=300,
    )
    save(OUT / "verification.json", result)
    print(result)


if __name__ == "__main__":
    finish()
