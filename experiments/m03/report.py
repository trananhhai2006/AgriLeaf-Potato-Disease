"""Đọc kết quả đã đóng băng. Bảng theo lớp chỉ dùng mô tả."""

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

from modules import m01_quality as m
from modules.m02_point_piecewise import process_image
from modules.m03_core.histogram import distribution
from .data import M2, OUT, STUDY, write, sources


def figures(row) -> None:
    """Lưu đồ thị PNG nhỏ cho mẫu minh họa, không sao chép bộ mặt nạ."""
    folder = OUT / row.folder
    original = m.read_rgb(m.SOURCE / row.image)
    x = m.read_rgb(M2 / row.m02_folder / "02_rgb.png")
    z = m.read_rgb(folder / "03_rgb.png")
    a = m.load_mask(M2 / row.m02_folder / "02_leaf_mask.png")
    canvas = Image.fromarray(np.hstack((original, x, z)))
    canvas.save(folder / "03_comparison.png")
    for index, name in ((1, "histogram"), (2, "cdf")):
        plot = Image.new("RGB", (580, 270), "white")
        pen = ImageDraw.Draw(plot)
        values = [distribution(m.rgb_to_gray(im), a if a.any() else None)[index] for im in (x, z)]
        top = max(map(np.max, values))
        pen.text((20, 3), f"{name}   M2 (blue)    M3 (red)   max={top:.4f}", fill="black")
        pen.line([(32, 22), (32, 240), (545, 240)], fill="black")
        for y, color in zip(values, ("#2267a2", "#b62d38")):
            pen.line(
                [(32 + 2 * i, 240 - 208 * v / top) for i, v in enumerate(y)], fill=color, width=2
            )
        pen.text((32, 242), "0", fill="black")
        pen.text((530, 242), "255", fill="black")
        plot.save(folder / ("03_" + name + ".png"))


def stability(qa: pd.DataFrame) -> None:
    """Chỉ dùng API M2 trên bản sao. Đối chiếu tái phân vùng hai ảnh, không sửa M2."""
    selected = qa[qa.method != "identity"].sort_values("image_id")
    selected = pd.concat([selected.head(32), qa[qa.method == "identity"].head(4)])
    lookup = sources().set_index("image_id", drop=False)
    results = []

    def agreement(a, b):
        return float((a & b).sum() / (a | b).sum()) if (a | b).any() else None

    def edge(a):
        return a & ~cv2.erode(a.astype("uint8"), np.ones((3, 3), np.uint8)).astype(bool)

    for row in selected.itertuples():
        src = lookup.loc[row.image_id]
        x = m.read_rgb(M2 / src.folder / "02_rgb.png")
        y = m.read_rgb(OUT / src.folder / "03_rgb.png")
        p, q = process_image(x), process_image(y)
        a, b = p["leaf_mask"], q["leaf_mask"]
        u, v = p["lesion_mask"], q["lesion_mask"]
        s, t = p["severity_pct"], q["severity_pct"]
        results.append(
            dict(
                image_id=row.image_id,
                method=row.method,
                leaf_agreement=agreement(a, b),
                candidate_agreement=agreement(u, v),
                boundary_agreement=agreement(edge(a), edge(b)),
                delta_severity=t - s if s is not None and t is not None else None,
            )
        )
    write(STUDY / "stability.csv", results)


def report() -> None:
    """Hợp nhất kết quả, giữ cả ca bất lợi và trường thiếu."""
    cv2.setNumThreads(1)

    def read(key):
        return pd.read_csv(OUT / (key + ".csv"))

    qa = read("quality_comparison")
    h = read("m04_handoff")
    watch = read("color_preservation")
    df = qa.merge(watch, validate="1:1").merge(read("benchmark"), validate="1:1")
    groups = []
    for col in ("label", "split"):
        for key, t in df.groupby(col):
            g = {
                "group": key,
                "n": len(t),
                "rejected": t.rejected.sum(),
                "review": t.review.sum(),
                "legacy_before": t.before_legacy.sum(),
                "legacy_after": t.after_legacy.sum(),
                "median_ms": t.api_ms.median(),
                "p95_ms": t.api_ms.quantile(0.95),
            }
            for method in ("identity", "match", "equal", "clahe", "leaf_clahe", "local"):
                g[method] = (t.method == method).sum()
            for k in [*m.METRICS, "rms", "lap", "ten", "dct_noise", "black", "white", "cnr"]:
                for side in ("before", "after"):
                    field = side + "_" + k
                    g[field] = t[field].mean()
            for k in (
                "delta_ab",
                "delta_e",
                "noise_ratio",
                "clip_before",
                "clip_after",
                "edge_ratio",
            ):
                g[k] = t[k].mean()
            groups.append(g)
    write(OUT / "group_statistics.csv", groups)
    trials = read("method_comparison")
    small = trials[trials["flags"].notna()][["image_id", "split", "method", "flags"]].copy()
    small["trial"] = small.method
    small["method"] = "experiment"
    small = small.rename(columns={"flags": "reason"})
    failures = pd.read_csv(STUDY / "rejected.csv")
    examples = pd.concat([failures, small], ignore_index=True)
    write(OUT / "failure_cases.csv", examples)
    chosen = list(df.groupby("method").head(2).image_id)
    chosen += list(df[df.audit].head(2).image_id)
    chosen += list(df[df.rejected].head(2).image_id)
    for row in h[h.image_id.isin(chosen)].itertuples():
        figures(row)
    print("plots", len(set(chosen)), flush=True)
    stability(qa)
    print(pd.DataFrame(groups).iloc[:, :14].to_string(index=False))


if __name__ == "__main__":
    report()
