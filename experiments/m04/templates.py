"""Định vị trên cảnh ghép. Mẫu được chọn từ tập hiệu chuẩn."""

from time import perf_counter
import cv2
import pandas as pd
import numpy as np
from modules.m04_core.template_matching import match, iou, similarity
from .noise import rng
from .data import ST, OUT, read, load, write, save, TEMPLATE, m


def scenes(y, t, uid):
    g = rng(uid, "locations")
    yield "absent", y, None
    for name, s in [
        ("translate", 1.0),
        ("small", 0.75),
        ("large", 1.25),
        ("largest", 1.5),
        ("brightness", 1.0),
        ("contrast", 1.0),
        ("gaussian", 1.0),
        ("impulse", 1.0),
        ("blur", 1.0),
        ("occlusion", 1.0),
        ("rotate", 1.0),
    ]:
        k = round(len(t) * s)
        z = cv2.resize(t, (k, k)).astype(float)
        if name == "brightness":
            z += 30
        if name == "contrast":
            z = 0.6 * z + 35
        if name == "gaussian":
            z += g.normal(0, 20, z.shape)
        if name == "impulse":
            z[g.random(z.shape) < 0.08] = 255
        if name == "blur":
            z = cv2.GaussianBlur(z, (7, 7), 1.6)
        if name == "occlusion":
            z[:, : k // 3] = 128
        if name == "rotate":
            z = np.rot90(z)
        x0, y0 = map(int, g.integers(0, 257 - k, 2))
        u = y.copy()
        u[y0 : y0 + k, x0 : x0 + k] = z.clip(0, 255)
        yield name, u, dict(x=x0, y=y0, width=k, height=k)


def trials(df, threshold):
    t = cv2.imread(str(TEMPLATE), 0)
    for r in df.itertuples():
        y = m.rgb_to_gray(load(r)[0])
        for kind, u, truth in scenes(y, t, r.image_id):
            for name, scales, nms in [
                ("single", [1], False),
                ("multi", [0.75, 1, 1.25, 1.5], False),
                ("nms", [0.75, 1, 1.25, 1.5], True),
            ]:
                t0 = perf_counter()
                out = match(u, t, threshold=threshold, scales=scales, nms=nms)
                runtime = 1000 * (perf_counter() - t0)
                boxes = out["matches"]
                dist = corner = overlap = hit = top3 = None
                if truth:
                    overlap = iou(boxes[0], truth) if boxes else 0.0
                    hit = overlap >= 0.5
                    top3 = any(iou(box, truth) >= 0.5 for box in boxes)
                    if boxes:
                        p = boxes[0]
                        dx = p["x"] - truth["x"]
                        dy = p["y"] - truth["y"]
                        offset = (p["width"] - truth["width"]) / 2
                        dist = np.hypot(dx + offset, dy + offset)
                        corner = np.hypot(dx, dy)
                yield dict(
                    image_id=r.image_id,
                    split=r.split,
                    kind=kind,
                    mode=name,
                    score=out["peak_zncc"],
                    found=bool(boxes),
                    hit=hit,
                    top3=top3,
                    center=dist,
                    corner=corner,
                    iou=overlap,
                    ms=runtime,
                    n=len(boxes),
                )


def methods():
    t = cv2.imread(str(TEMPLATE), 0)
    rows = []
    for kind, y, truth in scenes(np.full((256, 256), 114, np.uint8), t, "methods"):
        for name in ("cosine", "ncc", "zncc", "ssd", "sad"):
            start = perf_counter()
            scores = similarity(y, t, name)
            idx = np.argmin(scores) if name in ("ssd", "sad") else np.argmax(scores)
            j, i = np.unravel_index(idx, scores.shape)
            rows.append(
                dict(
                    kind=kind,
                    metric=name,
                    x=i,
                    y=j,
                    score=scores[j, i],
                    corner=np.hypot(i - truth["x"], j - truth["y"]) if truth else None,
                    ms=1000 * (perf_counter() - start),
                )
            )
    write(ST / "match_methods.csv", rows)


def run(held=False):
    cv2.setNumThreads(1)
    df = pd.read_csv(ST / "sources.csv")
    df = df[df.image_id != read(ST / "template.json")["image_id"]]
    if not held:
        # Thử ngưỡng trên cực đại cảnh không chèn mẫu.
        t = cv2.imread(str(TEMPLATE), 0)
        bg = [
            match(m.rgb_to_gray(load(r)[0]), t, threshold=0.0)["peak_zncc"]
            for r in df[df.split == "calibration"].itertuples()
        ]
        candidates = sorted(set([min(0.99, max(bg) + 0.02), 0.7, 0.8, 0.9]))
        val = pd.DataFrame(trials(df[df.split == "validation"], 0.0))
        write(ST / "template_validation.csv", val)
        pos = val[(val["mode"] == "nms") & (val.kind != "absent")]
        neg = val[(val["mode"] == "nms") & (val.kind == "absent")]
        # Chọn ngưỡng cao hơn khi hòa.
        merit = lambda th: (
            ((pos.score >= th) & (pos.iou >= 0.5)).mean() + (neg.score < th).mean(),
            th,
        )
        selected = max(candidates, key=merit)
        save(
            ST / "matching.json",
            dict(
                threshold=selected,
                min_cos=0.8,
                scales=[0.75, 1.0, 1.25, 1.5],
                calibration_max=max(bg),
                validation={str(th): merit(th)[0] / 2 for th in candidates},
            ),
        )
        print(read(ST / "matching.json"))
        methods()
    else:
        from modules.m04_core.config import locked

        cfg = locked()
        results = pd.DataFrame(trials(df[df.split == "held"], cfg["matching"]["threshold"]))
        write(OUT / "template_evaluation.csv", results)
        print(
            results.groupby(["mode", "kind"])[["hit", "top3", "center", "iou", "ms"]]
            .mean()
            .to_string()
        )


if __name__ == "__main__":
    import sys

    run("held" in sys.argv)
