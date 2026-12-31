"""Đối chiếu các đầu vào với danh mục đã nghiệm thu, tách theo nguồn."""

from pathlib import Path

import numpy as np

import pandas as pd
from modules import m01_quality as m
from experiments.m04.data import (
    eligible,
    records,
    ST,
    ROOT,
    OUT as M4,
    M2,
    M3,
    save,
    read,
    write,
    sha,
)

OUT = ROOT / "outputs/m05"
LAB = ROOT / "outputs/research/m05"
CONFIG = ROOT / "configs/m05_frequency.json"
SEED = 45605
CONFLICT = {"cb183430d7d4a9dc", "bb8afc21170d60d4"}


def simulated_report(report):
    """Keep M4 handoff metadata, excluding measurements of the clean image."""
    keys = ("module", "version", "image_id", "config_sha256", "review_required",
            "mask_trusted", "m5_decision", "periodic_noise")
    return {key: report[key] for key in keys}


def handoff():
    d = pd.read_csv(M4 / "m05_handoff.csv", dtype={"image_id": str})
    assert len(d) == d.image_id.nunique() == 2152
    assert d.m5_decision.value_counts().to_dict() == dict(review=520, insufficient_evidence=1632)
    assert d.periodic_noise.isna().all() and d["filter"].eq("identity").all()
    assert d.m1_before.sum() == d.m1_after.sum() == 399 and d.new_flags.isna().all()
    assert (d.review_required == d.m5_decision.eq("review")).all()
    assert set(d[d.prior_conflict].image_id) == CONFLICT and d.inherited_review.sum() == 518
    assert read(M4 / "parameters.json") == read(ROOT / "configs/m04_spatial_filter.json")
    path = ST / "study/output_sha.csv"
    assert sha(path.read_bytes()) == read(M4 / "verification.json")["manifest_hash"]
    return d.merge(pd.read_csv(path), validate="1:1", on="image_id", how="left").merge(
        pd.read_csv(ST / "inputs.csv")[["image_id", "leaf", "candidate"]],
        on="image_id",
        validate="1:1",
        how="left",
    )


def load(r, full=False):
    path = Path("processing") / r.label / r.image_id
    assert (
        Path(r.folder) == path
        and Path(r.leaf_mask) == path / "02_leaf_mask.png"
        and Path(r.lesion_mask) == path / "02_disease_candidate_mask.png"
    )
    assert (
        Path(r.rgb_output) == path / "04_rgb.png"
        and Path(r.gray_output) == path / "04_spatial_clean.npy"
        and Path(r.m1_report) == path / "04_metrics.json"
    )
    rgb = m.read_rgb(M4 / r.rgb_output)
    gray = np.load(M4 / r.gray_output, allow_pickle=False)
    q = read(M4 / r.m1_report)
    a, b = m.load_mask(M2 / r.leaf_mask), m.load_mask(M2 / r.lesion_mask)
    assert (
        q["image_id"] == r.image_id
        and q["review_required"] == r.review_required
        and q["mask_trusted"] == r.mask_trusted
    )
    assert q["quality_after"]["version"] == "2.1" and q["periodic_noise"] is None
    assert rgb.shape == (256, 256, 3) and a.shape == b.shape == gray.shape == (256, 256)
    assert (
        gray.dtype == np.uint8 and np.array_equal(m.rgb_to_gray(rgb), gray) and not (b & ~a).any()
    )
    assert [sha(v.tobytes()) for v in (rgb, gray, a, b)] == [
        r.rgb_sha,
        r.gray_sha,
        r.leaf,
        r.candidate,
    ]
    if full:
        for name, attr in [
            ("04_rgb.png", "rgb_file"),
            ("04_metrics.json", "report_file"),
            ("04_spatial_clean.npy", "gray_file"),
        ]:
            assert sha((M4 / path / name).read_bytes()) == getattr(r, attr)
        pre = read(M3 / r.m3_report)
        roi = read(M2 / path / "02_metrics.json")
        assert (
            pre["image_id"] == roi["image_id"] == r.image_id
            and roi["leaf_pixels"] == a.sum()
            and roi["lesion_pixels"] == b.sum()
        )
        assert pre["review_required"] == q["inherited_review"] and q["upstream_hash"] == r.rgb_sha
    q.update(m5_decision=r.m5_decision)
    return rgb, gray, a, b, q


def rows():
    return handoff().rename(
        columns={
            "04_rgb.png": "rgb_file",
            "04_metrics.json": "report_file",
            "04_spatial_clean.npy": "gray_file",
        }
    )


def split():
    pool = eligible(records())
    old = pd.concat([pd.read_csv(p / "sources.csv") for p in (ST, ST / "study")])
    d = rows()
    pool = pool[
        ~pool.rgb_sha256.isin(old.rgb_sha256) & ~pool.image_id.isin(d[d.review_required].image_id)
    ]
    parts = []
    for name, nums in [
        ("calibration", (31, 31, 8)),
        ("validation", (20, 20)),
        ("held", (19, 18, 3)),
    ]:
        for (_, g), n in zip(pool[pool.split == name].groupby("label"), nums, strict=True):
            parts.append(g.sample(n, random_state=SEED))
    u = pd.concat(parts)[["image_id", "label", "split", "rgb_sha256"]].merge(
        d[["image_id", "rgb_sha", "split"]], on=["image_id", "split"], validate="1:1"
    )
    assert u.image_id.nunique() == u.rgb_sha.nunique() == u.rgb_sha256.nunique() == len(u) == 150
    u["m2_fit"] = u.image_id.isin(
        pd.read_csv(ROOT / "outputs/research/m02/optical_fit.csv").image_id
    )
    u["m1_fit"] = u.image_id.isin(
        pd.read_csv(ROOT / "outputs/m01/quality.csv")
        .query("calibration==True")
        .image.map(m.image_id)
    )
    if (LAB / "sources.csv").exists():
        assert pd.read_csv(LAB / "sources.csv").image_id.tolist() == u.image_id.tolist()
    write(LAB / "sources.csv", u)
    print(u.groupby(["split", "label"]).size(), u[["m1_fit", "m2_fit"]].sum(), flush=True)


def subset(split):
    if split == "held":
        from modules.m05_core.config import locked

        if (
            read(CONFIG) != read(LAB / "locked.json")
            or sha((LAB / "sources.csv").read_bytes()) != locked()["source_hash"]
        ):
            raise ValueError("Sai khóa dữ liệu hoặc cấu hình trước khi đánh giá")
    ids = pd.read_csv(LAB / "sources.csv").query("split==@split")
    d = rows().merge(ids[["image_id", "rgb_sha"]], validate="1:1")
    assert len(d) == len(ids) and d.split.eq(split).all() and not d.review_required.any()
    return d


if __name__ == "__main__":
    split()
    d = rows()
    for i, r in enumerate(d.itertuples(), 1):
        load(r, True)
        if i % 300 == 0:
            print(i, flush=True)
    save(
        LAB / "inputs.json",
        dict(
            n=len(d),
            review=int(d.review_required.sum()),
            m4_manifest=read(M4 / "verification.json")["manifest_hash"],
        ),
    )
    print("PASS", len(d))
