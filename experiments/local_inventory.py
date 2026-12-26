"""Local byte inventory and grouped split. Never copy or move source files."""

from hashlib import sha256
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from experiments.m02.design import group_split
from modules import m01_quality as m


def inventory(root, out):
    out.mkdir(parents=True, exist_ok=True)
    groups = {}
    for p in sorted(root.rglob("*")):
        if p.suffix.lower() in {".jpg", ".jpeg", ".png"}:
            groups.setdefault(sha256(p.read_bytes()).hexdigest(), []).append(p)
    rows, hashes = [], []
    for digest, paths in groups.items():
        p = min(paths, key=lambda f: (len(f.parts), f.as_posix()))
        labels = sorted({f.parent.name for f in paths})
        y = m.rgb_to_gray(m.read_rgb(p))
        dct = cv2.dct(cv2.resize(y, (32, 32), interpolation=cv2.INTER_AREA).astype("float32"))[
            :8, :8
        ]
        hashes.append(int.from_bytes(np.packbits(dct > np.median(dct)).tobytes(), "big"))
        image = "/".join(p.parts[-2:])
        rows.append(
            {
                "image": image,
                "image_id": m.image_id(image),
                "label": p.parent.name,
                "sha256": digest,
                "copies": len(paths),
                "path": p.relative_to(root).as_posix(),
                "aliases": "|".join(f.relative_to(root).as_posix() for f in paths),
                "conflict": "|".join(labels) if len(labels) > 1 else "",
            }
        )
    df = pd.DataFrame(rows)
    df["limits_eligible"] = m.split_calibration(df)
    split, pairs = group_split(df.image_id.tolist(), hashes, (~df.limits_eligible).tolist())
    df["split"] = ["calibration" if s == "calibration" else "evaluation" for s in split]
    df.to_csv(out / "manifest.csv", index=False)
    pd.DataFrame(pairs, columns=["a", "b", "distance"]).to_csv(out / "near.csv", index=False)
    print(
        df.copies.sum(),
        len(df),
        len(pairs),
        df.conflict.ne("").sum(),
        df.groupby(["split", "label"]).size(),
    )
    if df.conflict.ne("").any() or not df.image_id.is_unique:
        raise ValueError("Review conflicting labels or IDs")
    by_id = df.set_index("image_id").split
    assert all(by_id[a] == by_id[b] for a, b, _ in pairs)
    print(df[df.image_id.isin(["0ef10669364d0cca", "e026e107e041cfa5"])][["image_id", "split"]])


if __name__ == "__main__":
    inventory(Path("data/raw"), Path("outputs/audit26"))
