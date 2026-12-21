"""Chọn cấu hình trên xác thực, sau đó khóa trước khi mở tập giữ riêng."""

import cv2
import pandas as pd
import numpy as np
from .data import ST, CONFIG, HASH3, load, save, write, read, m, SEED
from .noise import CASES, degrade
from modules.m04_core.config import digest
from modules.m04_core.noise_analysis import analyze
from modules.m04_core.policy import choose
from skimage.metrics import structural_similarity


def proposed():
    cal = pd.read_csv(ST / "calibration.csv")
    thresholds = read(ST / "fit.json")["thresholds"]
    # Phân tách xung hỗn hợp khỏi cực trị do cắt mức khi thêm Gaussian mạnh.
    hi = cal[cal.kind == "gaussian"].extreme.quantile(0.99)
    lo = cal[cal.kind == "mixed"].extreme.quantile(0.01)
    thresholds["mixed"] = float((hi + lo) / 2)
    return dict(
        version="1.0",
        seed=SEED,
        m3_hash=HASH3,
        thresholds=thresholds,
        matching=read(ST / "matching.json"),
        template=read(ST / "template.json"),
        gain=0.08,
        min=dict(
            edge_ratio=0.70,
            leaf_edge=0.70,
            candidate_edge=0.70,
            texture_ratio=0.56,
            candidate_texture=0.56,
            color_edge=0.65,
        ),
        max=dict(edge_ratio=1.20, delta_ab=2.0, clip_gain=0.004, halo=14.0, dark_change=0),
    )


def run():
    cv2.setNumThreads(1)
    cfg = proposed()
    df = pd.read_csv(ST / "sources.csv")
    plans = [("guided", 0.75), ("bilateral", 1.0), ("gaussian", 0.5)]
    rows = []
    for i, r in enumerate(df[df.split == "validation"].itertuples()):
        x, a, b, _ = load(r)
        y = m.rgb_to_gray(x)
        for kind, s, p in CASES:
            z = degrade(x, r.image_id, kind, s, p)
            u = m.rgb_to_gray(z)
            info = analyze(u)
            blocked = m.assess_quality(z, a)["policy_flags"]["blur"]
            cache = {}
            for family, alpha in plans:
                c = dict(cfg, family=family, alpha=alpha)
                out, sel, _, _, _, _ = choose(z, a, b, info, c, blocked)
                key = out.tobytes()
                if key not in cache:
                    w = m.rgb_to_gray(out)
                    diff = y.astype("float32") - w
                    mse = float(np.mean(diff * diff))
                    cache[key] = dict(
                        mse=mse,
                        mae=float(np.abs(diff).mean()),
                        ssim=structural_similarity(y, w, data_range=255),
                        changed=not np.array_equal(out, z),
                    )
                rows.append(
                    dict(
                        image_id=r.image_id,
                        kind=kind,
                        added=s,
                        rate=p,
                        family=family,
                        alpha=alpha,
                        choice=sel["name"],
                        **cache[key],
                    )
                )
        if i % 5 == 0:
            print(i, flush=True)
    t = pd.DataFrame(rows)
    write(ST / "validation.csv", t)
    u = t[t.kind != "clean"].groupby("family")[["mae", "ssim", "mse"]].mean()
    rank = u.assign(ssim=-u.ssim).rank().mean(axis=1)
    name = rank.idxmin()
    cfg.update(family=name, alpha=dict(plans)[name])
    doc = dict(parameters=cfg, sha256=digest(cfg))
    if CONFIG.exists() and read(CONFIG) != doc:
        raise RuntimeError("Khóa hiện tại khác kết quả tái lập")
    save(CONFIG, doc)
    save(ST / "locked.json", doc)
    print(u, rank, name, doc["sha256"])


if __name__ == "__main__":
    run()
