"""Cho điểm trên xác thực trước khi khóa. Không dùng ảnh giữ riêng."""

import numpy as np
import cv2
import pandas as pd
from modules.m04_core.policy import weights, blend
from modules.m04_core.filters import apply
from modules.m04_core.evidence import detect
from modules.m04_core.config import digest
from .data import ST, read, write, save, CONFIG, m
from .protocol import inputs, W, OLD, corrupt, SEED
from experiments.m03.evaluate import structural


def select():
    cv2.setNumThreads(1)
    base = read(OLD / "parameters.json")["parameters"]
    cal = pd.read_csv(W / "calibration_features.csv")
    val = pd.read_csv(W / "validation_features.csv")
    fit = read(W / "fit_evidence.json")
    fit.update(mixed=0.006, mix_floor=5.0)
    opts = [
        fit,
        dict(fit, floor=float(cal[cal.kind == "clean"].consensus.max() + 0.05), fraction=0.35),
    ]

    def score(p):
        truth = val.kind.isin(
            ["gaussian", "enhanced", "post_hist", "uneven", "mixed", "random_mix"]
        )
        pred = np.array([detect(v, p) in ("gaussian", "mixed") for v in val.to_dict("records")])
        assert not pred[val.kind == "clean"].any()
        return 2 * (truth & pred).sum() / (truth.sum() + pred.sum())

    pick = max(opts, key=score)
    print("F1", list(map(score, opts)), pick, flush=True)
    rows = []
    for j, (r, x, a, b, q) in enumerate(inputs("validation")):
        y = m.rgb_to_gray(x)
        for s in (2, 5, 10, 25, 40):
            noisy = corrupt(x, r.image_id, "gaussian", s, 0)
            u = m.rgb_to_gray(noisy)
            strength = weights(noisy, a, b)
            f = float(
                val.loc[
                    (val.image_id == r.image_id) & (val.kind == "gaussian") & (val.added == s),
                    "flat",
                ].iloc[0]
            )
            k = 3 if f < 14 else 5 if f < 29 else 7
            for method in ["guided", "bilateral"]:
                g = apply(u, method, k, color=max(3, 2 * f), space=2, eps=max(1, f * f))
                for alpha in (0, 0.1, 0.15, 0.25, 0.5, 0.75, 1.0):
                    v = m.rgb_to_gray(blend(noisy, g, alpha * strength))
                    e = v.astype(float) - y
                    rows.append(
                        dict(
                            image_id=r.image_id,
                            level="light" if f < 8 else "strong",
                            s=s,
                            method=method,
                            alpha=alpha,
                            mae=np.abs(e).mean(),
                            mse=(e * e).mean(),
                            ssim=structural(y, v),
                        )
                    )
        if j % 5 == 4:
            print(j + 1, flush=True)
    d = pd.DataFrame(rows)
    write(W / "plans.csv", d)
    choices = {}
    for level, g in d.groupby("level"):
        g = g.groupby(["method", "alpha"])[["mae", "mse", "ssim"]].mean()
        rank = g.assign(ssim=-g.ssim).rank().mean(axis=1)
        method, alpha = rank.idxmin()
        choices[level] = dict(name=method, alpha=alpha)
        print(level, choices[level], g.loc[(method, alpha)], flush=True)
    save(W / "selection.json", dict(evidence=pick, plans=choices))


def freeze():
    p = read(OLD / "parameters.json")["parameters"]
    p.update(
        version="2.0",
        study_seed=SEED,
        **read(W / "selection.json"),
        pose=read(W / "pose.json"),
        review_ids=sorted(pd.read_csv(OLD / "changed_pixels.csv").image_id.tolist()),
        safety=dict(
            edge=0.74,
            texture=0.72,
            light_texture=0.90,
            max_delta_e=12.0,
            max_saturation=14.0,
            min_gain=0.035,
        ),
    )
    doc = dict(parameters=p, sha256=digest(p))
    if (W / "locked.json").exists() and read(W / "locked.json") != doc:
        raise RuntimeError("Không thay khóa")
    for path in [W / "locked.json", ST / "locked.json", CONFIG]:
        save(path, doc)
    print(doc["sha256"])


if __name__ == "__main__":
    import sys

    if "lock" in sys.argv:
        freeze()
    else:
        select()
