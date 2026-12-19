"""Đọc lại kết quả và danh mục V2.1. Chạy từ gốc bằng Python không tối ưu hóa."""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter

import cv2
import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modules.m01_v21_data import OUT, v1, v2, prior, save, design, sources, variant, RECIPES
from modules.m01_quality_v21 import assess_quality, portable, MODES
from modules.m01_v21_calibration import locked, load_phase
from modules.m01_quality_policy import FLAGS

ROOTS = (v1.SOURCE.parent,v1.OUTPUT,v2.OUT,v2.SECOND)


def manifest(folder: Path, snapshot: bool=False) -> int:
    """So sánh nội dung, kích thước và đường dẫn. Không ghi đè mốc đã lập."""
    path = OUT/f"sha256_{folder.name}.csv"
    files = sorted(p for p in folder.rglob("*") if p.is_file())
    def record(p: Path) -> list[str]:
        blob = p.read_bytes()
        return [p.relative_to(v1.ROOT).as_posix(),str(len(blob)),sha256(blob).hexdigest()]
    if snapshot and not path.exists():
        with path.open("x",encoding="utf8",newline="") as stream:
            w = csv.writer(stream)
            w.writerow(["path","bytes","sha256"])
            w.writerows(map(record,files))
    else:
        with path.open(encoding="utf8") as stream:
            rows = csv.reader(stream)
            assert next(rows)==["path","bytes","sha256"]
            for p,row in zip(files,rows,strict=True):
                assert record(p)==row,p
    return len(files)


def check() -> dict:
    """So sánh lại báo cáo với M1 V1, dự đoán và phép đo ngoài đường chạy theo lô."""
    cv2.setNumThreads(1)
    cfg = locked()
    assert cfg["design"]==design()
    assert portable()["study_lock"]==prior.read(OUT/"lock.json")["sha256"]
    base = sources().set_index("image_id")
    required = """quality_metrics impulse_noise_comparison gaussian_noise_comparison
        illumination_comparison mixed_degradation_results blur_comparison jpeg_comparison
        color_cast_comparison calibration_results threshold_sensitivity synthetic_validation
        held_source_evaluation ablation_results mode_comparison benchmark profiling_results
        memory_usage v1_v2_v21_comparison failure_cases recommendations m02_handoff
        mixed_measures noise_summary review_queue""".split()
    for name in required:
        assert (OUT/(name+".csv")).stat().st_size>30,name
    run = prior.read(OUT/"run.json")
    assert run["lock"]==portable()["study_lock"]
    df = pd.read_csv(OUT/"quality_metrics.csv",converters={k:float for k in v1.METRICS})
    assert len(df)==len(base)==2152 and df.image_id.is_unique
    assert set(base.index)==set(df.image_id)
    md = pd.read_csv(OUT/"m02_handoff.csv")
    assert len(md)==116 and md.small.sum()==3 and md.full.sum()==2
    assert set(md.image_id)==set(cfg["audited_masks"])
    steps = pd.read_csv(OUT/"recommendations.csv")
    plans = steps.groupby("image_id").size()
    reasons = steps.groupby("image_id")["reason"].agg(list).to_dict()
    assert not steps.reason.str.contains("?",regex=False).any()
    assert prior.read(OUT/"manual_review_status.json")["images"]==260
    error = 0.
    with (OUT/"reports.jsonl").open(encoding="utf8") as stream:
        for line,row in zip(stream,df.to_dict("records"),strict=True):
            assert "?" not in line
            report = json.loads(line)
            json.dumps(report,allow_nan=False)
            uid = row["image_id"]
            assert uid==report["image_id"] and report["mode"]=="adaptive"
            assert report["review_required"]==row["review"]
            assert len(report["recommendations"])==plans[uid]
            assert reasons[uid]==[s["reason"] for s in report["recommendations"]]
            assert all(not s["executed"] for s in report["recommendations"])
            assert sum(report["policy_flags"][k] for k in FLAGS)==row["policy_count"]
            assert all(report["quality_flags"][k]==row["v21_"+k] for k in FLAGS)
            assert row["image"]==base.at[uid,"image"]
            for k in v1.METRICS:
                assert row[k]==report["quality_metrics"][k]
                error = max(error,abs(row[k]-base.at[uid,k]))
    assert error<1e-12
    for uid in run["examples"]:
        example = prior.read(OUT/f"example_{uid}.json")
        assert len(example["quality_metrics"]["maps"])==6 and example["image_id"]==uid
    fit,hold = load_phase("fit"),load_phase("hold")
    assert not set(fit.image_id)&set(hold.image_id)
    for phase,part in (("fit",fit),("hold",hold)):
        assert base.loc[part.image_id,"calibration"].eq(phase=="fit").all()
        assert not part.duplicated(["image_id","kind","level"]).any()
        for cohort,count,kinds in (("legacy",64,prior.LEVELS),("new",48,RECIPES)):
            a = part[part.cohort==cohort]
            assert a.image_id.nunique()==count and set(a.kind)==set(kinds)
            assert set(a.level)=={1,2,3} and len(a)==count*len(kinds)*3
    pred = pd.read_csv(OUT/"predictions.csv")
    assert pred[["image_id","kind","level"]].equals(hold[["image_id","kind","level"]])
    # Soát ma trận nhầm lẫn từng nhãn mà không dùng hàm tính chỉ số của thực nghiệm.
    for t in pd.read_csv(OUT/"synthetic_validation.csv").itertuples():
        src,part = t.scope.split("_")
        mixed = pred[["blur","noise","impulse","dark","bright","uneven","jpeg","color","low_contrast"]].sum(axis=1)>1
        use = (pred.cohort==src)&(True if part=="all" else mixed==(part=="mixed"))
        a,b = pred.loc[use,t.issue],pred.loc[use,t.mode+"_"+t.issue].astype(bool)
        assert ((a&b).sum(),(~a&b).sum(),(a&~b).sum(),(~a&~b).sum())==(t.tp,t.fp,t.fn,t.tn)
    samples = pred.groupby(["cohort","kind","level"]).head(1)
    for t in samples.to_dict("records"):
        uid = t["image_id"]
        item = base.loc[uid]
        x = v1.read_rgb(v1.SOURCE/item.image)
        leaf = v2.load_mask(v2.SECOND/item.image/"02_leaf_mask.png")
        z = (variant(x,uid,t["kind"],t["level"]) if t["cohort"]=="new" else
             prior.degrade(x,t["kind"],t["level"],uid))
        for mode in MODES:
            check = assess_quality(z,leaf,mode,portable(),image_id=uid)
            for k in ("blur","noise","impulse","dark","bright","uneven","jpeg","color","low_contrast"):
                flag = check["quality_flags"][k]
                stored = t[mode+"_"+k]
                assert (pd.isna(stored) if flag is None else flag==stored),(uid,k,mode,flag,stored)
    books = prior.read(OUT/"notebook_checks.json")
    assert len(books)==4 and all(v["cells"]>=1 for v in books.values())
    return dict(notebooks=books,images=len(df),max_v1_error=error,disjoint=True,new=6624,legacy=4608,
                regenerated=len(samples),api_checks=len(samples)*3,review_masks=len(md),
                synthetic_table_rows=len(pred),real_validation="PENDING HUMAN REVIEW")


if __name__=="__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot",action="store_true")
    snap = ap.parse_args().snapshot
    if not __debug__:
        raise RuntimeError("Phải bật assert")
    OUT.mkdir(exist_ok=True)
    start = perf_counter()
    result = {} if snap else check()
    result["files"] = {}
    for folder in ROOTS:
        result["files"][folder.name] = manifest(folder,snap)
        print(folder.name,result["files"][folder.name],flush=True)
    if not snap:
        result.update(seconds=perf_counter()-start,outputs="PASS")
        save("verification.json",result)
        print(result)
