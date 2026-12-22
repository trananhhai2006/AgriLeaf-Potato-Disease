"""Đối chứng ghép cặp. Chọn nguồn theo nhóm M2 trước khi tạo biến thể."""

import cv2
import numpy as np
import pandas as pd
from .data import ST, OUT, ROOT, records, eligible, read, load, write, m, sha, CONFIG
from .noise import degrade

W = ST / "study"
OLD = ST / "v1"
CASES = (
    [("clean", 0, 0)]
    + [("gaussian", s, 0) for s in (1, 2, 3, 5, 7, 10, 15, 25, 40)]
    + [("impulse", 0, p) for p in (0.001, 0.01, 0.05, 0.1)]
    + [("random", 0, p) for p in (0.01, 0.04)]
    + [
        ("mixed", 12, 0.02),
        ("random_mix", 10, 0.03),
        ("jpeg", 15, 0),
        ("blur", 12, 0),
        ("impulse_blur", 0, 0.03),
        ("enhanced", 7, 0),
        ("uneven", 5, 0),
        ("jpeg", 0, 0),
        ("blur", 0, 0),
        ("post_hist", 7, 0),
    ]
)
SEED = 45642


def corrupt(x, uid, kind, s, p):
    # Dùng miền hạt giống riêng, giữ nguyên thứ tự phép biến đổi.
    z = degrade(x, f"{SEED}/{uid}", "random" if kind == "random_mix" else kind, s, p)
    if kind == "uneven":
        z = np.clip(np.rint(z * np.linspace(0.55, 1.2, z.shape[1])[None, :, None]), 0, 255).astype(
            "uint8"
        )
    if kind == "post_hist":
        v = cv2.cvtColor(z, cv2.COLOR_RGB2YCrCb)
        v[..., 0] = cv2.createCLAHE(2.0, (4, 4)).apply(v[..., 0])
        z = cv2.cvtColor(v, cv2.COLOR_YCrCb2RGB)
    return z


def split_sources():
    pool = eligible(records())
    old = pd.read_csv(ST / "sources.csv")
    avoid = set(pd.read_csv(OLD / "inspection_queue.csv").image_id)
    pool = pool[~pool.rgb_sha256.isin(old.rgb_sha256) & ~pool.image_id.isin(avoid)]
    parts = []
    for name, counts in [
        ("calibration", (27, 27, 6)),
        ("validation", (15, 14, 1)),
        ("held", (14, 14, 2)),
    ]:
        for (_, g), n in zip(
            pool[pool.split == name].groupby("label", sort=True), counts, strict=True
        ):
            parts.append(g.sample(n, random_state=SEED))
    d = pd.concat(parts)
    assert d.image_id.nunique() == d.rgb_sha256.nunique() == len(d) == 120
    d["used_m2_fit"] = d.image_id.isin(
        pd.read_csv(ROOT / "outputs/research/m02/optical_fit.csv").image_id
    )
    d["used_m1_fit"] = d.image.map(
        pd.read_csv(ROOT / "outputs/m01/quality.csv").set_index("image").calibration
    )
    d["m3_hash"] = d.image_id.map(pd.read_csv(ST / "inputs.csv").set_index("image_id").rgb_hash)
    assert d.m3_hash.nunique() == len(d)
    write(W / "sources.csv", d)
    print(d.groupby(["split", "label"]).size(), d.used_m2_fit.sum(), d.used_m1_fit.sum())


def inputs(split):
    if split == "held":
        assert (
            read(W / "locked.json") == read(CONFIG)
            and read(CONFIG)["parameters"]["version"] == "2.0"
        )
    for r in pd.read_csv(W / "sources.csv").query("split==@split").itertuples():
        x, a, b, q = load(r, True)
        assert sha(x.tobytes()) == r.m3_hash and q["mask_trusted"] and not q["review_required"]
        yield r, x, a, b, q


if __name__ == "__main__":
    split_sources()
