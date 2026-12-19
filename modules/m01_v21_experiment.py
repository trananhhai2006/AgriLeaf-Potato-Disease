"""Thử nghiệm toàn bộ ảnh màu, không lẫn nhãn bệnh vào lựa chọn thuật toán."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
from time import perf_counter

import cv2
import numpy as np
import pandas as pd
import psutil

from . import m01_v21_data as data
from .m01_v21_data import OUT, v1, v2, prior, save
from .m01_quality_v21 import assess_quality
from .m01_v21_calibration import locked
from .m01_quality_policy import FLAGS


def run(workers: int = 2) -> None:
    """Mỗi ảnh nhận một báo cáo đầy đủ ở chế độ thích ứng."""
    if workers not in (1,2):
        raise ValueError("Chỉ 1 hoặc 2 luồng")
    cv2.setNumThreads(1)
    p = locked()
    df = data.sources()
    before = pd.read_csv(v2.OUT/"quality_metrics.csv").set_index("image_id")
    def process(r: dict) -> tuple:
        start = perf_counter()
        rgb = v1.read_rgb(v1.SOURCE/r["image"])
        m = v2.load_mask(v2.SECOND/r["image"]/"02_leaf_mask.png")
        io = perf_counter()-start
        report = assess_quality(rgb,m,config=p,image_id=r["image_id"])
        return report,io

    t = perf_counter()
    rows,plans = [],[]
    write = 0.
    with prior.Peak() as ram, ThreadPoolExecutor(workers) as pool, (OUT/"reports.jsonl").open(
            "w",encoding="utf8") as stream:
        jobs = df.to_dict("records")
        for i,(row,(report,io)) in enumerate(zip(jobs,pool.map(process,jobs)),1):
            uid = row["image_id"]
            a = before.loc[uid]
            metrics = report["quality_metrics"]
            if any(abs(row[k]-metrics[k])>1e-12 for k in v1.METRICS):
                raise ValueError("Sai M1 V1")
            flags = report["quality_flags"]
            for step in report["recommendations"]:
                plans.append(dict(image_id=uid,**step))
            dest = sorted({s["target"] for s in report["recommendations"]})
            result = {k:row[k] for k in ("image_id","image","label","calibration","leaf_area",
                                        "candidate_area","mask_delta","ref_error","mask_confidence")}
            result.update({k:v for k,v in metrics.items() if not isinstance(v,(dict,list))})
            for k in FLAGS:
                result["v1_"+k] = row.get(k)
                result["v2_"+k] = bool(a["flag_"+k])
                result["v21_"+k] = flags[k]
            result.update({"score_"+k:v for k,v in report["degradation_scores"].items()})
            result.update({"used_"+k:k in report["activated"] for k in
                           ("band","scene","edge","impulse","gaussian","spatial","field","reference")})
            result.update(policy_count=sum(bool(report["policy_flags"][k]) for k in FLAGS),
                          review_jpeg=report["policy_flags"]["jpeg"],
                          review=report["review_required"],targets="|".join(dest),
                          keep=dest==["Keep"],flag_count=sum(bool(flags[k]) for k in FLAGS),
                          v2_count=a.flag_count,v1_count=a.v1_count,read_ms=io*1000,
                          compute_ms=report["processing_time_ms"],
                          mask=flags["mask"],severe=flags["severe_blur"])
            rows.append(result)
            tick = perf_counter()
            stream.write(json.dumps(report,ensure_ascii=False,allow_nan=False)+"\n")
            write += perf_counter()-tick
            if i%400==0:
                print(i,round(perf_counter()-t,1),flush=True)
        real = pd.DataFrame(rows)
        tick = perf_counter()
        save("quality_metrics.csv",real)
        save("recommendations.csv",pd.DataFrame(plans))
        write += perf_counter()-tick
    elapsed = perf_counter()-t
    numeric = real.select_dtypes("number")
    save("distributions.csv",numeric.describe(percentiles=[.05,.5,.95]).T.reset_index())
    compared = []
    for key,group in [("all",real),*real.groupby("label")]:
        for ver,n in (("v1","v1_count"),("v2","v2_count"),("v21","flag_count")):
            compared.append(dict(label=key,version=ver,images=len(group),
                                 any_flags=int((group[n]>0).sum()),multiple=int((group[n]>1).sum()),
                                 **{k:group[f"{ver}_{k}"].sum(min_count=1) for k in FLAGS}))
    save("v1_v2_v21_comparison.csv",pd.DataFrame(compared))
    changed = np.logical_or.reduce([(real["v2_"+k]!=real["v21_"+k]) for k in FLAGS])
    save("disagreements.csv",real[changed])
    save("late_blight_blur.csv",real[real.label.str.contains("Late") & real.v1_blur])
    masks = real[real["mask"]].copy()
    masks["small"] = masks.leaf_area<.1
    masks["full"] = masks.leaf_area==1
    masks["sensitive"] = masks.mask_delta>p["previous"]["stats"]["mask_delta"]["p95"]
    masks["disputed"] = masks.ref_error>p["previous"]["stats"]["ref_error"]["p95"]
    save("m02_handoff.csv",masks)
    save("review_queue.csv",real[real.review])
    manifest = pd.read_csv(v2.OUT/"manual_review_manifest.csv")
    labels = pd.read_csv(v2.OUT/"manual_quality_labels.csv")
    assert list(manifest.image_id)==list(labels.image_id)
    save("manual_review_status.json",dict(images=len(labels),completed=int(labels.overall_quality.count()),
         state="PENDING HUMAN REVIEW",source="outputs/m01_v2/manual_quality_labels.csv"))
    examples = []
    for cond in (real.v1_blur & ~real.v21_blur, real.label.str.contains("Late") & real.v1_blur,
                 real["mask"] & (real.leaf_area==1),real.v21_noise|real.v21_uneven,
                 real.keep,real.flag_count>=2):
        chosen = real[cond & ~real.image_id.isin(examples)]
        if not chosen.empty and len(examples)<5:
            r = chosen.iloc[0]
            examples.append(r.image_id)
            x = v1.read_rgb(v1.SOURCE/r.image)
            mask = v2.load_mask(v2.SECOND/r.image/"02_leaf_mask.png")
            out = assess_quality(x,mask,"research",p,image_id=r.image_id)
            save("example_"+r.image_id+".json",out)
    log = dict(images=len(rows),workers=workers,seconds=elapsed,write_seconds=write,
               read_seconds_sum=float(real.read_ms.sum()/1000),peak_rss=ram.peak,
               ram=psutil.virtual_memory().total,median_ms=float(real.compute_ms.median()),
               p95_ms=float(real.compute_ms.quantile(.95)),per_second=len(rows)/elapsed,
               examples=examples,review=int(real.review.sum()),keep=int(real.keep.sum()),
               disagreements=int(changed.sum()),mask=len(masks),severe=int(real.severe.sum()),
               activated={k:int(real[k].sum()) for k in real if k.startswith("used_")},
               targets={k:int(real.targets.str.contains(k,regex=False).sum()) for k in
                        ("M2","M3","M4","M5","M6","Review","Keep")},
               lock=prior.read(OUT/"lock.json")["sha256"])
    save("run.json",log)
    print(log)


if __name__=="__main__":
    run()
