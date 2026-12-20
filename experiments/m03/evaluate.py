"""Đo cùng biến thể. Ảnh đối chứng chỉ được đọc bởi hàm chấm sau khi đã chọn."""

from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
from time import perf_counter
import json
import sys
import cv2
import numpy as np
import pandas as pd
import psutil
from modules.m03_core.adaptive import blend, regional, soft_match
from modules.m03_core.decision import settings, transform
from modules.m03_core.evaluation import gradient, span
from modules.m03_core.policy import profile
from modules.m03_core.transforms import render
from .cohort import variants, WORK, check_lock
from .data import m, load, write
from .tune import replay_logs, decide

KEYS = ["image_id", "kind", "level"]


def structural(x, y):
    """SSIM ảnh xám, cửa sổ đều 7×7, phương sai mẫu. Cùng quy ước scikit-image."""

    def box(a):
        return cv2.boxFilter(a, -1, (7, 7))[3:-3, 3:-3]

    a, b = x.astype(np.float32), y.astype(np.float32)
    u, v = box(a), box(b)
    var = 49 / 48 * (box(a * a) + box(b * b) - u * u - v * v)
    cov = 49 / 48 * (box(a * b) - u * v)
    return float(
        np.mean(
            ((2 * u * v + 6.5025) * (2 * cov + 58.5225))
            / ((u * u + v * v + 6.5025) * (var + 58.5225)),
            dtype=np.float64,
        )
    )


class Measure:
    """Giữ vùng đo cố định giữa các ứng viên. Sai màu so với ảnh bị suy giảm."""

    def __init__(self, y, z, a, b):
        self.y = y
        self.a = a
        self.b = b
        self.span = span(y, a)
        self.t = m.rgb_to_gray(z)
        self.lab = cv2.cvtColor(z.astype("float32") / 255, cv2.COLOR_RGB2LAB)
        self.clip = ((z[a] == 0) | (z[a] == 255)).mean()
        self.g = gradient(self.t)
        l, h = np.percentile(self.g[a], [25, 90])
        self.flat = a & (self.g <= l)
        self.edge = a & (self.g >= h)
        self.dark = b & (z.max(2) <= 50)
        self.energy = self.hf(self.t)
        self.base = self.g[self.edge].mean()

    def hf(self, t):
        v = cv2.Laplacian(t, cv2.CV_32F)[self.flat]
        return np.mean(v * v)

    def __call__(self, img):
        u = m.rgb_to_gray(img)
        d = u.astype(np.float32) - self.y
        mse = float(np.mean(d * d, dtype=np.float64))
        lab = cv2.cvtColor(img.astype("float32") / 255, cv2.COLOR_RGB2LAB)
        l, x, y = cv2.split(self.lab - lab)
        ab = cv2.magnitude(x, y)
        noise = np.sqrt((self.hf(u) + 1) / (self.energy + 1))
        return dict(
            mae=np.abs(d).mean(),
            leaf_mae=np.abs(d[self.a]).mean(),
            mse=mse,
            rmse=np.sqrt(mse),
            psnr=10 * np.log10(255**2 / mse) if mse else np.inf,
            ssim=structural(self.y, u),
            delta_ab=ab[self.a].mean(),
            delta_e=cv2.magnitude(ab, l)[self.a].mean(),
            dark_ab=ab[self.dark].mean() if self.dark.any() else None,
            edge=(gradient(u)[self.edge].mean() + 1) / (self.base + 1),
            clip_gain=((img[self.a] == 0) | (img[self.a] == 255)).mean() - self.clip,
            noise=noise,
            span_error=abs(span(u, self.a) - self.span),
        )


def candidates(z, a, b, prior, cfg):
    """Xây các đối chứng mà không nhận ảnh sạch, độ suy giảm hay tên lớp."""
    t = m.rgb_to_gray(z)
    p = settings(profile(t, a, cfg), prior["m1_before"], cfg)
    k = p["alpha"]
    start = perf_counter()

    def result(method, u, alpha, ref=None):
        nonlocal start
        ms = (perf_counter() - start) * 1000
        item = method, u, alpha, ref, ms
        start = perf_counter()
        return item

    # Dựng trước khi tính điểm để thời gian không chứa thời gian đo phục hồi.
    tests = [result("identity", z, 0)]
    for name, method, scope in [
        ("global", "equal", "global"),
        ("match_v1", "match", "lut"),
        ("clahe_v1", "clahe", "global"),
        ("leaf_clahe", "clahe", "soft"),
    ]:
        tests.append(
            result(
                name,
                render(z, method, cfg, a, b, scope=scope, strength=0.25),
                0.25,
                cfg["bank_ids"][0] if method == "match" else None,
            )
        )
    start = perf_counter()
    old = prior["method"]
    if old == "equal":
        old_img = tests[1][1]
    else:
        old_img = tests[["identity", "unused", "match", "clahe", "leaf_clahe"].index(old)][1]
    tests.append(
        (
            "v1",
            old_img,
            0 if old == "identity" else 0.25,
            cfg["bank_ids"][0] if old == "match" else None,
            prior["processing_time_ms"],
        )
    )
    # Cùng ứng viên cơ bản, chọn theo vấn đề thay vì cố áp dụng một phép.
    proposed = 1 if "contrast" in prior["issues"] else 2
    if prior["review_required"] or not prior["issues"]:
        proposed = 0
    simple = tests[proposed]
    tests.append(result("issue_policy", simple[1], simple[2], simple[3]))
    single = soft_match(t, a, cfg["bank"][0])
    tests.append(result("smooth_fixed", blend(z, t, single, 0.25, False), 0.25, cfg["bank_ids"][0]))
    tests.append(result("adaptive_blend", blend(z, t, single, k, False), k, cfg["bank_ids"][0]))
    new = transform(t, a, b, "match", cfg, p)
    ref = cfg["adaptive"]["ref"] + "_" + str(cfg["adaptive"]["size"])
    img = blend(z, t, new, k, False)
    tests.append(result("match_v2", img, k, ref))
    clahe = transform(t, a, b, "clahe", cfg, p)
    tests.append(result("adaptive_clahe", blend(z, t, clahe, min(0.15, k), False), min(0.15, k)))
    field = regional(t, a, b, 6)
    tests.append(result("regional", blend(z, t, field, min(0.35, k), False), min(0.35, k)))
    use_field = "lighting" in prior["issues"]
    alpha = min(0.35, k) if use_field else k
    u = field if use_field else new
    ref = None if use_field else ref
    tests.append(result("illumination", blend(z, t, u, alpha, False), alpha, ref))
    if p["risk"]:
        alpha = 0
    tests.append(result("noise_guard", blend(z, t, u, alpha, False), alpha, ref))
    tests.append(result("dark_guard", blend(z, t, u, alpha, True), alpha, ref))
    img, after, pick, trials = decide(z, a, b, prior, cfg)
    tests.append(
        result(
            "v2",
            img,
            pick["parameters"]["alpha"] if pick else 0,
            (
                f'{cfg["adaptive"]["ref"]}_{cfg["adaptive"]["size"]}'
                if pick and pick["method"] == "match"
                else None
            ),
        )
    )
    return tests, after, pick, trials


def study(item):
    cv2.setNumThreads(1)
    cfg = check_lock()
    r = SimpleNamespace(**item)
    x, y, a, b, _ = load(r)
    logs = replay_logs(r.image_id)
    rows = []
    notes = []
    proc = psutil.Process()
    for (kind, level, z), prior in zip(variants(x, r.image_id), logs, strict=True):
        assert (prior["kind"], prior["level"]) == (kind, level)
        tests, after, pick, trials = candidates(z, a, b, prior, cfg)
        measure = Measure(y, z, a, b)
        tag = dict(image_id=r.image_id, split=r.split, label=r.label, kind=kind, level=level)
        cache = {}
        for name, img, alpha, ref, ms in tests:
            key = img.tobytes()
            if key not in cache:
                cache[key] = measure(img)
            chosen = (
                prior["method"]
                if name == "v1"
                else (pick["method"] if pick else "identity") if name == "v2" else name
            )
            rows.append(
                dict(
                    **tag,
                    method=name,
                    chosen=chosen,
                    alpha=alpha,
                    reference=ref,
                    ms=ms,
                    working_mib=proc.memory_info().rss / 2**20,
                    **cache[key],
                )
            )
        note = dict(
            **tag,
            v1=prior["method"],
            v2=pick["method"] if pick else "identity",
            v1_decision=prior["decision"],
            v1_reason="|".join(
                prior["uncertainty"] + [k for t in prior["trials"] for k in t["reasons"]]
            ),
            v2_reason="|".join(prior["uncertainty"] + [k for t in trials for k in t["reasons"]]),
            issues="|".join(prior["issues"]),
            review=prior["review_required"],
        )
        for prefix, report in [
            ("before", prior["m1_before"]),
            ("v1_after", prior["m1_after"] or prior["m1_before"]),
            ("v2_after", after),
        ]:
            note[prefix + "_flags"] = "|".join(k for k, v in report["policy_flags"].items() if v)
            for k in (*m.METRICS, "dct_noise", "noise_flat", "noise_haar", "illumination"):
                note[prefix + "_" + k] = report["quality_metrics"].get(k)
        notes.append(note)
    write(WORK / "measured" / (r.image_id + ".csv"), rows)
    write(WORK / "notes" / (r.image_id + ".csv"), notes)
    return r.image_id


def run(stage):
    check_lock()
    df = pd.read_csv(WORK / "sources.csv")
    assert stage in ("held", "development")
    df = df[(df.split == "held") == (stage == "held")]
    with ProcessPoolExecutor(2) as pool:
        for i, uid in enumerate(pool.map(study, df.to_dict("records")), 1):
            print(i, uid, flush=True)


if __name__ == "__main__":
    run(sys.argv[1])
