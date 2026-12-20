"""Đọc lại từng tệp bằng Pillow và NumPy, kiểm tra liên kết M2 mà không ghi M2."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter

import cv2
import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.m03.data import OUT, STUDY, M2, GOLD, CONFIG, save, sources, m
from modules.m03_core.config import checked
from modules.m03_core.decision import rebuild
from experiments.m03.cohort import WORK, OLD, check_lock


def verify() -> None:
    """Đối chiếu ảnh từ tham số, tra cứu lại M1, xác nhận ảnh hậu kiểm không đổi."""
    start = perf_counter()
    cv2.setNumThreads(1)
    doc = json.loads(CONFIG.read_text())
    assert doc == json.loads((OUT / "parameters.json").read_text())
    cfg = checked(doc)
    assert cfg == check_lock()
    assert sha256(GOLD.read_bytes()).hexdigest() == cfg["golden_sha256"]
    src = sources().set_index("image_id")
    assert set(cfg["audit_ids"]) == set(src.index[src.audit])
    assert set(cfg["calibration_ids"] + cfg["bank_ids"]) <= set(
        src.index[(src.split == "calibration") & ~src.audit]
    )
    assert not set(cfg["calibration_ids"]) & set(cfg["bank_ids"])
    golden = src.loc[cfg["bank_ids"][0]]
    assert np.array_equal(m.read_rgb(GOLD), m.read_rgb(M2 / golden.folder / "02_rgb.png"))
    for index, uid in enumerate(cfg["adaptive"]["ids"]):
        folder = M2 / src.at[uid, "folder"]
        y = np.load(folder / "02_photo.npy", allow_pickle=False)
        h = np.bincount(y[m.load_mask(folder / "02_leaf_mask.png")], minlength=256)
        assert np.array_equal(h, cfg["adaptive"]["bank"][index])
        if index < len(cfg["bank"]):
            assert uid == cfg["bank_ids"][index] and np.array_equal(h, cfg["bank"][index])

    def table(name):
        df = pd.read_csv(OUT / (name + ".csv")).set_index("image_id")
        assert df.index.is_unique and set(df.index) == set(src.index)
        return df

    hand = table("m04_handoff")
    qa = table("quality_comparison")
    for name in ("color_preservation", "noise_amplification", "benchmark"):
        table(name)
    assert set(pd.read_csv(OUT / "review_queue.csv").image_id) == set(hand[hand.review].index)
    assert set(hand.folder) == {
        f.relative_to(OUT).as_posix() for f in (OUT / "processing").glob("*/*") if f.is_dir()
    }
    hist = pd.read_csv(OUT / "histogram_statistics.csv")
    assert len(hist) == 8 * len(src) and not hist.duplicated(["image_id", "stage", "scope"]).any()
    assert set(hist.image_id) == set(src.index)
    cohort = pd.read_csv(WORK / "sources.csv")
    old_reviews = set(pd.read_csv(OLD / "review_queue.csv").image_id)
    assert len(old_reviews) == 518 and old_reviews <= set(hand[hand.review].index)
    assert not set(cohort.image_id) & set(pd.read_csv(OLD / "synthetic_evaluation.csv").image_id)
    assert not set(cohort.image_id) & set(cfg["adaptive"]["ids"])
    assert set(cfg["adaptive"]["ids"]) <= set(src.index[(src.split == "calibration") & ~src.audit])
    assert cohort.image_id.nunique() == cohort.rgb_sha256.nunique() == 100
    assert cohort.groupby("split").size().to_dict() == dict(calibration=50, validation=25, held=25)
    assert set(pd.read_csv(WORK / "search_v2.csv").image_id) <= set(
        cohort[cohort.split == "calibration"].image_id
    )
    assert set(pd.read_csv(WORK / "validation.csv").image_id) == set(
        cohort[cohort.split == "validation"].image_id
    )
    assert (cohort.set_index("image_id").split == src.loc[cohort.image_id, "split"]).all()
    checks = pd.read_csv(STUDY / "library_checks.csv")
    assert (checks[["eq_cv", "direct_sk", "interpolation_sk", "clahe_cv"]] <= 1).all().all()
    errors = np.zeros(4)
    protected = 0
    for i, (uid, row) in enumerate(src.iterrows(), 1):
        folder = OUT / row.folder
        assert hand.at[uid, "folder"] == hand.at[uid, "m02_folder"] == row.folder
        r = json.loads((folder / "03_metrics.json").read_text(encoding="utf8"))
        json.dumps(r, allow_nan=False)
        assert (
            r["config_sha256"] == doc["sha256"]
            and r["image_id"] == uid
            and r["source"] == row.image
        )
        assert r["method"] == qa.at[uid, "method"] == hand.at[uid, "method"]
        assert r["review_required"] == hand.at[uid, "review"] and r["audit"] == row.audit
        x = m.read_rgb(M2 / row.folder / "02_rgb.png")
        leaf = m.load_mask(M2 / row.folder / "02_leaf_mask.png")
        lesion = m.load_mask(M2 / row.folder / "02_disease_candidate_mask.png")
        assert not (lesion & ~leaf).any()
        with Image.open(folder / "03_rgb.png") as im:
            assert im.mode == "RGB"
            z = np.asarray(im)
        y = np.load(folder / "03_norm_local.npy", allow_pickle=False)
        assert y.shape == (256, 256) and y.dtype == np.uint8 and np.array_equal(m.rgb_to_gray(z), y)
        method = r["method"]
        assert (
            r["version"] == "2.0"
            and hand.at[uid, "alpha"] == r["parameters"]["alpha"] == r["blending_alpha"]
        )
        assert r["preservation"]["dark_change"] == 0
        if uid in old_reviews:
            assert method == "identity" and r["review_required"]
        if row.audit:
            assert r["review_required"] and method == "identity"
            protected += 1
        if method == "identity":
            assert np.array_equal(x, z)
        else:
            assert not r["review_required"] and r["mask_trusted"]
            assert any(t["method"] == method and not t["reasons"] for t in r["trials"])
            test = rebuild(x, m.rgb_to_gray(x), leaf, lesion, method, cfg, r["parameters"])
            assert np.array_equal(x[x.max(2) <= 50], z[x.max(2) <= 50])
            assert np.array_equal(np.diff(x.astype(int), axis=2), np.diff(z.astype(int), axis=2))
            assert np.array_equal(z, test) and not np.array_equal(x, z)
        for step, gray in (("before", m.rgb_to_gray(x)), ("after", y)):
            measured = m.measure(gray)
            report = r["m1_" + step]
            assert report["mode"] == "research" and report["version"] == "2.1"
            for k, key in enumerate(m.METRICS):
                errors[k] = max(
                    errors[k],
                    abs(measured[key] - qa.at[uid, step + "_" + key]),
                    abs(measured[key] - report["quality_metrics"][key]),
                )
        if i % 500 == 0:
            print(i, errors, flush=True)
    assert protected == 483 and errors.max() < 1e-10
    result = dict(
        images=len(src),
        artifacts=3 * len(src),
        protected=protected,
        outside=0,
        missing=0,
        errors=errors.tolist(),
        config=doc["sha256"],
        reference=cfg["golden_sha256"],
        seconds=perf_counter() - start,
        real_world="PENDING HUMAN REVIEW",
    )
    save(WORK / "batch_verified.json", result)
    print(result)


if __name__ == "__main__":
    verify()
