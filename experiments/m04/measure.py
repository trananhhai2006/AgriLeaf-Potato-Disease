"""Đo đặc trưng trên tập hiệu chuẩn và xác thực, không mở tập giữ riêng."""

import cv2
import numpy as np
import pandas as pd
from modules.m04_core.noise_analysis import analyze, mad
from modules.m04_core.evidence import evidence, detect
from .protocol import W, CASES, inputs, corrupt
from .data import write, save, m


def features():
    cv2.setNumThreads(1)
    for split in ["calibration", "validation"]:
        rows = []
        for i, (r, x, a, b, q) in enumerate(inputs(split)):
            for kind, s, p in CASES:
                z = corrupt(x, r.image_id, kind, s, p)
                y = m.rgb_to_gray(z)
                info = analyze(y)
                d = info[0]
                e = evidence(z, info)[0]
                half = cv2.resize(y, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
                chan = [
                    mad(
                        (c[::2, ::2].astype(float) - c[1::2, ::2] - c[::2, 1::2] + c[1::2, 1::2])
                        / 2
                    )
                    for c in cv2.split(z)
                ]
                rows.append(
                    dict(
                        image_id=r.image_id,
                        split=split,
                        kind=kind,
                        added=s,
                        rate=p,
                        half=analyze(half)[0]["flat_sigma"] * 2,
                        channel=np.median(chan),
                        **e,
                        texture=d["texture_sigma"],
                    )
                )
            if i % 10 == 9:
                print(split, i + 1, flush=True)
        d = pd.DataFrame(rows)
        write(W / (split + "_features.csv"), d)
        t = d[d.kind.isin(["clean", "gaussian"])]
        print(
            t.groupby("added")[
                ["global_sigma", "flat", "consensus", "ratio", "salt_rate", "random_rate"]
            ]
            .agg(["mean", "min", "max"])
            .round(5)
            .to_string()
        )
        print(d.groupby("kind")[["flat", "salt_rate", "random_rate"]].mean())
        if split == "calibration":
            c = d[d.kind == "clean"]
            save(
                W / "fit_evidence.json",
                dict(
                    extreme=max(0.00030, float(c.salt_rate.max() + 8 / 65536)),
                    isolated=max(0.00050, float(c.random_rate.max() + 12 / 65536)),
                    floor=float(max(1.25, c.consensus.max() + 0.25)),
                    fraction=0.4,
                ),
            )


if __name__ == "__main__":
    features()
