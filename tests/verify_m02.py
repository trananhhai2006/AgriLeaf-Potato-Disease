"""Đọc độc lập toàn bộ đầu ra M2 bằng Pillow và NumPy, chạy từ thư mục gốc."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter

import cv2
import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments.m02.design import FINAL, OUT
from modules import m01_quality as m
from modules.m02_core.config import PATH, checked
from modules.m02_core.correction import correct
from modules.m02_core.point_operations import GAMMAS, overlay


def verify() -> None:
    """Kiểm tra khóa, tập ảnh, bảy tệp mỗi ảnh, hợp đồng M1 và số liệu bàn giao."""
    cv2.setNumThreads(1)
    start = perf_counter()
    doc = json.loads(PATH.read_text())
    cfg = checked(doc)
    assert doc == json.loads((FINAL/"parameters.json").read_text())
    assert doc["sha256"] == json.loads((FINAL/"run.json").read_text())["hash"]
    src = pd.read_csv(OUT/"sources.csv").set_index("image_id")
    assert src.index.is_unique and len(src)==2152 and set(src.image)=={f.relative_to(m.SOURCE).as_posix() for f in m.image_paths()}
    for r in pd.read_csv(OUT/"near_duplicates.csv").itertuples():
        assert src.at[r.a,"split"] == src.at[r.b,"split"]
    assert src.groupby("rgb_sha256").split.nunique().max()==1
    def table(name):
        df = pd.read_csv(FINAL/(name+".csv")).set_index("image_id")
        assert df.index.is_unique and set(df.index)==set(src.index)
        assert (df.image == src.loc[df.index,"image"]).all()
        return df
    qa, masks, stats, hand, times = map(table, ["quality_comparison","leaf_mask_evaluation",
        "lesion_candidate_statistics","m03_handoff","benchmark"])
    assert (times.compute_ms>0).all() and stats.outside.sum()==0
    assert set(pd.read_csv(FINAL/"review_queue.csv").image_id)==set(hand.index[hand.review])
    assert set(pd.read_csv(FINAL/"handoff_116.csv").image_id)==set(src.index[src.handoff])
    t = pd.read_csv(FINAL/"gamma_experiments.csv")
    assert len(t)==21520 and set(t.image_id)==set(src.index) and set(t.gamma)==set(GAMMAS)
    assert (t.groupby("image_id").gamma.nunique()==10).all()
    folders = {f.relative_to(FINAL).as_posix() for f in (FINAL/"processing").glob("*/*") if f.is_dir()}
    assert folders == set(hand.folder) and len(folders)==2152
    names = {"02_"+k+".png" for k in ("leaf_mask","roi_mask","disease_candidate_mask","overlay","rgb")}
    errors = np.zeros(4)
    for i,(uid,row) in enumerate(src.iterrows(),1):
        folder = FINAL/hand.at[uid,"folder"]
        assert folder==FINAL/"processing"/row.label/uid
        assert {p.name for p in folder.iterdir()}==names|{"02_metrics.json","02_photo.npy"}
        r = json.loads((folder/"02_metrics.json").read_text(encoding="utf8"))
        json.dumps(r,allow_nan=False)
        assert r["image"]==row.image and r["image_id"]==m.image_id(row.image)==uid
        assert r["config_sha256"]==doc["sha256"] and r["gamma"]==qa.at[uid,"gamma"]==hand.at[uid,"gamma"]
        assert r["review_required"]==hand.at[uid,"review"] and r["m03"]==hand.at[uid,"suggestion"]
        x = m.read_rgb(m.SOURCE/row.image)
        assert sha256(x.tobytes()).hexdigest()==row.rgb_sha256
        def load(name):
            with Image.open(folder/("02_"+name+".png")) as image:
                a = np.array(image)
            assert a.dtype==np.uint8 and a.shape[:2]==(256,256)
            if name.endswith("_mask"):
                assert a.ndim==2 and ((a==0)|(a==255)).all()
                return a==255
            return a
        rgb = load("rgb")
        assert np.array_equal(rgb,correct(x,r["gamma"],cfg["space"]))
        y = np.load(folder/"02_photo.npy",allow_pickle=False)
        assert y.dtype==np.uint8 and np.array_equal(y,m.rgb_to_gray(rgb))
        leaf, roi, cand = map(load,["leaf_mask","roi_mask","disease_candidate_mask"])
        lo, hi = cfg["bounds"]
        assert np.array_equal(roi,(y>=lo)&(y<=hi)) and roi.sum()==r["roi_pixels"]
        assert not (cand & ~leaf).any() and np.array_equal(load("overlay"),overlay(rgb,leaf,cand))
        assert cand.sum()==stats.at[uid,"lesion_pixels"]==r["lesion_pixels"]==sum(r["regions"]["areas"])
        assert leaf.sum()==stats.at[uid,"leaf_pixels"]==r["leaf_pixels"]
        assert np.isclose(leaf.mean(),masks.at[uid,"area"])
        if masks.at[uid,"unreliable"]:
            assert r["severity_pct"] is None and pd.isna(stats.at[uid,"severity_pct"])
            assert r["gamma"]==1 and r["review_required"]
        else:
            assert 0<leaf.sum()<leaf.size and r["severity_pct"]==100*int(cand.sum())/int(leaf.sum())
            assert np.isclose(r["severity_pct"],stats.at[uid,"severity_pct"])
        for step,gray in (("before",m.rgb_to_gray(x)),("after",y)):
            report = r["m1_"+step]
            assert report["version"]=="2.1"
            values = m.measure(gray)
            errors = np.maximum(errors,[abs(values[k]-report["quality_metrics"][k]) for k in m.METRICS])
            assert all(abs(values[k]-qa.at[uid,step+"_"+k])<1e-10 for k in m.METRICS)
        if i%500==0:
            print(i,errors,flush=True)
    assert errors.max()<1e-10
    report = dict(images=len(src),files=len(src)*7,outside=0,missing=0,config=doc["sha256"],
                  errors=errors.tolist(),seconds=perf_counter()-start,validation="PENDING HUMAN ANNOTATION")
    (FINAL/"verification.json").write_text(json.dumps(report,indent=2))
    print(report)


if __name__=="__main__":
    verify()
