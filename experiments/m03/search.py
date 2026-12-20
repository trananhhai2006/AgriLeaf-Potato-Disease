"""Thí nghiệm hiệu chuẩn riêng, lưu mọi cặp tham số kể cả kết quả xấu."""

import cv2
import pandas as pd
import numpy as np
import json
from modules.m03_core.adaptive import ALPHAS, select_reference, soft_match, blend, regional
from modules.m03_core.histogram import distribution, distances
from modules.m03_core.transforms import render
from .data import write, m, load, save, sources
from .cohort import WORK, baseline, SEED
from .synthetic import degrade


def banks():
    base = baseline()
    cfg = json.loads((base / "parameters.json").read_text())["parameters"]
    ids = pd.read_csv(base / "reference_selection.csv").image_id.head(32).tolist()
    src = sources()
    assert set(ids) <= set(src[(src.split == "calibration") & ~src.audit].image_id)
    assert not set(ids) & set(pd.read_csv(WORK / "sources.csv").image_id)
    rows = []
    for uid in ids:
        _, y, a, _, _ = load(next(src[src.image_id == uid].itertuples()))
        rows.append(distribution(y, a)[0].tolist())
    assert rows[:11] == cfg["bank"]
    return cfg, rows, ids


def search():
    cv2.setNumThreads(1)
    cfg, bank, ids = banks()
    subset = (
        pd.read_csv(WORK / "sources.csv")
        .query("split=='calibration'")
        .sample(12, random_state=SEED)
    )
    rows = []
    for src in subset.itertuples():
        x, y, a, b, _ = load(src)
        for i, kind in enumerate(("dark", "contrast", "bright", "uneven", "shadow", "highlight")):
            z = degrade(x, f"{SEED}/{src.image_id}", kind, 1)
            t = m.rgb_to_gray(z)
            p = distribution(t, a)[1]

            def add(family, name, u, **kw):
                d = u.astype(np.float32) - y
                rows.append(
                    dict(
                        image_id=src.image_id,
                        kind=kind,
                        family=family,
                        name=name,
                        mae=float(np.abs(d).mean()),
                        mse=float(np.mean(d * d)),
                        leaf_mae=float(np.abs(d[a]).mean()),
                        **kw,
                    )
                )

            for n in (1, 5, 11, 20, 32):
                for ref in (
                    ["golden"]
                    if n == 1
                    else ["mean", "nearest", "robust", "median", "weighted", "quantile"]
                ):
                    q = select_reference(bank[:n], ref, p)
                    v = soft_match(t, a, q)
                    add(
                        "reference",
                        f"{ref}_{n}",
                        m.rgb_to_gray(blend(z, t, v, 0.5)),
                        size=n,
                        ref=ref,
                        **distances(p, q),
                    )
            v = soft_match(t, a, select_reference(bank[:11], "golden", p))
            local = regional(t, a, b)
            for k in (2, 4, 8, 16):
                for c in (0.5, 1.0, 1.5, 2.0, 3.0, 4.0):
                    w = cv2.createCLAHE(c, (k, k)).apply(t)
                    add("clahe", f"{k}_{c}", m.rgb_to_gray(blend(z, t, w, 0.25)), grid=k, clip=c)
            weight = np.minimum(1, cv2.distanceTransform(a.astype("uint8"), 2, 5) / 6)
            local_weight = np.minimum(1.0, np.abs(local.astype(float) - t) / 32)
            for alpha in ALPHAS:
                for key, field, u in [
                    ("global", 1, v),
                    ("leaf", weight, v),
                    ("regional", 1, local),
                    ("variable", local_weight, local),
                ]:
                    add("blend", key, m.rgb_to_gray(blend(z, t, u, field * alpha)), alpha=alpha)
            for space in ("Y", "L", "V", "safe"):
                out = render(z, "match", cfg, a, b, scope="lut", strength=0.25, space=space)
                pixels = z.max(2) <= 50

                def lab(xx):
                    return cv2.cvtColor(xx.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)[..., 1:]

                d = np.linalg.norm(lab(out) - lab(z), axis=2)
                add(
                    "color",
                    space,
                    m.rgb_to_gray(out),
                    ab=d[a].mean(),
                    dark_ab=d[pixels].mean() if pixels.any() else None,
                )
        print(src.image_id, flush=True)
    table = pd.DataFrame(rows)
    write(WORK / "search_v2.csv", table)
    picked = {}
    for family in ("reference", "clahe"):
        t = table[table.family == family].groupby("name")[["mae", "mse", "leaf_mae"]].mean()
        order = t.rank().mean(axis=1).sort_values()
        picked[family] = order.index[0]
        print(t.loc[order.head(4).index])
    ref, n = picked["reference"].split("_")
    grid, clip = picked["clahe"].split("_")
    save(
        WORK / "fit.json",
        dict(
            ref=ref,
            size=int(n),
            grid=int(grid),
            clip=float(clip),
            bank=bank[: int(n)],
            ids=ids[: int(n)],
        ),
    )


if __name__ == "__main__":
    search()
