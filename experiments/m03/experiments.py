"""Kiểm chứng chéo đường đo thực nghiệm với API, đo hai bản trên cùng máy."""

from __future__ import annotations

from time import perf_counter
import json
import cv2
import numpy as np
import pandas as pd
import psutil

from modules.m03_histogram import process_histogram
from modules.m03_core.evaluation import restoration
from .cohort import WORK, OLD, SEED, frozen, variants, clean_report, check_lock
from .data import load, write, save, sources, OUT
from .evaluate import KEYS


def paired():
    """Cùng phạm vi nghiên cứu, luân phiên thứ tự để giảm thiên lệch do lần đầu."""
    cfg = check_lock()
    cv2.setNumThreads(1)
    v1, _ = frozen()
    pool = sources()
    # Cùng tập ảnh, lấy cả ảnh từng đổi và từng giữ nguyên. Không hiệu chuẩn.
    original = pd.read_csv(OLD / "quality_comparison.csv")
    ids = set()
    for changed in (False, True):
        ids.update(
            original[original.method.ne("identity") == changed]
            .sample(12, random_state=SEED)
            .image_id
        )
    results = []
    for r in pool[pool.image_id.isin(ids)].itertuples():
        x, _, a, b, report = load(r)
        for rep in range(2):
            pair = [("v1", v1), ("v2", process_histogram)]
            for name, api in pair if rep == 0 else pair[::-1]:
                start = perf_counter()
                z = api(x, a, b, report, "research")
                elapsed = (perf_counter() - start) * 1000
                assert (
                    z["method"] == original.set_index("image_id").at[r.image_id, "method"]
                    if name == "v1"
                    else z["version"] == cfg["version"]
                )
                results.append(
                    dict(
                        image_id=r.image_id,
                        version=name,
                        repeat=rep,
                        method=z["method"],
                        ms=elapsed,
                        rss_mib=psutil.Process().memory_info().rss / 2**20,
                    )
                )
    d = pd.DataFrame(results)
    write(WORK / "paired_time.csv", d)
    print(d.groupby("version").ms.quantile([0.5, 0.95]))


def verify_replay():
    """Chạy lại từng nhóm bằng API công khai và đối chiếu số liệu."""
    check_lock()
    cv2.setNumThreads(1)
    d = pd.read_csv(OUT / "synthetic_evaluation.csv")
    src = sources()
    assert len(d) == 52800 and d.groupby(KEYS).method.nunique().eq(16).all()
    assert (
        d.groupby("image_id").split.nunique().max() == 1
        and d.groupby("image_id").size().eq(528).all()
    )
    assert d.groupby("method").size().eq(3300).all()
    assert set(d.image_id) == set(pd.read_csv(WORK / "sources.csv").image_id)
    assert set(d[d.split == "held"].image_id) == set(
        pd.read_csv(OUT / "held_source_evaluation.csv").image_id
    )
    assert set(d[d.split == "held"].image_id).isdisjoint(
        pd.read_csv(OLD / "synthetic_evaluation.csv").image_id
    )
    assert len(pd.read_csv(OUT / "policy_comparison.csv")) == 3300
    assert d.merge(src[["image_id", "split"]], on=["image_id", "split"], validate="m:1").shape[
        0
    ] == len(d)
    assert (
        np.isfinite(
            d[["mae", "mse", "rmse", "psnr", "ssim", "leaf_mae", "noise", "edge", "delta_ab"]]
        )
        .all()
        .all()
    )
    assert np.allclose(d.mse, d.rmse**2) and np.allclose(d.psnr, 10 * np.log10(255**2 / d.mse))
    assert d.alpha.between(0, 1).all()
    policy = d[d.method == "v2"]
    sample = policy.groupby(["split", "chosen"]).head(1)
    errors = []
    for r in src[src.image_id.isin(sample.image_id)].itertuples():
        x, y, a, b, q = load(r)
        cases = sample[sample.image_id == r.image_id]
        for kind, level, z in variants(x, r.image_id):
            group = cases[(cases.kind == kind) & (cases.level == level)]
            if group.empty:
                continue
            row = group.iloc[0]
            result = process_histogram(z, a, b, clean_report(q))
            scores = restoration(y, result["gray"])
            assert row.chosen == result["method"] and np.isclose(
                result["blending_alpha"], row.alpha
            )
            assert abs(row.psnr - scores["psnr"]) < 1e-6 and abs(row.mae - scores["mae"]) < 1e-4
            errors.append(abs(row.ssim - scores["ssim"]))
    assert len(errors) == len(sample) and max(errors) < 0.0001
    audit = json.loads((WORK / "batch_verified.json").read_text())
    audit.update(
        replayed=len(errors),
        ssim_error=max(errors),
        variants=3300,
        methods=16,
        source_count=100,
        prior_review=518,
        synthetic_gate=json.loads((WORK / "research_gate.json").read_text()),
    )
    save(OUT / "verification.json", audit)
    print(audit)


if __name__ == "__main__":
    paired()
    verify_replay()
