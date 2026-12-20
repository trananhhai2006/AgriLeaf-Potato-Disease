"""Kiểm tra ứng viên và độ nhạy trên ảnh ngoài phần giữ riêng."""
from time import perf_counter
import json

import cv2
import numpy as np
import pandas as pd

from modules import m01_quality as m
from modules.m02_core import lesions, leaf
from modules.m02_core.point_operations import candidate_mask, clean, severity
from .design import OUT
from .alternatives import cluster, watershed

PROTOCOL = dict(hue=25, sat=35, a=127, b=135, strong=136, kernel=3, min_area=9,
                rim=3., aspect=4.)


def local_entropy(gray: np.ndarray) -> np.ndarray:
    """Ước lượng lượng tin trên 16 khoảng trong cửa sổ 7 × 7."""
    total = np.zeros(gray.shape, np.float32)
    for value in range(16):
        p = cv2.blur(((gray >> 4) == value).astype("float32"), (7, 7))
        total -= p*np.log2(np.maximum(p, 1e-8))
    return total


def grouped(rgb, gray, mask, feat, k, space="all", sample=2048):
    """Gán cụm trong lá, chọn theo sắc trung bình và tỷ lệ màu ấm."""
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)[mask].astype("float32")
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)[mask].astype("float32")
    data = {"rgb":rgb[mask], "lab":lab, "hsv":hsv}
    if space == "all":
        i,j = np.where(mask)
        data["all"] = np.column_stack((lab, rgb[mask], hsv, np.sqrt(feat["variance"][mask]),
                        local_entropy(gray)[mask]*12, feat["grad"][mask]/5,
                        np.minimum(feat["lbp"][mask], 255-feat["lbp"][mask])/5,
                        20*i/gray.shape[0],20*j/gray.shape[1]))
    labels, _ = cluster(data[space], k, sample)
    voted = np.zeros(k, bool)
    for i in range(k):
        region = labels == i
        if region.any():
            voted[i] = (feat["hsv"][mask][region].mean() > .5 and
                        lab[region, 1].mean() > 126 and lab[region, 2].mean() > 132)
    result = np.zeros_like(mask)
    result[mask] = voted[labels]
    return result


def study() -> None:
    """So sánh từng giả thuyết. Chỉ số theo lớp chỉ phục vụ mô tả."""
    cv2.setNumThreads(1)
    cfg = json.loads((OUT / "optical_choice.json").read_text())
    df = pd.read_csv(OUT / "sources.csv").query("split!='held'").sort_values("image_id")
    records = []
    for i,r in enumerate(df.itertuples()):
        x = m.read_rgb(m.SOURCE / r.image)
        y = m.rgb_to_gray(x)
        a = leaf.segment(x, cfg["leaf"])
        if not a.any():
            continue
        f = lesions.evidence(x,y,a,PROTOCOL)
        old = candidate_mask(x,a)
        final, counts = lesions.refine(f["joint"], a, f["strong"], PROTOCOL)
        def add(method, test, ms=None, **kwargs):
            records.append(dict(image_id=r.image_id, label=r.label, split=r.split, method=method,
                                pct=severity(a,test), pixels=int(test.sum()), ms=ms,
                                intersection=int((old & test).sum()), base=int(old.sum()),
                                **kwargs))
        add("new_leaf",old)
        add("hsv",clean(f["hsv"],3) & a)
        add("lab",clean(f["lab"],3) & a)
        add("texture",f["joint"])
        add("opening",clean(f["joint"],3) & a)
        add("hybrid",final,**counts)
        if i%12 == 0 and a.sum() >= 6:
            for space in ("rgb","lab","hsv","all"):
                for k in (2,3,4,5,6):
                    start=perf_counter()
                    test = grouped(x,y,a,f,k,space)
                    ms = 1000*(perf_counter()-start)
                    delta = None
                    if i%120 == 0:
                        full = grouped(x,y,a,f,k,space,a.size)
                        delta = float((full ^ test).sum()/a.sum())
                    add(f"k_{space}_{k}",test,ms,sample_error=delta)
            start=perf_counter()
            z = watershed(x,final)
            add("watershed",z>0,1000*(perf_counter()-start),basins=int(z.max()),
                regions=lesions.regions(final)["regions"])
    table=pd.DataFrame(records)
    table.to_csv(OUT / "lesion_trials.csv",index=False)
    print(table.query("split=='calibration' and method in ['hybrid','new_leaf','hsv','lab','opening']").groupby(
          ["label","method"]).agg(n=("pct","size"),mean=("pct","mean"),nonempty=("pixels",lambda x:(x>0).sum()),
          pixels=("pixels","sum"),base=("base","sum"),retained=("intersection","sum")))


if __name__ == "__main__":
    study()
