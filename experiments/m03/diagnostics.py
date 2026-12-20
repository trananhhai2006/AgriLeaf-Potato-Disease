"""Phân tích bỏ lỡ sau khóa, không gọi từ thuật toán chính thức."""

from __future__ import annotations
import cv2
import pandas as pd
import numpy as np
from .data import m, load, write, sources
from .synthetic import degrade
from .cohort import OLD, WORK, check_lock, frozen, variants
from modules.m03_core.transforms import render
from modules.m03_core.evaluation import restoration


def historical():
    """Dựng lại quyết định cũ với chính hợp đồng V1 và xác minh từng PSNR."""
    policy, _ = frozen()
    old = pd.read_csv(OLD / "synthetic_evaluation.csv")
    test = old[(old.split == "held") & (old.method == "policy")].set_index(
        ["image_id", "kind", "level"]
    )
    items = sources()
    out = []
    for row in items[items.image_id.isin(test.index.get_level_values(0))].itertuples():
        x, y, a, b, report = load(row)
        for (uid, k, level), entry in test.loc[[row.image_id]].iterrows():
            damaged = degrade(x, uid, k, level - 1)
            r = policy(damaged, a, b, report)
            assert r["method"] == entry.chosen
            measures = restoration(y, r["gray"])
            assert np.isclose(measures["psnr"], entry.psnr)
            logs = dict(
                image_id=uid,
                kind=k,
                level=level,
                chosen=r["method"],
                decision=r["decision"],
                rejection="|".join(code for t in r["trials"] for code in t["reasons"]),
                alpha=0.25 if r["method"] != "identity" else 0,
                reference="e026e107e041cfa5" if r["method"] == "match" else None,
                **measures,
                **r["preservation"],
            )
            for key in ("before", "after"):
                d = r["m1_" + key]["quality_metrics"]
                logs.update(
                    {
                        key + "_" + name: d.get(name)
                        for name in (*m.METRICS, "illumination", "dct_noise", "noise_flat")
                    }
                )
            out.append(logs)
    assert len(out) == 165
    write(WORK / "history_replay.csv", out)


def alternatives():
    """Giữ cố định đầu vào và thay đúng một biến của phép khớp V1."""
    cfg = check_lock()
    d = pd.read_csv(WORK / "sources.csv")
    data = []
    for row in d[d.split == "held"].itertuples():
        x, y, a, b, _ = load(row)
        for k, n, z in variants(x, row.image_id):
            out = dict(image_id=row.image_id, kind=k, level=n)
            for mode, alpha, key in [
                ("golden", 0.25, "base"),
                ("golden", 0.1, "weak"),
                ("golden", 0.5, "strong"),
                ("median", 0.25, "median"),
                ("nearest", 0.25, "nearest"),
            ]:
                img = render(
                    z, "match", dict(cfg, reference=mode), a, b, scope="lut", strength=alpha
                )
                mse = np.mean((m.rgb_to_gray(img).astype(float) - y) ** 2)
                out[key] = 10 * np.log10(255**2 / mse)
            data.append(out)
    frame = pd.DataFrame(data)
    assert len(frame) == 825
    write(WORK / "alternatives.csv", frame)
    print(frame[["base", "weak", "strong", "median", "nearest"]].mean())
    print(frame[["weak", "strong", "median", "nearest"]].gt(frame["base"], axis=0).sum())


if __name__ == "__main__":
    cv2.setNumThreads(1)
    historical()
    alternatives()
