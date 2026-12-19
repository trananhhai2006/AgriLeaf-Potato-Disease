"""Đối chiếu 104 ảnh V1 và ảnh không cờ, chỉ phân tích sau khóa tham số."""

from __future__ import annotations

from time import perf_counter

import cv2
import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

from . import m01_quality as old
from . import m01_quality_calibration as cal
from . import m01_quality_metrics as q
from . import m01_quality_v2 as v
from .m01_v2_experiment import OUT, SECOND, table, degrade, dump


def match(df: pd.DataFrame) -> list[tuple[int,int]]:
    """Ghép 1–1 không hoàn lại trong cùng tập và nhãn, chỉ để mô tả."""
    scaling = df[df.calibration][["rms","leaf_area"]].std()
    pairs = []
    for _, group in df.groupby(["calibration","label"]):
        cases = group[group.v1_blur]
        controls = group[group.v1_count==0]
        if not len(cases):
            continue
        z = group[scaling.index] / scaling
        cost = cdist(z.loc[cases.index], z.loc[controls.index])
        i, j = linear_sum_assignment(cost)
        pairs.extend(zip(cases.index[i],controls.index[j]))
    return pairs


def study() -> None:
    """Đo cùng biến thể Gaussian đã định trước, không đưa vào khớp hay chọn ngưỡng."""
    start = perf_counter()
    cv2.setNumThreads(1)
    p = cal.locked()
    df = pd.read_csv(OUT/"quality_metrics.csv",converters={k:float for k in old.METRICS})
    pairs = match(df)
    if len(pairs)!=104:
        raise ValueError("Chưa đủ cặp đối chứng")
    rows = []
    for i, pair in enumerate(pairs):
        for tag,index in zip(("blur104","matched"),pair):
            item = df.loc[index]
            rgb = old.read_rgb(old.SOURCE/item.image)
            leaf = v.load_mask(SECOND/item.image/"02_leaf_mask.png")
            for level in range(4):
                x = degrade(rgb,"gaussian_blur",level,item.image_id) if level else rgb
                y = old.rgb_to_gray(x)
                parts = q.derivatives(y/255.)
                d = q.focus(y,np.ones_like(y,bool),parts)
                d.update(old.measure(y))
                rows.append(dict(pair=i,group=tag,image_id=item.image_id,calibration=item.calibration,
                    label=item.label,level=level,leaf_area=item.leaf_area,
                    mask_status=item.mask_status,ref_error=item.ref_error,mask_delta=item.mask_delta,
                    leaf_sharpness=q.focus(y,leaf,parts)["sharpness"],
                    local_sharpness=q.summarize(q.maps(y,leaf))["sharpness"],**d))
    data = pd.DataFrame(rows)
    data["V1"] = data.sharpness < p["v1"]["blur"]
    data["V2"] = cal.blur_evidence(data,p)[p["method"]] > p["cuts"][p["method"]]
    table(data,"blur_matched.csv")
    dump(OUT/"matched_run.json",dict(pairs=len(pairs),seconds=perf_counter()-start,
        synthetic_rows=int((data.level>0).sum()),independent_of_main_experiment=False))
    print(data.groupby(["group","level"])[["V1","V2","rms","leaf_area","sharpness",
          "leaf_sharpness","local_sharpness","ten","lap"]].mean().round(6).to_string())


if __name__ == "__main__":
    study()
