"""Đối chứng màu và cường độ độc lập trên nguồn hiệu chuẩn, không sửa khóa."""

import cv2
import numpy as np
import pandas as pd
from modules.m04_core.policy import blend, weights
from modules.m04_core.evaluation import colors, structure
from .data import ST, load, write, m
from .noise import degrade, rng


def render(x, a, b, space, alpha=1.0):
    """Bộ lọc song phương cùng kích thước, sigma màu và không gian."""

    def filt(z):
        return cv2.bilateralFilter(z, 5, 30, 2)

    y = m.rgb_to_gray(x)
    if space in ("shift", "leaf", "protected"):
        if space == "leaf":
            alpha = alpha * np.minimum(1.0, cv2.distanceTransform(a.astype("uint8"), 2, 5) / 6)
        if space == "protected":
            alpha = alpha * weights(x, a, b)
        return blend(x, filt(y), alpha)
    if space == "rgb":
        return np.stack([filt(c) for c in cv2.split(x)], axis=2)
    if space == "joint":
        return filt(x)
    if space == "Y":
        p, q = cv2.COLOR_RGB2YCrCb, cv2.COLOR_YCrCb2RGB
    elif space == "L":
        p, q = cv2.COLOR_RGB2LAB, cv2.COLOR_LAB2RGB
    else:
        raise ValueError(space)
    z = cv2.cvtColor(x, p)
    z[..., 0] = filt(z[..., 0])
    return cv2.cvtColor(z, q)


def main():
    cv2.setNumThreads(1)
    df = pd.read_csv(ST / "sources.csv")
    records = []
    for r in df[df.split == "calibration"].sample(10, random_state=45604).itertuples():
        x, a, b, _ = load(r)
        for kind in ("additive", "chromatic", "impulse"):
            if kind == "chromatic":
                z = np.clip(
                    np.rint(x + rng(r.image_id, kind).normal(0, 15, x.shape)), 0, 255
                ).astype("uint8")
            else:
                z = (
                    degrade(x, r.image_id, "gaussian", 15, 0)
                    if kind == "additive"
                    else degrade(x, r.image_id, "impulse", 0, 0.01)
                )
            for space in ("rgb", "joint", "Y", "L", "shift", "leaf", "protected"):
                for alpha in (
                    [0, 0.15, 0.25, 0.5, 0.75, 1.0]
                    if space in ("shift", "leaf", "protected")
                    else [1.0]
                ):
                    u = render(z, a, b, space, alpha)
                    records.append(
                        dict(
                            image_id=r.image_id,
                            kind=kind,
                            space=space,
                            alpha=alpha,
                            rgb_mae=np.abs(x.astype(float) - u).mean(),
                            **colors(z, u, a, b),
                            **structure(z, u, a, b, np.zeros_like(a)),
                        )
                    )
    write(ST / "color_trials.csv", records)
    t = pd.DataFrame(records)
    print(
        t[t.alpha == 1]
        .groupby(["kind", "space"])[["rgb_mae", "delta_ab", "edge_ratio", "candidate_texture"]]
        .mean()
        .round(4)
    )


if __name__ == "__main__":
    main()
