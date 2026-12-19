"""Đọc lại M1 V2. --snapshot lập danh mục ban đầu, không thay tệp đã có."""

from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
import sys

import cv2
import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules import m01_quality as old
from modules import m01_quality_calibration as cal
from modules import m01_quality_v2 as v
from modules import m01_quality_policy as policy
from modules.m01_v2_experiment import OUT, SECOND, Peak, LEVELS, dump, inputs
from modules.m01_v2_reports import LABELS

ROOTS = (old.SOURCE.parent, old.OUTPUT, SECOND)
REQUIRED = """quality_metrics quality_statistics quality_by_class quality_by_scope blur_analysis
noise_analysis illumination_analysis mask_sensitivity synthetic_validation calibration_results
threshold_sensitivity v1_v2_comparison ablation_results benchmark recommendations
manual_review_manifest manual_quality_labels synthetic_classification blur_matched monotonicity""".split()


def inventory(folder: Path) -> list[tuple[str,int,str]]:
    """Tính lại mã băm từng tệp, bao gồm cả tệp ẩn và bảng tổng hợp."""
    result = []
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        blob = path.read_bytes()
        result.append((path.relative_to(old.ROOT).as_posix(), len(blob),sha256(blob).hexdigest()))
    return result


def manifest(folder: Path, snapshot: bool = False) -> int:
    """Không chấp nhận thiếu, thừa, đổi đường dẫn, đổi kích thước hoặc nội dung."""
    target = OUT / f"sha256_{folder.name}.csv"
    if snapshot and not target.exists():
        with target.open("x",encoding="utf8",newline="") as stream:
            w=csv.writer(stream)
            w.writerow(["path","bytes","sha256"])
            w.writerows(inventory(folder))
    with target.open(encoding="utf8") as stream:
        expected=[(r["path"],int(r["bytes"]),r["sha256"]) for r in csv.DictReader(stream)]
    assert inventory(folder)==expected, folder
    return len(expected)


def read(path: Path) -> dict:
    """Không cho phép JSON biểu diễn số không hữu hạn."""
    def reject(token: str) -> None:
        raise ValueError(token)
    return json.loads(path.read_text(encoding="utf8"),parse_constant=reject)


def verify() -> None:
    """Kiểm tra đầu ra, độ tách tập và công thức tham chiếu ngoài đường chạy chính."""
    start=perf_counter()
    cv2.setNumThreads(1)
    config=cal.locked()
    run=read(OUT/"run.json")
    assert run["threshold_hash"]==sha256((OUT/"parameters.json").read_bytes()).hexdigest()
    for name in REQUIRED:
        assert (OUT/f"{name}.csv").stat().st_size>20
    base=inputs().set_index("image_id")
    df=pd.read_csv(OUT/"quality_metrics.csv",converters={k:float for k in old.METRICS})
    assert len(df)==len(base)==2152 and df.image_id.is_unique
    assert set(df.image_id)==set(base.index)
    assert set(config["calibration_ids"])==set(base[base.calibration].index)
    assert set(config["fit_ids"]).isdisjoint(config["hold_ids"])
    for stage in ("fit","hold"):
        s=pd.read_csv(OUT/f"synthetic_{stage}.csv")
        assert set(s.image_id)==set(config[stage+"_ids"])
        assert (s.calibration==(stage=="fit")).all()
        assert base.loc[s.image_id,"calibration"].eq(stage=="fit").all()
        assert set(s.kind)==set(LEVELS) and set(s.level)=={1,2,3}
        assert not s.duplicated(["image_id","kind","level"]).any() and len(s)==64*12*3
    review=pd.read_csv(OUT/"manual_review_manifest.csv")
    labels=pd.read_csv(OUT/"manual_quality_labels.csv",dtype=str,keep_default_na=False)
    assert len(review)==260 and review.image_id.is_unique and list(labels.columns)==LABELS
    assert list(review.image_id)==list(labels.image_id)
    assert set(df[df.v1_blur | df.flag_blur].image_id).issubset(review.image_id)
    assert set(df[df.mask_status=="uncertain"].image)==set(pd.read_csv(SECOND/"leaf_review.csv").image)
    assert df.ref_valid.sum()==248
    assert df.filter(regex="^score_").apply(lambda x:x.between(0,100).all()).all()
    assert df.v1_blur.sum()==104 and (df.v1_count>0).sum()==353
    plans=pd.read_csv(OUT/"recommendations.csv").groupby("image_id").size()
    errors=np.zeros(7)
    grids=0
    records=policy.classify(df,config).to_dict("records")
    selected=set(review.image_id)
    examples=set(run["examples"])
    with Peak() as peak:
        for d,flags in zip(df.to_dict("records"),records):
            uid,name=d["image_id"],d["image"]
            assert base.at[uid,"image"]==name
            folder=OUT/name
            m,report,plan,status=[read(folder/f"01_v2_{k}.json") for k in
                                  ("metrics","quality_report","recommendation","review_status")]
            for r in (m,report,plan,status):
                assert r["image_id"]==uid and r["image"]==name
            assert report["flags"]==flags
            assert all(d["flag_"+k]==flag for k,flag in flags.items())
            assert all(np.isclose(d["score_"+k],score) for k,score in report["scores"].items())
            assert plan["executed"] is False and plans[uid]==len(plan["steps"])
            assert plan["steps"]==policy.recommend(flags)["steps"]
            assert status["required"]==plan["review_required"]==d["review"]
            assert status["selected"]==(uid in selected)
            if uid in selected or uid in examples or d["review"]:
                with np.load(folder/"quality_maps.npz",allow_pickle=False) as maps:
                    assert set(maps.files)=={"brightness","contrast","entropy","noise","illumination","sharpness"}
                    for k in maps.files:
                        grid=maps[k]
                        assert grid.shape==(8,8) and not np.isinf(grid).any()
                        if np.isfinite(grid).any():
                            assert np.isclose(np.nanmedian(grid),d["local_"+k],atol=1e-12)
                grids+=1
            a=np.load(old.OUTPUT/name/"01_gray.npy",allow_pickle=False)
            assert np.array_equal(a,old.rgb_to_gray(old.read_rgb(old.SOURCE/name)))
            x=a/255.
            gx=np.diff(x,axis=0,append=x[-1:])
            gy=np.diff(x,axis=1,append=x[:,-1:])
            freq=np.histogram(a,bins=np.arange(257))[0]/a.size
            freq=freq[freq>0]
            lap=cv2.filter2D(x,-1,np.array([[0.,1,0],[1,-4,1],[0,1,0]]),borderType=cv2.BORDER_REFLECT_101)
            sx=cv2.filter2D(x,-1,np.array([[-1.,0,1],[-2,0,2],[-1,0,1]]))
            sy=cv2.filter2D(x,-1,np.array([[-1.,-2,-1],[0,0,0],[1,2,1]]))
            expected=[x.mean(),x.var(),-np.sum(freq*np.log2(freq)),np.hypot(gx,gy).mean(),
                      x.std(),lap.var(),(sx*sx+sy*sy).mean()]
            keys=[*old.METRICS,"rms","lap","ten"]
            errors=np.maximum(errors,np.abs(np.array(expected)-[m[k] for k in keys]))
            assert all(base.at[uid,k]==m[k]==d[k] for k in old.METRICS)
            with Image.open(SECOND/name/"02_leaf_mask.png") as im:
                leaf=np.asarray(im)>0
            assert np.isclose(x[leaf].mean(),m["leaf_mean"])
            valid=cv2.erode(leaf.astype("uint8"),np.ones((3,3),np.uint8),
                            borderType=cv2.BORDER_REFLECT_101)>0
            assert np.isclose(lap[valid].var(),m["leaf_lap"])
            assert np.isclose((sx[valid]**2+sy[valid]**2).mean(),m["leaf_ten"])
        assert errors.max()<1e-12
        files={folder.name:manifest(folder) for folder in ROOTS}
    result=dict(technical="PASS", real_validation="PENDING HUMAN REVIEW",
                files_hashed=files, images=len(df), json_files=len(df)*4, maps=grids,
                max_errors=dict(zip(keys,errors)), v1_equal=True, disjoint=True,
                synthetic=4608, peak_rss=peak.peak, seconds=perf_counter()-start)
    dump(OUT/"verification.json",result)
    print(result)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--snapshot",action="store_true")
    if parser.parse_args().snapshot:
        OUT.mkdir(exist_ok=True,parents=True)
        for root in ROOTS:
            print(root.name,manifest(root,True))
    else:
        verify()
