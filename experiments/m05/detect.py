"""Hiệu chuẩn trên ca âm, so sánh cấu hình bằng nguồn xác thực."""

import json
import cv2
import numpy as np

from modules.m05_core.spectrum import peaks, select
from .scenes import scene, CASES
from .data import LAB, save, write, subset, load, m


def features(split):
    assert split in ("calibration", "validation")
    rows = []
    for i, r in enumerate(subset(split).itertuples(), 1):
        x = load(r)[0]
        for j, (kind, level, *_) in enumerate(CASES):
            z, truth, seed = scene(x, r.image_id, j)
            items = peaks(m.rgb_to_gray(z))
            rows.append(
                dict(
                    image_id=r.image_id,
                    case=j,
                    kind=kind,
                    level=level,
                    target=bool(truth),
                    peaks=json.dumps(items),
                    truth=json.dumps(truth),
                    seed=seed,
                )
            )
        if i % 10 == 0:
            print(split, i, flush=True)
    write(LAB / (split + ".csv"), rows)
    return rows


def classify(rows, opt):
    y = np.array([r["target"] for r in rows])
    pred = np.array([bool(select(json.loads(r["peaks"]), opt)) for r in rows])
    tp, fp, fn, tn = [int(v.sum()) for v in (y & pred, ~y & pred, y & ~pred, ~y & ~pred)]
    return dict(
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        precision=tp / max(1, tp + fp),
        recall=tp / (tp + fn),
        f1=2 * tp / (2 * tp + fp + fn),
    )


def main():
    cv2.setNumThreads(1)
    train = features("calibration")
    options = []
    for phase, cov in [(0.8, 0.25), (0.90, 0.45), (0.95, 0.55)]:
        for amp in [1.5, 3.0]:
            for z in (3.0, 3.5, 4.0, 4.5, 5.0, 6.0, 7.0):
                opt = dict(z=z, phase=phase, coverage=cov, amplitude=amp, max_pairs=3)
                score = classify(train, opt)
                options.append(dict(**score, **opt))
    write(LAB / "fit.csv", options)
    top = sorted(options, key=lambda w: (-w["f1"], w["fp"]))[:10]
    val = features("validation")
    results = []
    for row in top:
        opt = {k: row[k] for k in opt}
        score = classify(val, opt)
        results.append(dict(**opt, **score))
    write(LAB / "validation_detection.csv", results)
    pick = max(results, key=lambda w: (w["f1"], -w["fp"]))
    save(LAB / "detector.json", {k: pick[k] for k in opt})
    print("fit", top[0], "validation", pick)


if __name__ == "__main__":
    main()
