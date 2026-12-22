"""Đối chứng bổ sung trên hiệu chuẩn và xác thực. Không chọn lại tham số."""

from itertools import islice
import cv2
import numpy as np
from skimage.feature import local_binary_pattern
from skimage.filters.rank import entropy
from modules.m04_core.config import locked, template
from modules.m04_core.rotation import locate
from modules.m04_core.noise_analysis import analyze
from modules.m04_core.evidence import evidence, detect
from modules.m04_core.safety import propose
from modules.m04_core.evaluation import colors, gradient, mean
from .compare import render
from .data import write, m, sha
from .protocol import inputs, corrupt, W


def stats(x, a, b):
    y = m.rgb_to_gray(x)
    f = y.astype("float32")
    g = gradient(y)
    v = cv2.blur(f * f, (5, 5)) - cv2.blur(f, (5, 5)) ** 2
    lbp = local_binary_pattern(y, 8, 1, "uniform").astype("uint8")
    ent = entropy(y, np.ones((5, 5), "uint8"))
    lap = cv2.Laplacian(f, -1) ** 2
    fine = (f - cv2.blur(f, (3, 3))) ** 2
    wide = (f - cv2.blur(f, (7, 7))) ** 2
    hsv = cv2.cvtColor(x, cv2.COLOR_RGB2HSV)
    h, s, _ = cv2.split(hsv)
    rim = cv2.morphologyEx(a.astype("uint8"), cv2.MORPH_GRADIENT, np.ones((3, 3), "uint8")) > 0
    for name, mask in [
        ("non_candidate", a & ~b),
        ("candidate", b),
        ("dark", a & (y < 60)),
        ("brown", a & (h < 18) & (s > 45)),
        ("yellow", a & (h >= 18) & (h < 34) & (s > 45)),
        ("vein_proxy", a & (g > 150) & (y > 120)),
        ("rim", rim),
        ("background", ~a),
    ]:
        if mask.any():
            yield name, mask, dict(
                variance=v,
                entropy=ent,
                lbp=lbp,
                laplacian=lap,
                fine=fine,
                wide=wide,
                gradient=g,
                gray=y,
            )


def summary(z, mask):
    q = (z["gray"] // 16).astype("int16")
    dh = (q[:, 1:] - q[:, :-1])[mask[:, 1:] & mask[:, :-1]]
    d = dict(
        contrast=np.mean(dh**2) if dh.size else None,
        homogeneity=np.mean(1 / (1 + dh**2)) if dh.size else None,
    )
    for key in ("variance", "entropy", "laplacian", "fine", "wide", "gradient"):
        d[key] = mean(z[key], mask)
    d.update(
        {
            f"lbp{i}": val
            for i, val in enumerate(np.bincount(z["lbp"][mask], minlength=10) / mask.sum())
        }
    )
    return d


def run():
    cv2.setNumThreads(1)
    cfg = locked()
    bank = []
    info = []
    color = []
    detail = []
    test = []
    for i, (r, x, a, b, _) in enumerate(islice(inputs("calibration"), 5)):
        y = m.rgb_to_gray(x)
        k = len(template())
        scores = [
            (y[j : j + k, p : p + k].std(), j, p)
            for j in range(0, len(y) - k, 4)
            for p in range(0, len(y) - k, 4)
            if a[j : j + k, p : p + k].mean() > 0.9
        ]
        _, j, p = max(scores)
        t = y[j : j + k, p : p + k].copy()
        bank.append(t)
        name = f"cal_{i}.png"
        data = cv2.imencode(".png", t)[1].tobytes()
        (W / name).write_bytes(data)
        info.append(
            dict(
                template=name,
                image_id=r.image_id,
                x=p,
                y=j,
                width=k,
                height=k,
                sha256=sha(data),
                reason="high_variance_leaf",
                validation="unverified",
            )
        )
        noisy = corrupt(x, r.image_id, "gaussian", 15, 0)
        masks = {key: v for key, v, _ in stats(x, a, b)}
        ev = evidence(noisy, analyze(m.rgb_to_gray(noisy)))
        z = propose(noisy, a, b, detect(ev[0], cfg["evidence"]), ev, cfg)[0]
        for kind, v in [("reference", x), ("noisy", noisy), ("proposal", z)]:
            features = next(stats(v, a, b))[2]
            for key, mask in masks.items():
                detail.append(
                    dict(image_id=r.image_id, stage=kind, region=key, **summary(features, mask))
                )
        for space in ("rgb", "Y", "L", "joint", "shift", "protected"):
            for alpha in [0, 0.1, 0.15, 0.25, 0.5, 0.75, 1.0] if space == "protected" else [1.0]:
                v = render(noisy, a, b, space, alpha)
                color.append(
                    dict(
                        image_id=r.image_id,
                        space=space,
                        alpha=alpha,
                        mae=cv2.absdiff(y, m.rgb_to_gray(v)).mean(),
                        **colors(noisy, v, a, b),
                    )
                )
        for code in ["YCrCb", "LAB", "HSV"]:
            back = cv2.cvtColor(
                cv2.cvtColor(x, getattr(cv2, "COLOR_RGB2" + code)),
                getattr(cv2, "COLOR_" + code + "2RGB"),
            )
            color.append(
                dict(
                    image_id=r.image_id,
                    space=code + "_roundtrip",
                    alpha=0,
                    mae=cv2.absdiff(x, back).mean(),
                    **colors(x, back, a, b),
                )
            )
    for i, (r, x, *_) in enumerate(islice(inputs("validation"), 10)):
        for positive in [True, False]:
            scene = m.rgb_to_gray(x)[64:192, 64:192].copy()
            if positive:
                scene[32 : 32 + k, 47 : 47 + k] = bank[i % 5]
            for n in [1, 5]:
                matches = [locate(scene, v, None, cfg["pose"]) for v in bank[:n]]
                found = [(j, m["matches"][0]) for j, m in enumerate(matches) if m["matches"]]
                best = max(found, key=lambda pair: pair[1]["zncc"]) if found else None
                test.append(
                    dict(
                        image_id=r.image_id,
                        bank=n,
                        positive=positive,
                        found=bool(best),
                        correct=bool(
                            positive
                            and best
                            and best[0] == i % 5
                            and best[1]["x"] == 47
                            and best[1]["y"] == 32
                        ),
                    )
                )
    for file, rows in [("bank", info), ("bank_test", test), ("texture", detail), ("color", color)]:
        write(W / (file + ".csv"), rows)


if __name__ == "__main__":
    run()
