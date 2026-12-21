"""Đối chứng có ghép cặp. Chỉ hàm chấm mới thấy ảnh trước suy giảm."""

from concurrent.futures import ProcessPoolExecutor
from time import perf_counter
from types import SimpleNamespace
import hashlib
import cv2
import numpy as np
import pandas as pd
import psutil
from experiments.m03.evaluate import structural
from modules.m04_core.config import locked, digest
from modules.m04_core.policy import blend, build, options, choose
from modules.m04_core.noise_analysis import analyze, classify
from modules.m04_core.filters import apply
from modules.m04_core.evaluation import gradient, mean
from .data import ST, CONFIG, write, read, m, load
from .noise import CASES, degrade

FIXED = dict(
    mean={},
    binomial={},
    gaussian={"k": 5, "sigma": 1.0},
    median={},
    adaptive_median={"k": 7},
    bilateral={"k": 5, "color": 30, "space": 2},
    guided={"k": 5, "eps": 100},
    nlm={"h": 12},
)
KEYS = ["image_id", "kind", "added", "rate"]


class Score:
    def __init__(self, y, z, a, b):
        self.y = y
        self.a = a
        self.b = b
        self.g = gradient(y)
        self.edges = self.g >= np.percentile(self.g[a], 90)
        self.before = cv2.cvtColor(z.astype("float32") / 255, cv2.COLOR_RGB2LAB)
        self.clean_edge = mean(self.g, self.edges & a)
        self.flat = (self.g <= np.percentile(self.g[a], 25)) & a

    def __call__(self, x):
        u = m.rgb_to_gray(x)
        d = np.abs(self.y.astype("float32") - u)
        mse = float((d * d).mean(dtype="float64"))
        lab = cv2.cvtColor(x.astype("float32") / 255, cv2.COLOR_RGB2LAB)
        dl, da, db = cv2.split(lab - self.before)
        ab = cv2.magnitude(da, db)
        h = gradient(u)
        edge = (mean(h, self.edges & self.a) + 1) / (self.clean_edge + 1)
        g = self.g
        return dict(
            mae=d.mean(),
            mse=mse,
            rmse=np.sqrt(mse),
            psnr=10 * np.log10(255**2 / mse) if mse else np.inf,
            ssim=structural(self.y, u),
            leaf_mae=mean(d, self.a),
            candidate_mae=mean(d, self.b),
            flat_mae=mean(d, self.flat),
            edge=edge,
            edge_error=abs(1 - edge),
            texture=(mean(h, self.b) + 1) / (mean(g, self.b) + 1) if self.b.any() else None,
            delta_e=mean(cv2.magnitude(dl, ab), self.a),
            delta_ab=mean(ab, self.a),
            clipping=float(np.mean((x == 0) | (x == 255))),
        )


def arms(z, a, b, info, cfg, blocked):
    """Mỗi nhánh dùng dữ liệu quan sát. Các đối chứng đơn lẻ không có quyền thay đổi ảnh chính thức."""
    y = m.rgb_to_gray(z)
    d, salt, random = info
    detected = classify(d, cfg["thresholds"])
    impulse = detected in ("impulse", "random", "mixed")
    k = 3 if d["sigma"] < 14 else 5 if d["sigma"] < 29 else 7
    yield "identity", z, "identity", 1, 0.0
    for name, params in FIXED.items():
        yield name, blend(z, apply(y, name, **params), 1.0), name, params.get("k", 3), 1.0
    for stage in ["type", "level", "kernel", "edge_aware", "blend", "lesion", "safety"]:
        p = dict(name="identity", k=1, alpha=0.0)
        out = z
        if detected != "uncertain":
            if stage in ("type", "level", "kernel"):
                p = dict(
                    name="switch" if impulse else "gaussian",
                    k=3 if impulse or stage != "kernel" else k,
                    sigma=0.8 if stage == "type" else min(1.2, max(0.5, d["sigma"] / 22)),
                    alpha=1.0,
                )
            else:
                p = options(detected, d, cfg)[0].copy()
                if stage == "edge_aware":
                    p["alpha"] = 1.0
            out, _ = build(z, a, b, detected, p, salt, random, stage in ("lesion", "safety"))
            if stage == "safety":
                out, p, _, _, _, _ = choose(z, a, b, info, dict(cfg, family=cfg["family"]), False)
        yield stage, out, p["name"], p["k"], p["alpha"]
    out, p, _, trials, _, _ = choose(z, a, b, info, cfg, blocked)
    yield "policy", out, p["name"], p["k"], p["alpha"]


def study(row):
    cv2.setNumThreads(1)
    cfg = locked()
    r = SimpleNamespace(**row)
    x, a, b, report = load(r)
    assert not report["review_required"] and report["mask_trusted"]
    truth = m.rgb_to_gray(x)
    rows = []
    est = []
    proc = psutil.Process()
    for kind, s, rate in CASES:
        tag = dict(image_id=r.image_id, split=r.split, label=r.label, kind=kind, added=s, rate=rate)
        z = degrade(x, r.image_id, kind, s, rate)
        before = m.rgb_to_gray(z)
        info = analyze(before)
        ty = classify(info[0], cfg["thresholds"])
        blocked = m.assess_quality(z, a, "adaptive" if ty == "uncertain" else "research")[
            "policy_flags"
        ]["blur"]
        est.append(dict(**tag, **info[0], detected=ty, blocked=blocked))
        scorer = Score(truth, z, a, b)
        cache = {}
        start = perf_counter()
        for name, img, f, k, alpha in arms(z, a, b, info, cfg, blocked):
            elapsed = 1000 * (perf_counter() - start)
            key = hashlib.sha256(img.tobytes()).digest()
            if key not in cache:
                cache[key] = scorer(img)
            rows.append(
                dict(
                    **tag,
                    method=name,
                    chosen=f,
                    kernel=k,
                    alpha=alpha,
                    filter_ms=elapsed,
                    rss=proc.memory_info().rss / 2**20,
                    **cache[key],
                )
            )
            start = perf_counter()
    write(ST / "scores" / (r.image_id + ".csv"), rows)
    write(ST / "estimates" / (r.image_id + ".csv"), est)
    return r.image_id


def run():
    assert read(CONFIG) == read(ST / "locked.json") and digest(locked()) == read(CONFIG)["sha256"]
    df = pd.read_csv(ST / "sources.csv")
    with ProcessPoolExecutor(2) as workers:
        for i, uid in enumerate(workers.map(study, df.to_dict("records")), 1):
            if i % 5 == 0:
                print(i, uid, flush=True)


if __name__ == "__main__":
    run()
