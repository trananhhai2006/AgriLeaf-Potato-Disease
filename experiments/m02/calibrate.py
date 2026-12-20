"""Chọn đích và giới hạn thay đổi trước khi mở phần giữ riêng."""
import json
import cv2
import numpy as np
import pandas as pd

from modules import m01_quality as m
from modules.m02_core import correction as c, leaf
from .design import OUT, OLD


def calibrate() -> None:
    """Chọn đích và dải bền vững từ ảnh hiệu chuẩn có mặt nạ khả dụng."""
    cv2.setNumThreads(1)
    df = pd.read_csv(OUT / "sources.csv").query("split=='calibration'")
    prior = json.loads((OLD / "parameters.json").read_text())
    stats = json.loads((m.ROOT / "outputs/research/m01/v2/parameters.json").read_text())["stats"]
    cfg = dict(version="2.0", seed=45602, leaf=json.loads((OUT / "leaf_choice.json").read_text()),
               delta_limit=stats["mask_delta"]["p95"], ref_limit=stats["ref_error"]["p95"],
               bounds=prior["bounds"][:2], global_target=prior["target"])
    rows = []
    for r in df.itertuples():
        rgb = m.read_rgb(m.SOURCE / r.image)
        y = m.rgb_to_gray(rgb)
        field, t = leaf.adaptive_seed(rgb, cfg["leaf"]["method"], cfg["leaf"]["fraction"])
        def at(offset):
            return leaf.clean(field > t+offset, cfg["leaf"]["size"], largest=True, shape=cfg["leaf"]["shape"])
        mask = at(0)
        rows.append(dict(image_id=r.image_id, image=r.image, global_mean=y.mean()/255,
                         local=y[mask].mean()/255 if mask.any() else None, area=mask.mean(),
                         delta=leaf.sensitivity(y, mask), drift=(at(2) ^ at(-2)).mean()))
    base = pd.DataFrame(rows)
    base.to_csv(OUT / "optical_fit.csv", index=False)
    cfg["drift_limit"] = float(base.drift.quantile(.99))
    good = base[(base.area >= .1) & (base.area < 1) & (base.delta <= cfg["delta_limit"]) &
                (base.drift <= cfg["drift_limit"])]
    lo, target, hi = good.local.quantile([.05, .50, .95])
    cfg.update(leaf_target=target, leaf_low=lo, leaf_high=hi)
    tests = []
    for row in good[(good.local < lo) | (good.local > hi)].itertuples():
        x = m.read_rgb(m.SOURCE / row.image)
        mask = leaf.segment(x, cfg["leaf"])
        gamma = c.propose(c.candidates(m.rgb_to_gray(x), mask, cfg), cfg)
        if gamma == 1:
            continue
        for space in ("RGB", "Y", "V", "L"):
            z = c.correct(x, gamma, space)
            measures = c.distances(x, z, mask)
            measures["mask_change"] = float((leaf.segment(z, cfg["leaf"]) ^ mask).mean())
            tests.append(dict(image_id=row.image_id, space=space, gamma=gamma,
                              error=abs(m.rgb_to_gray(z)[mask].mean()/255-target), **measures))
    tests = pd.DataFrame(tests)
    tests.to_csv(OUT / "color_trials.csv", index=False)
    order = tests.groupby("space")[["delta_ab", "hue_shift", "error", "clip_gain", "mask_change"]].median()
    order["rank"] = order.rank().mean(axis=1)
    cfg["space"] = str(order["rank"].idxmin())
    selected = tests[tests.space == cfg["space"]]
    high = ["delta_ab","hue_shift","sat_shift","clip_gain","noise_ratio","mask_change"]
    cfg["max_change"] = selected[high].quantile(.95).clip(lower=0.).to_dict()
    cfg["min_keep"] = selected[["edge_ratio","gradient_ratio"]].quantile(.05).clip(upper=1.).to_dict()
    print(order, cfg)
    (OUT / "optical_choice.json").write_text(json.dumps(cfg, indent=2, allow_nan=False))


if __name__ == "__main__":
    calibrate()
