"""Hậu kiểm sai sắc tại đúng các pixel ứng viên M2 của ảnh được điều chỉnh."""

import cv2
import numpy as np
import pandas as pd

from .data import M2, OUT, STUDY, m, write


def bands(rgb: np.ndarray) -> dict[str, np.ndarray]:
    """Dải mô tả thô trên HSV OpenCV, không tham gia quyết định M3."""
    h, s, v = cv2.split(cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV))
    return {
        "dark": v <= 50,
        "brown": (v > 50) & (v <= 160) & (s >= 35) & (h <= 25),
        "yellow": (v > 160) & (s >= 35) & (h >= 20) & (h <= 35),
    }


def run() -> None:
    """Cố định vùng bằng màu trước biến đổi, gộp theo số điểm và theo ảnh."""
    cv2.setNumThreads(1)
    hand = pd.read_csv(OUT / "m04_handoff.csv")
    rows = []
    for r in hand[hand.method != "identity"].itertuples():
        folder = M2 / r.m02_folder
        src = m.read_rgb(folder / "02_rgb.png")
        dst = m.read_rgb(OUT / r.folder / "03_rgb.png")
        lesion = cv2.imread(str(folder / "02_disease_candidate_mask.png"), 0)
        if lesion is None or lesion.shape != src.shape[:2]:
            raise ValueError(r.image_id)
        lab = [cv2.cvtColor(x.astype(np.float32) / 255, cv2.COLOR_RGB2LAB) for x in (src, dst)]
        diff = lab[1] - lab[0]
        after = bands(dst)
        for name, membership in bands(src).items():
            mask = membership & (lesion == 255)
            if mask.any():
                d = diff[mask]
                rows.append(
                    dict(
                        image_id=r.image_id,
                        band=name,
                        pixels=len(d),
                        escaped=int((~after[name][mask]).sum()),
                        ab_sum=float(np.linalg.norm(d[:, 1:], axis=1).sum()),
                        light_sum=float(np.abs(d[:, 0]).sum()),
                    )
                )
    write(STUDY / "optimization/candidate_colors.csv", rows)
    grouped = (
        pd.DataFrame(rows)
        .groupby("band")
        .agg(
            images=("image_id", "nunique"),
            pixels=("pixels", "sum"),
            escaped=("escaped", "sum"),
            ab=("ab_sum", "sum"),
            light=("light_sum", "sum"),
        )
    )
    grouped[["ab", "light"]] = grouped[["ab", "light"]].div(grouped.pixels, axis=0)
    write(STUDY / "optimization/band_summary.csv", grouped.reset_index())
    print(grouped)


if __name__ == "__main__":
    run()
