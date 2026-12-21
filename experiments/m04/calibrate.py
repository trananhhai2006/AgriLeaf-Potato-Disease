"""Đo trên nguồn hiệu chuẩn. Tách bộ chọn khỏi ảnh dùng để chấm."""

from itertools import product
import cv2
import pandas as pd
import numpy as np
from modules.m04_core.filters import apply
from modules.m04_core.noise_analysis import analyze
from .data import ST, TEMPLATE, write, save, load, sha, m, cohort, records
from .noise import CASES, degrade


def template(df):
    best = -1
    for r in df.sort_values("image_id").head(12).itertuples():
        x, a, b, q = load(r)
        y = m.rgb_to_gray(x)
        box = lambda v: cv2.boxFilter(v.astype("float32"), -1, (24, 24))[12:-11:6, 12:-11:6]
        vals = box(y.astype(float) ** 2) - box(y) ** 2
        fraction = box(b)
        score = np.where((box(a) > 0.999) & (fraction > 0.1) & (fraction < 0.8), vals, -1)
        if score.max() > best:
            best = float(score.max())
            i, j = [int(n) * 6 for n in np.unravel_index(score.argmax(), score.shape)]
            t = y[i : i + 24, j : j + 24]
            info = dict(
                image_id=r.image_id,
                folder=r.folder,
                x=j,
                y=i,
                width=24,
                height=24,
                variance=best,
                split=r.split,
                source=r.image,
            )
    if best < 0:
        raise ValueError("Không có vùng mẫu phù hợp")
    buf = cv2.imencode(".png", t)[1].tobytes()
    if TEMPLATE.exists() and TEMPLATE.read_bytes() != buf:
        raise RuntimeError("Không ghi đè mẫu có sẵn")
    if not TEMPLATE.exists():
        TEMPLATE.write_bytes(buf)
    info["sha256"] = sha(buf)
    save(ST / "template.json", info)


def specs():
    for kind in ("mean", "binomial", "median"):
        for k in (3, 5, 7, 9):
            yield dict(name=kind, k=k)
    for k, s in product([3, 5, 7, 9, 11], [0.3, 0.5, 0.8, 1.0, 1.2, 1.5, 2.0, 3.0]):
        yield dict(name="gaussian", k=k, sigma=s)
    for k, c, s in product([3, 5, 7, 9], [12, 30, 60], [1, 3]):
        yield dict(name="bilateral", k=k, color=c, space=s)
    for k, e in product([3, 5, 9], [25, 100, 400, 900]):
        yield dict(name="guided", k=k, eps=e)
    for k in [5, 7, 9]:
        yield dict(name="adaptive_median", k=k)
    for h in [5, 10, 20, 30]:
        yield dict(name="nlm", h=h)
    yield dict(name="weighted", k=3)
    yield dict(name="wiener", k=5, sigma=15)


def main():
    cv2.setNumThreads(1)
    df = cohort(records())
    assert df.image_id.tolist() == pd.read_csv(ST / "sources.csv").image_id.tolist()
    cal = df[df.split == "calibration"]
    template(cal)
    rows = []
    grid = []
    opts = list(specs())
    for i, r in enumerate(cal.sample(frac=1, random_state=45604).itertuples()):
        x, a, b, q = load(r)
        y = m.rgb_to_gray(x)
        for kind, s, p in CASES:
            z = m.rgb_to_gray(degrade(x, r.image_id, kind, s, p))
            d, _, _ = analyze(z)
            rows.append(dict(image_id=r.image_id, kind=kind, added=s, rate=p, **d))
            if i < 6 and (kind in ("gaussian", "impulse", "random", "mixed", "clean")):
                for j, kw in enumerate(opts):
                    u = apply(z, **kw)
                    diff = np.abs(u.astype("float32") - y)
                    grid.append(
                        dict(
                            image_id=r.image_id,
                            kind=kind,
                            added=s,
                            rate=p,
                            idx=j,
                            mae=diff.mean(),
                            mse=(diff**2).mean(),
                            leaf_mae=diff[a].mean(),
                            **kw,
                        )
                    )
        if i % 10 == 0:
            print("calibration", i, flush=True)
    t = pd.DataFrame(rows)
    write(ST / "calibration.csv", t)
    write(ST / "grid.csv", grid)
    clean = t[t.kind == "clean"]
    # Thêm biên một mức lượng tử hoặc tám điểm trên 256².
    thresholds = dict(
        gauss=max(2.0, float(clean.sigma.max() + 1)),
        salt=max(0.0003, float(clean.extreme.max() + 8 / 65536)),
        random=max(0.002, float(clean.isolated.max() + 8 / 65536)),
    )
    z = pd.DataFrame(grid)
    choice = {}
    for (kind, s, p), v in z.groupby(["kind", "added", "rate"]):
        g = v.groupby("idx")[["mae", "mse", "leaf_mae"]].mean()
        score = g.rank().mean(axis=1)
        choice[f"{kind}-{int(s)}-{p}"] = [opts[j] for j in score.nsmallest(4).index]
    save(ST / "fit.json", dict(thresholds=thresholds, ranking=choice))
    print(thresholds)
    print(
        t.groupby(["kind", "added", "rate"])[["sigma", "flat_sigma", "extreme", "isolated"]]
        .mean()
        .round(5)
        .to_string()
    )
    print(choice)


if __name__ == "__main__":
    main()
