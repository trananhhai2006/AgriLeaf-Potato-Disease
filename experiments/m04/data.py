"""Kiểm tra hợp đồng M3, tách nguồn trước khi sinh nhiễu."""

from pathlib import Path
import json, hashlib
import cv2
import numpy as np
import pandas as pd
from modules import m01_quality as m

ROOT = Path(__file__).resolve().parents[2]
M2 = ROOT / "outputs/m02"
M3 = ROOT / "outputs/m03"
OUT = ROOT / "outputs/m04"
ST = ROOT / "outputs/research/m04"
CONFIG = ROOT / "configs/m04_spatial_filter.json"
TEMPLATE = ROOT / "data/template.png"
SEED = 45604


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def save(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps(d, ensure_ascii=False, allow_nan=False, indent=2, default=lambda x: x.item())
        + "\n",
        encoding="utf8",
    )


def write(p, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(p, index=False, encoding="utf-8-sig", na_rep="NA")


def sha(b):
    return hashlib.sha256(b).hexdigest()


HASH3 = read(ROOT / "configs/m03_histogram.json")["sha256"]
HASH2 = read(ROOT / "configs/m02_processing.json")["sha256"]


def records():
    df = pd.read_csv(M3 / "m04_handoff.csv")
    assert len(df) == df.image_id.nunique() == 2152 and df.review.sum() == 518
    assert set(df.image) == {p.relative_to(m.SOURCE).as_posix() for p in m.image_paths()}
    assert df.method.eq("identity").sum() == 1533 and df.dark_change.sum() == 0
    assert (df.image.map(m.image_id) == df.image_id).all()
    assert read(M3 / "verification.json")["config"] == HASH3
    assert read(M3 / "parameters.json") == read(ROOT / "configs/m03_histogram.json")
    assert read(M2 / "parameters.json") == read(ROOT / "configs/m02_processing.json")
    return df


def load(r, inspect=False):
    folder = Path("processing") / r.label / r.image_id
    if Path(r.folder) != folder or Path(r.m02_folder) != folder:
        raise ValueError(r.image_id)
    q = read(M3 / folder / "03_metrics.json")
    x = m.read_rgb(M3 / folder / "03_rgb.png")
    a, b = [
        m.load_mask(M2 / folder / ("02_" + key + "_mask.png"))
        for key in ("leaf", "disease_candidate")
    ]
    if (
        q["image_id"] != r.image_id
        or q["source"] != r.image
        or q["review_required"] != r.review
        or q["config_sha256"] != HASH3
        or q["method"] != r.method
    ):
        raise ValueError(r.image_id)
    if inspect:
        z = read(M2 / folder / "02_metrics.json")
        assert z["config_sha256"] == HASH2 and z["image_id"] == r.image_id
        assert z["leaf_pixels"] == a.sum() and z["lesion_pixels"] == b.sum() and not (b & ~a).any()
        assert (
            q["m1_after"]["version"] == "2.1"
            and q["version"] == "2.0"
            and (not r.review or r.method == "identity")
        )
        assert x.shape == (256, 256, 3) and a.shape == b.shape == x.shape[:2]
        y = np.load(M3 / folder / "03_norm_local.npy", allow_pickle=False)
        assert y.dtype == np.uint8 and np.array_equal(m.rgb_to_gray(x), y)
    return x, a, b, q


def eligible(df):
    base = ROOT / "outputs/research"
    taken = set()
    for name in [
        "m01/v2/synthetic_fit",
        "m01/v2/synthetic_hold",
        "m01/v21/new_fit",
        "m01/v21/new_hold",
        "m03/v1/synthetic_evaluation",
        "m03/optimization/sources",
    ]:
        taken.update(pd.read_csv(base / (name + ".csv"), usecols=["image_id"]).image_id)
    pairs = pd.read_csv(base / "m02/near_duplicates.csv")
    taken.update(pairs.a)
    taken.update(pairs.b)
    cfg = read(M3 / "parameters.json")["parameters"]
    taken.update(cfg["adaptive"]["ids"])
    taken.update(cfg["calibration_ids"])
    raw = pd.read_csv(base / "m02/sources.csv")
    assert raw.groupby("rgb_sha256").split.nunique().max() == 1
    pool = df.merge(raw[["image_id", "split", "rgb_sha256"]], validate="1:1")
    assert len(pool) == 2152
    pool = (
        pool[~pool.image_id.isin(taken) & ~pool.review]
        .drop_duplicates("rgb_sha256")
        .sort_values("image_id")
    )
    return pool


def cohort(df):
    pool = eligible(df)
    rows = []
    for split, n in [("calibration", 50), ("validation", 25), ("held", 25)]:
        parts = pool[pool.split == split].groupby("label")
        for label, t in parts:
            rows.append(
                t.sample(n // 5 if label.endswith("healthy") else 2 * n // 5, random_state=SEED)
            )
    d = pd.concat(rows)
    assert len(d) == d.image_id.nunique() == d.rgb_sha256.nunique() == 100
    return d


def audit():
    cv2.setNumThreads(1)
    df = records()
    d = cohort(df)
    print(d.groupby(["split", "label"]).size(), flush=True)
    write(ST / "sources.csv", d)
    rows = []
    for i, r in enumerate(df.itertuples(), 1):
        x, a, b, q = load(r, True)
        rows.append(
            dict(
                image_id=r.image_id,
                rgb_hash=sha(x.tobytes()),
                leaf=sha(a.tobytes()),
                candidate=sha(b.tobytes()),
                review=r.review,
                area=a.sum(),
                spots=b.sum(),
            )
        )
        if i % 400 == 0:
            print(i, flush=True)
    table = pd.DataFrame(rows)
    assert set(table.image_id) == set(df.image_id)
    assert table.merge(d).rgb_hash.nunique() == 100
    write(ST / "inputs.csv", rows)
    c = pd.read_csv(M3 / "quality_comparison.csv")
    assert c.after_legacy.sum() == 243
    for loc in [ROOT / "outputs/research/m03/v1", M3]:
        s = pd.read_csv(loc / "color_preservation.csv")
        print(s[s.method != "identity"][["noise_ratio", "edge_ratio", "candidate_edge"]].mean())
    print("verified", len(rows))


if __name__ == "__main__":
    audit()
