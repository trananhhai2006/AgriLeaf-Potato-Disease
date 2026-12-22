"""Đánh giá hộp cửa sổ, xoay trong khung cố định. Phân nhóm theo nền gốc."""

import sys
from time import perf_counter
import cv2
import pandas as pd
import numpy as np
from modules.m04_core.config import template, locked
from modules.m04_core.rotation import peaks, decide
from modules.m04_core.template_matching import iou, match, similarity
from .data import write, read, save, m, OUT, sha
from .protocol import inputs, W, OLD, SEED
from .noise import rng

ANGLES = [0, 90, 180, 270, 15, 30, 45, 60, 75, 135]
SCALES = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0]


def scenes(y, t, uid):
    g = rng(uid, (SEED, "pose"))
    yield "absent", y, None
    yield "repeat", np.tile(y[:16, :16], (8, 8)), None
    yield "flat", np.full_like(y, 95), None
    for case, ang, s in (
        [("rotate", ang, 1.0) for ang in ANGLES]
        + [("scale", 90 if s == 2 else 0, s) for s in SCALES if s != 1]
        + [
            (v, 30 if v == "combination" else 0, 1.25 if v == "combination" else 1.0)
            for v in (
                "gaussian",
                "impulse",
                "random",
                "blur",
                "occlusion",
                "jpeg",
                "brightness",
                "contrast",
                "combination",
                "ambiguous",
            )
        ]
    ):
        k = round(s * len(t))
        patch = cv2.resize(t, (k, k)).astype(float)
        # Sinh độc lập, nội suy bậc ba. Bên ngoài hỗ trợ giữ nền thật.
        M = cv2.getRotationMatrix2D(((k - 1) / 2,) * 2, ang, 1)
        support = cv2.warpAffine(np.ones((k, k), "float32"), M, (k, k)) > 0.99999
        patch = cv2.warpAffine(
            patch, M, (k, k), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101
        )
        if case in ("gaussian", "combination"):
            patch += g.normal(0, 18, patch.shape)
        if case in ("impulse", "random"):
            bad = g.random(patch.shape) < 0.09
            patch[bad] = (
                g.integers(0, 256, bad.sum())
                if case == "random"
                else 255 * g.integers(0, 2, bad.sum())
            )
        if case == "blur":
            patch = cv2.GaussianBlur(patch, (5, 5), 1.3)
        if case == "brightness":
            patch += 32
        if case == "contrast":
            patch = patch * 0.55 + 30
        if case == "occlusion":
            patch[:, : k // 4] = 127
        patch = patch.clip(0, 255).astype("uint8")
        if case == "jpeg":
            patch = cv2.imdecode(cv2.imencode(".jpg", patch, [1, 45])[1], 0)
        i, j = map(int, g.integers(0, len(y) - k + 1, 2))
        z = y.copy()
        if case == "ambiguous":
            z[5 : 5 + k, 5 : 5 + k] = z[-5 - k : -5, -5 - k : -5] = patch
            yield case, z, None
        else:
            z[j : j + k, i : i + k][support] = patch[support]
            yield case, z, dict(x=i, y=j, width=k, height=k, rotation=ang, scale=s)


def cosine_only(y, t, scales, angles):
    best = None
    from modules.m04_core.rotation import rotated

    for s in scales:
        for angle in angles:
            u, v = rotated(t, angle, s)
            mapp = (
                similarity(y, u)
                if v.all()
                else cv2.matchTemplate(y, u, cv2.TM_CCORR_NORMED, mask=v.astype("uint8"))
            )
            mapp[~np.isfinite(mapp)] = 0
            _, score, _, (x, j) = cv2.minMaxLoc(mapp)
            if best is None or score > best["similarity_score"]:
                best = dict(
                    similarity_score=score,
                    x=x,
                    y=j,
                    width=len(u),
                    height=len(u),
                    rotation=angle,
                    scale=s,
                )
    return [best] if best["similarity_score"] >= 0.8 else []


def check(uid, kind, truth, name, boxes, status, ms):
    v = boxes[0] if boxes else None
    row = dict(
        image_id=uid,
        case=kind,
        method=name,
        ms=ms,
        status=status,
        present=truth is not None,
        found=bool(v),
    )
    if truth:
        row.update(angle=truth["rotation"], scale=truth["scale"], iou=iou(v, truth) if v else 0.0)
        row["hit"] = row["iou"] >= 0.5
        if v:
            offset = (v["width"] - truth["width"]) / 2
            dx, dy = v["x"] - truth["x"], v["y"] - truth["y"]
            row.update(
                center=np.hypot(dx + offset, dy + offset),
                corner=np.hypot(dx, dy),
                angle_error=abs((v.get("rotation", 0) - truth["rotation"] + 180) % 360 - 180),
                scale_error=abs(v["scale"] - truth["scale"]),
            )
    return row


def run(held):
    cv2.setNumThreads(1)
    old = read(OLD / "parameters.json")["parameters"]["matching"]
    opt = dict(**old, angles=ANGLES, step=2, refine=12, margin=0.03, repair=True)
    opt["scales"] = SCALES
    if held:
        opt = locked()["pose"]
    t = template()
    rows = []
    for j, (r, x, a, b, q) in enumerate(inputs("held" if held else "validation")):
        y = m.rgb_to_gray(x)[64:192, 64:192]
        for kind, z, truth in scenes(y, t, r.image_id):

            def record(label, v):
                rows.append(
                    check(
                        r.image_id,
                        kind,
                        truth,
                        label,
                        v["matches"],
                        v["status"],
                        1000 * (perf_counter() - start),
                    )
                )

            if held:
                for label, ss, aa in [
                    ("cosine", [1.0], [0]),
                    ("scales", SCALES, [0]),
                    ("angles", [1.0], ANGLES),
                    ("joint", SCALES, ANGLES),
                ]:
                    start = perf_counter()
                    boxes = cosine_only(z, t, ss, aa)
                    record(label, dict(matches=boxes, status="match" if boxes else "no_match"))
                start = perf_counter()
                record("historical", match(z, t, scales=old["scales"], threshold=old["threshold"]))
            for robust in (False, True):
                start = perf_counter()
                boxes = peaks(z, t, None, opt, robust)
                for margin in (0.0, 0.03):
                    record(f"pose_{int(robust)}_{margin}", decide(boxes, dict(opt, margin=margin)))
                if held and opt["repair"] == robust:
                    record("official", decide(boxes, opt))
        if j % 5 == 4:
            print(j + 1, flush=True)
    d = pd.DataFrame(rows)
    write(OUT / "template_rotation_evaluation.csv" if held else W / "pose_validation.csv", d)
    pos = d[d.present].groupby("method").iou.agg(["mean", "size", lambda v: (v >= 0.5).mean()])
    print(pos)
    print(d[~d.present].groupby(["case", "method"]).found.mean())
    if not held:
        g = d[d.present].groupby("method").iou.apply(lambda x: (x >= 0.5).mean())
        err = d[~d.present].groupby("method").found.mean()
        selected = (g - err).idxmax()
        _, repair, margin = selected.split("_")
        save(W / "pose.json", dict(opt, repair=bool(int(repair)), margin=float(margin)))
    else:
        write(OUT / "template_false_matches.csv", d[~d.present])
        write(
            OUT / "template_robustness.csv",
            d[d.present]
            .groupby(["case", "method"])
            .agg(
                n=("iou", "size"),
                hit=("iou", lambda v: (v >= 0.5).mean()),
                iou=("iou", "mean"),
                center=("center", "mean"),
                angle_error=("angle_error", "mean"),
                scale_error=("scale_error", "mean"),
                ms=("ms", "mean"),
            )
            .reset_index(),
        )


if __name__ == "__main__":
    run("held" in sys.argv)
