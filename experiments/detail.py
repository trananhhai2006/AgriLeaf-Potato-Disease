"""Paired perturbations, held-out ROI summaries and calibration controls."""

import csv
import json
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
import pandas as pd
from PIL import Image
from skimage.metrics import structural_similarity

from main_pipeline import parse, run, write_json
from modules.demo import locate
from modules.m04_core.config import template
from modules.m04_core.convolution import byte, kernel, separable
from modules.m04_core.template_matching import iou
from modules.m05_core.filters import six_steps
from modules.m06_edge_sharpen import compare

ROOT = Path("outputs/final_excellence")
ST = ROOT / "stress"
CAL = next(
    Path("data/raw/PlantVillageDataset/PlantVillage/Potato___Early_blight").glob("2c48971d-*.JPG")
)


def read(p):
    return json.loads(p.read_bytes())


def controls():
    h = Path("outputs/m03/processing/Potato___Early_blight/0ef10669364d0cca/03_norm_local.npy")
    Path("validation/historical.npy").write_bytes(h.read_bytes())
    a = np.load(h)
    t = template()
    assert np.array_equal(a[192:216, 150:174], t)
    rng = np.random.default_rng(45607)
    bg = rng.integers(30, 180, (130, 160), dtype=np.uint8)
    rows = []

    def test(k, x, gt=None):
        start = perf_counter()
        r = locate(x)
        b = r.get("candidate") or {}
        row = dict(
            case=k, ms=(perf_counter() - start) * 1000, status=r["status"], reason=r["reason"], **b
        )
        if gt:
            row.update(
                gt_x=gt["x"],
                gt_y=gt["y"],
                iou=iou(b, gt),
                error=np.hypot(b["x"] - gt["x"], b["y"] - gt["y"]),
            )
        rows.append(row)

    test("historical", a, {"x": 150, "y": 192, "width": 24, "height": 24})
    for i, (k, u) in enumerate(
        [
            ("paste", t),
            ("small", cv2.resize(t, (18, 18))),
            ("large", cv2.resize(t, (36, 36))),
            ("rotate90", np.rot90(t)),
            ("bright", byte(t.astype(float) + 30)),
            ("contrast", byte(0.65 * t)),
            ("noise", byte(t + rng.normal(0, 15, t.shape))),
            ("blur", cv2.GaussianBlur(t, (7, 7), 2)),
            ("off_scale", cv2.resize(t, (44, 44))),
        ]
    ):
        x, y = 15 + 6 * i, 65 - 4 * i
        z = bg.copy()
        n = len(u)
        z[y : y + n, x : x + n] = u
        test(k, z, {"x": x, "y": y, "width": n, "height": n})
    test("negative", bg)
    test("flat", np.full_like(bg, 128))
    test("tiny", bg[:8, :8])
    p = ROOT / "calibration"
    if not p.exists():
        run(parse(["--input", str(CAL), "--output", str(p), "--seed", "45607"]))
    for name in ["01_gray", "02_photo", "03_matched", "03_norm_local"]:
        test(name, np.asarray(Image.open(p / (name + ".png"))))
    pd.DataFrame(rows).to_csv(ROOT / "matching.csv", index=False)
    print(t.var(), sha256(h.read_bytes()).hexdigest(), sha256(CAL.read_bytes()).hexdigest())
    print(pd.DataFrame(rows).round(4).to_string(index=False))


def features(z):
    x = z / 255.0
    g = np.hypot(np.diff(x, axis=0, append=x[-1:]), np.diff(x, axis=1, append=x[:, -1:]))
    mu = cv2.blur(x, (5, 5))
    return {
        "G": g,
        "contrast": np.sqrt(np.maximum(0, cv2.blur(x * x, (5, 5)) - mu * mu)),
        "texture": abs(x - mu),
        "edge": cv2.Canny(z, 50, 150) > 0,
        "clip": (z == 0) | (z == 255),
    }


def ablate():
    sample = read(ST / "sample.json")["images"]
    with open("outputs/audit26/manifest.csv", encoding="utf-8-sig") as stream:
        cal = {r["sha256"] for r in csv.DictReader(stream) if r["split"] == "calibration"}
    assert (
        cal
        and not cal.intersection(r["sha256"] for r in sample)
        and sha256(CAL.read_bytes()).hexdigest() in cal
    )
    rows = []
    for i, s in enumerate(sample):
        uid = s["image_id"]
        p = ST / uid
        y = np.load(p / "03_norm_local.npy")
        m = read(p / "metrics.json")
        leaf, les = [
            np.asarray(Image.open(p / ("02_" + k + ".png"))) > 0 for k in ["leaf", "candidate"]
        ]
        src = {"leaf_mask": leaf, "lesion_mask": les, "review_required": m["M6"]["upstream_review"]}
        noisy = byte(y + np.random.default_rng(45607 + i).normal(0, 15, y.shape))
        base = features(y)
        for k in "ABCDEF":

            def apply(x, k=k, src=src, m=m):
                n, sig, d0, amount = (3, 0.7, 0.28, 0.25) if k == "F" else (5, 1, 0.18, 0.5)
                if k in "BDEF":
                    v = kernel("gaussian", n, sig)
                    x = byte(separable(x, v, v, engine="opencv"))
                if k in "CDEF":
                    x = byte(six_steps(x, "gaussian", d0)[5])
                if k in "EF":
                    x = compare(x, src, m["location"], amount)[0]
                return x

            start = perf_counter()
            z = apply(y)
            ms = (perf_counter() - start) * 1000
            if k == "E":
                assert np.array_equal(z, np.load(p / "06_sharpened.npy"))
            if not i:
                Image.fromarray(z).save(ROOT / (k + ".png"))
            a = features(z)
            pred = apply(noisy)
            _, ss = structural_similarity(y, pred, data_range=255, full=True)
            for zone, b in [
                ("all", np.ones_like(leaf)),
                ("leaf", leaf),
                ("lesion", les),
                ("outside", ~leaf),
            ]:
                if not b.any():
                    continue
                prob = np.bincount(z[b]) / b.sum()
                prob = prob[prob > 0]
                r = {
                    "uid": uid,
                    "label": s["label"],
                    "variant": k,
                    "region": zone,
                    "N": int(b.sum()),
                    "ms": ms,
                    "H": -sum(prob * np.log2(prob)),
                    "PSNR": 10 * np.log10(255**2 / np.mean((y[b].astype(float) - pred[b]) ** 2)),
                    "SSIM": ss[b].mean(),
                }
                r.update({key: arr[b].mean() for key, arr in a.items()})
                for key in ["G", "texture", "edge"]:
                    den = base[key][b].sum()
                    if den:
                        r[key + "_ret"] = (
                            a[key][b] * base[key][b] if key == "edge" else a[key][b]
                        ).sum() / den
                rows.append(r)
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "detail.csv", index=False)
    for keys, name in [
        (["region", "variant"], "means"),
        (["label", "region", "variant"], "groups"),
    ]:
        g = df.groupby(keys).mean(numeric_only=True)
        g["count"] = df.groupby(keys).size()
        g.to_csv(ROOT / (name + ".csv"))
        if name == "means":
            print(g.loc["all"].round(4).to_string())
    print("calibration", len(cal), "overlap", 0)
    write_json(ROOT / "split.json", {"calibration": len(cal), "held": len(sample), "overlap": 0})


if __name__ == "__main__":
    controls()
    ablate()
