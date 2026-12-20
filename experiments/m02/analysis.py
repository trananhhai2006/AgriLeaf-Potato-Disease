"""Đối chứng ghép cặp trên cùng nguồn. Tách chẩn đoán độ nhạy khỏi API sản xuất."""
import cv2
import numpy as np
import pandas as pd

from modules import m01_quality as m
from modules.m02_core import correction, leaf, lesions
from modules.m02_core.config import settings
from modules.m02_core.point_operations import candidate_mask, severity
from .design import FINAL, OUT


def experiments() -> None:
    """So từng nhánh trên cùng mẫu có đủ K, giữ nguyên ngưỡng đã khóa."""
    cv2.setNumThreads(1)
    cfg = settings()
    spec = cfg["lesion"]
    trials = pd.read_csv(OUT/"lesion_trials.csv")
    source = pd.read_csv(OUT/"sources.csv").set_index("image_id")
    ids = trials[trials.method=="k_all_2"].image_id
    a = trials[trials.image_id.isin(ids)][["image_id","method","pct","pixels"]]
    extra = []
    for uid in ids:
        row = source.loc[uid]
        x = m.read_rgb(m.SOURCE/row.image)
        y = m.rgb_to_gray(x)
        mask = leaf.segment(x, cfg["leaf"])
        f = lesions.evidence(x, y, mask, spec)
        trials = correction.candidates(y, mask, cfg)
        g = correction.propose(trials, cfg)
        def add(method, test, region=mask):
            extra.append((uid,method,severity(region,test),int(test.sum())))
        extra.append((uid,"v1",row.severity_pct,int(row.candidate_pixels)))
        add("gamma_proposal", candidate_mask(correction.correct(x,g,cfg["space"]),mask))
        add("shape_only", lesions.refine(f["joint"],mask,f["strong"],dict(spec,kernel=1))[0])
        for key, values in (("hue",[23,27]), ("kernel",[1,5]), ("a",[125,129])):
            for v in values:
                add(f"{key}_{v}",lesions.detect(x,y,mask,dict(spec,**{key:v}))[0])
        for gamma in (.9,1.2):
            q = correction.correct(x,gamma,cfg["space"])
            add(f"gamma_{gamma}",lesions.detect(q,m.rgb_to_gray(q),mask,spec)[0])
        for key, region in zip(("erode","dilate","shift"),leaf.perturbations(mask)):
            add(key,lesions.detect(x,y,region,spec)[0],region)
        z, _, _ = leaf.fallback(x,y,mask,leaf.reliability(x,y,mask,cfg),cfg)
        add("official_raw",lesions.detect(x,y,z,spec)[0],z)
    data = pd.concat([a,pd.DataFrame(extra,columns=a.columns)],ignore_index=True)
    data = data.join(source[["label","split"]],on="image_id")
    base = data.pivot(index="image_id",columns="method",values="pct")
    assert base.notna().all().all() and not (data.split=="held").any()
    data["absolute_change"] = (data.pct - data.image_id.map(base.hybrid)).abs()
    data.to_csv(OUT/"sensitivity.csv", index=False)
    def summarize(group):
        return group.groupby("method").agg(n=("pct","size"),mean_pct=("pct","mean"),median=("pct","median"),
            nonempty=("pixels",lambda x:int((x>0).sum())),mean_abs_change=("absolute_change","mean"),
            p95_abs_change=("absolute_change",lambda x:x.quantile(.95)))
    result = pd.concat({k:summarize(v) for k,v in [("all",data), *data.groupby("label")]},
                       names=["label","method"])
    result.to_csv(FINAL/"ablation_results.csv")
    print(result.loc["all"].round(4).to_string())


if __name__ == "__main__":
    experiments()
