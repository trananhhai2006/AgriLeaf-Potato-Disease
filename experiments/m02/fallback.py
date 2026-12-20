"""Đối chứng phương án dự phòng khi đường bao Lab thiếu ổn định."""
import json
import cv2
import pandas as pd

from modules import m01_quality as m
from modules.m02_core import leaf
from .design import OUT, pair


def study() -> None:
    """So sánh trên các ảnh hiệu chuẩn, kiểm tra xác thực sau khi chọn."""
    cv2.setNumThreads(1)
    cfg = json.loads((OUT / "optical_choice.json").read_text())
    df = pd.read_csv(OUT / "sources.csv").query("split!='held'")
    rows = []
    for row in df.itertuples():
        x = m.read_rgb(m.SOURCE / row.image)
        y = m.rgb_to_gray(x)
        primary = leaf.segment(x, cfg["leaf"])
        data = leaf.reliability(x, y, primary, cfg)
        if data["reasons"]:
            other, final, _ = leaf.fallback(x, y, primary, data, cfg)
        else:
            other, final = primary, data
        entry = dict(image_id=row.image_id, split=row.split, first=bool(data["reasons"]),
                     last=bool(final["reasons"]), changed=not (other == primary).all())
        if row.reference:
            ref, _, _ = pair(row.image, y)
            for key, a in (("lab", primary), ("fallback", other)):
                for term, val in leaf.compare(a, ref).items():
                    entry[key+"_"+term] = val
        rows.append(entry)
    table = pd.DataFrame(rows)
    table.to_csv(OUT / "fallback.csv", index=False)
    print(table.groupby("split")[["first","last","changed"]].sum())
    print(table.groupby("split")[["lab_iou","fallback_iou","lab_boundary_f1","fallback_boundary_f1"]].mean())


if __name__ == "__main__":
    study()
