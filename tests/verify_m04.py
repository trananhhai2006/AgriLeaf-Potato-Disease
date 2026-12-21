"""Kiểm kê độc lập từ tệp và liên kết với danh sách nguồn. Không ghi ngược M1–M3."""

from pathlib import Path
import sys
from time import perf_counter
import json
import numpy as np
import pandas as pd
import cv2
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.m04.data import (
    M3,
    ST,
    OUT,
    CONFIG,
    m,
    records,
    cohort,
    load,
    read,
    save,
    sha,
    write,
)
from modules.m04_core.config import template, locked, digest
from modules.m04_spatial_filter import process_spatial
from modules.m04_core.template_matching import cosine


def verify():
    start = perf_counter()
    cv2.setNumThreads(1)
    assert read(CONFIG) == read(OUT / "parameters.json") == read(ST / "locked.json")
    cfg = locked()
    src = records()
    h = pd.read_csv(OUT / "m05_handoff.csv").set_index("image_id")
    assert h.index.is_unique and len(h) == 2152 and set(h.index) == set(src.image_id)
    assert set(h[h.inherited_review].index) == set(src[src.review].image_id)
    inp = pd.read_csv(ST / "inputs.csv").set_index("image_id")
    assert inp.index.is_unique and set(inp.index) == set(h.index)
    assert set(cohort(src).image_id) == set(pd.read_csv(ST / "sources.csv").image_id)
    assert (src.loc[src.image_id == cfg["template"]["image_id"], "split"] == "calibration").all()
    tm = template()
    t = cfg["template"]
    y = np.load(M3 / t["folder"] / "03_norm_local.npy", allow_pickle=False)
    assert np.array_equal(y[t["y"] : t["y"] + t["height"], t["x"] : t["x"] + t["width"]], tm)
    samples = set(h.groupby("filter").head(2).index) | set(
        h.groupby("inherited_review").head(1).index
    )
    manifests = []
    mx = 0.0
    for i, r in enumerate(src.itertuples(), 1):
        uid = r.image_id
        row = h.loc[uid]
        assert row.folder == r.folder == row.m02_folder == row.m03_folder
        folder = OUT / row.folder
        q = read(folder / "04_metrics.json")
        json.dumps(q, allow_nan=False)
        assert q["image_id"] == uid and q["config_sha256"] == digest(cfg) and q["source"] == r.image
        assert q["selected_filter"] == row["filter"] and q["review_required"] == row.review_required
        assert q["quality_before"]["version"] == q["quality_after"]["version"] == "2.1"
        with Image.open(folder / "04_rgb.png") as f:
            assert f.mode == "RGB"
            rgb = np.array(f)
        gray = np.load(folder / "04_spatial_clean.npy", allow_pickle=False)
        assert (
            gray.shape == (256, 256)
            and gray.dtype == np.uint8
            and np.array_equal(m.rgb_to_gray(rgb), gray)
        )
        assert inp.at[uid, "rgb_hash"] == q["upstream_hash"]
        if row["filter"] == "identity":
            assert sha(rgb.tobytes()) == q["upstream_hash"]
        else:
            assert not row.inherited_review and q["mask_trusted"]
            assert not q["candidate_evaluations"][-1]["reasons"]
        if r.review:
            assert row.review_required and row["filter"] == "identity"
        assert bool(q["template_matches"]) == (row.template_status == "match")
        for box in q["template_matches"]:
            x0, y0, w, l = [box[k] for k in ("x", "y", "width", "height")]
            assert 0 <= x0 <= 256 - w and 0 <= y0 <= 256 - l
            cut = gray[y0 : y0 + l, x0 : x0 + w]
            score = cosine(cut, cv2.resize(tm, (w, l)))
            mx = max(mx, abs(score - box["similarity_score"]))
            assert box["zncc"] >= cfg["matching"]["threshold"]
        if uid in samples or row["filter"] != "identity":
            x, a, b, report = load(r)
            assert not (b & ~a).any()
            replay = process_spatial(x, a, b, report)
            assert (
                np.array_equal(rgb, replay["rgb"])
                and replay["template_status"] == row.template_status
            )
        manifests.append(
            dict(image_id=uid, rgb_sha=sha(rgb.tobytes()), gray_sha=sha(gray.tobytes()))
        )
        if i % 500 == 0:
            print(i, flush=True)
    assert mx < 1e-5
    write(ST / "output_sha.csv", manifests)
    result = dict(
        images=len(h),
        artifacts=len(h) * 3,
        sha256_config=digest(cfg),
        inherited=int(h.inherited_review.sum()),
        missing=0,
        candidate_pixels_outside_leaf=0,
        cosine_max_error=mx,
        seconds=perf_counter() - start,
        real_world="PENDING HUMAN REVIEW",
    )
    save(ST / "batch_check.json", result)
    print(result)


if __name__ == "__main__":
    verify()
