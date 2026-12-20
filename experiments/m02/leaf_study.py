"""Cho điểm trên hiệu chuẩn, ghi kiểm tra xác thực riêng. Không mở tập giữ riêng."""
from time import perf_counter
import json
import cv2
import pandas as pd

from modules import m01_quality as m
from modules.m02_core.leaf import compare, segment
from .alternatives import grouped_leaf, grab
from .design import OUT, pair


def study() -> None:
    """Xếp hạng theo IoU trung bình và dùng F1 biên để phá hòa."""
    cv2.setNumThreads(1)
    df = pd.read_csv(OUT / "sources.csv").query("reference and split!='held'")
    rows, specs = [], {}
    for row in df.itertuples():
        image = m.read_rgb(m.SOURCE / row.image)
        ref, _, _ = pair(row.image, m.rgb_to_gray(image))
        def measure(name, start, mask, **extra):
            ms = (perf_counter()-start)*1000
            rows.append(dict(image_id=row.image_id, split=row.split, method=name,
                             ms=ms, **compare(mask, ref), **extra))
        specs["v1"] = dict(method="v1", size=5, shape="ellipse", fraction=1.)
        start = perf_counter()
        measure("v1", start, segment(image, specs["v1"]))
        for method in ("gr", "gb", "green", "exg", "exr", "hsv", "lab", "ab", "hybrid"):
            for fraction in (.45, .7, 1.):
                name = f"{method}_{fraction}"
                spec = dict(method=method, size=5, fraction=fraction, shape="ellipse")
                specs[name] = spec
                start = perf_counter()
                measure(name, start, segment(image, spec))
    table = pd.DataFrame(rows)
    def best(table):
        return table.query("split=='calibration'").groupby("method")[["iou", "boundary_f1"]].mean().sort_values(
            ["iou", "boundary_f1"], ascending=False).index[0]
    key = best(table)
    print("Color", key, flush=True)
    for i, row in enumerate(df.itertuples()):
        image = m.read_rgb(m.SOURCE / row.image)
        ref, _, _ = pair(row.image, m.rgb_to_gray(image))
        spec = specs[key]
        for shape in ("rect", "cross", "ellipse"):
            for size in (3, 5, 7, "auto"):
                n = size if size != "auto" else 2*max(1, round(min(image.shape[:2])/128))+1
                name = f"{key}_{shape}_{size}"
                specs[name] = dict(spec, shape=shape, size=n)
                start = perf_counter()
                measure(name, start, segment(image, specs[name]))
        if i % 5 == 0:
            for space in ("rgb", "hsv", "lab", "xy"):
                for k in range(2, 6):
                    start = perf_counter()
                    x = grouped_leaf(image, space, k)
                    stop = perf_counter()
                    delta = None
                    if i % 25 == 0:
                        delta = float((x ^ grouped_leaf(image, space, k, ref.size)).mean())
                    measure(f"k_{space}_{k}", start+perf_counter()-stop, x, sample_error=delta)
            start = perf_counter()
            measure("grab", start, grab(image, segment(image, spec)))
            start = perf_counter()
            measure("paired_seed", start, segment(image, spec))
    table = pd.DataFrame(rows)
    selected = best(table[table.method.isin(specs)])
    table.to_csv(OUT / "leaf_trials.csv", index=False)
    metrics = table.groupby(["split","method"]).agg(n=("iou","size"), iou=("iou","mean"),
        boundary_f1=("boundary_f1","mean"), ms=("ms","median"), sample_error=("sample_error","mean"))
    metrics.to_csv(OUT / "leaf_methods.csv")
    (OUT / "leaf_choice.json").write_text(json.dumps(specs[selected], indent=2))
    print(selected, metrics.loc["calibration"].sort_values("iou",ascending=False).head(7))
    print(metrics.loc["validation"].loc[[selected, "v1", "grab", "paired_seed"]])


if __name__ == "__main__":
    study()
