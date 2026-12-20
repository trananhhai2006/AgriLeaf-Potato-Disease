"""Chọn quy tắc trên xác thực, không truy cập ảnh giữ riêng."""

from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
from time import sleep
import json
import cv2
import numpy as np
import pandas as pd
from modules.m03_core.config import digest
from modules.m03_core.decision import choose
from modules.m03_core.policy import profile
from modules.m03_core.evaluation import restoration
from .data import m, save, write, load
from .cohort import WORK, baseline, variants, SEED

PLANS = {"fixed": (0.25, False), "adaptive": (0.65, False), "regional": (0.65, True)}


def proposed(plan):
    cfg = json.loads((baseline() / "parameters.json").read_text())["parameters"]
    fit = json.loads((WORK / "fit.json").read_text())
    cap, local = PLANS[plan]
    cfg.update(
        version="2.0",
        adaptive=dict(
            **fit,
            tiles=6,
            regional=local,
            cap=cap,
            seed=SEED,
            plan=plan,
            policy="adaptive",
            dark=[50, 115],
            alphas=[0.15, 0.35, 0.50, 0.65],
        ),
    )
    return cfg


def replay_logs(uid):
    file = WORK / "baseline" / (uid + ".jsonl")
    if not file.exists():
        raise FileNotFoundError(file)
    rows = [json.loads(x) for x in file.read_text(encoding="utf8").splitlines()]
    assert len(rows) == 33
    return rows


def decide(z, a, b, prior, cfg):
    """Dùng lại chẩn đoán M1 trên ảnh suy giảm, giữ đúng điều kiện của API."""
    before = prior["m1_before"]
    if prior["review_required"] or not prior["issues"]:
        return z, before, None, []

    def assess(im, full):
        return m.assess_quality(im, a, "research", mask_trusted=True)

    pre = profile(m.rgb_to_gray(z), a, cfg)
    return choose(z, a, b, pre, prior["issues"], before, cfg, assess)


def validate(item):
    cv2.setNumThreads(1)
    r = SimpleNamespace(**item)
    assert r.split == "validation"
    x, y, a, b, _ = load(r)
    for _ in range(300):
        if (WORK / "baseline" / (r.image_id + ".jsonl")).exists():
            break
        sleep(2)
    old = replay_logs(r.image_id)
    opts = {k: proposed(k) for k in PLANS}
    results = []
    for (kind, level, z), prior in zip(variants(x, r.image_id), old, strict=True):
        assert (kind, level) == (prior["kind"], prior["level"])
        for name, cfg in opts.items():
            if name == "regional" and "lighting" not in prior["issues"]:
                results.append(dict(results[-1], plan=name))
                continue
            img, _, pick, _ = decide(z, a, b, prior, cfg)
            results.append(
                dict(
                    image_id=r.image_id,
                    kind=kind,
                    level=level,
                    plan=name,
                    method=pick["method"] if pick else "identity",
                    **restoration(y, m.rgb_to_gray(img)),
                )
            )
    return results


def tune():
    d = pd.read_csv(WORK / "sources.csv")
    rows = []
    with ProcessPoolExecutor(2) as pool:
        for i, block in enumerate(
            pool.map(validate, d[d.split == "validation"].to_dict("records")), 1
        ):
            rows.extend(block)
            print("validation", i, flush=True)
    v = pd.DataFrame(rows)
    assert len(v) == 25 * 33 * len(PLANS)
    write(WORK / "validation.csv", v)
    t = v.groupby("plan")[["mae", "psnr", "ssim"]].mean()
    score = t.assign(mae=-t.mae).rank(ascending=False).mean(axis=1)
    # Phá hòa bằng phương án ít nhánh nhất.
    key = min(PLANS, key=lambda k: score[k])
    print(t, key, flush=True)
    cfg = proposed(key)
    save(WORK / "candidate.json", dict(parameters=cfg, sha256=digest(cfg)))


if __name__ == "__main__":
    tune()
