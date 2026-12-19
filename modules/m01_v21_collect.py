"""Chạy theo lô nhỏ. Không giữ ảnh biến thể trong bảng dữ liệu."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from time import perf_counter

import cv2
import pandas as pd

from . import m01_v21_data as data
from .m01_v21_data import OUT, v1, v2, prior, save
from .m01_v21_features import Frame


def collect_one(item: tuple) -> list[dict]:
    """Dùng cùng ảnh nguồn cho các mức. Không truyền nhãn vào bộ đo."""
    uid,name,trust,legacy = item
    x = v1.read_rgb(v1.SOURCE/name)
    m = v2.load_mask(v2.SECOND/name/"02_leaf_mask.png")
    rows = []
    cases = prior.LEVELS if legacy else data.RECIPES
    for kind in cases:
        for level in (1,2,3):
            z = prior.degrade(x,kind,level,uid) if legacy else data.variant(x,uid,kind,level)
            f = Frame(z,m,trust)
            f.study()
            # Bộ đối chiếu V2 dùng đúng mặt nạ cũ kể cả khi V2.1 không dùng.
            if not trust and not legacy:
                old = Frame(z,m)
                old.m = m
                old.add("reference")
                f.d["local_brightness_spread"] = old.d["local_brightness_spread"]
            rows.append(dict(image_id=uid,kind=kind,level=level,**f.d))
    return rows


def collect(stage: str, workers: int) -> None:
    """Không cho dùng tập giữ riêng khi chưa kiểm tra dấu khóa."""
    cv2.setNumThreads(1)
    plan = data.design()
    if stage=="hold":
        from .m01_v21_calibration import locked
        if plan!=locked()["design"]:
            raise ValueError("Thiết kế đã thay đổi")
    elif stage!="fit":
        raise ValueError("Sai tập")
    base = data.sources().set_index("image_id")
    for legacy in (False,True):
        ids = plan[("previous_" if legacy else "")+stage]
        name = ("legacy_" if legacy else "new_")+stage
        items = [(uid,base.at[uid,"image"],base.at[uid,"mask_confidence"]=="provisional",legacy)
                 for uid in ids]
        start = perf_counter()
        rows = []
        with prior.Peak() as peak, ThreadPoolExecutor(workers) as pool:
            for i,batch in enumerate(pool.map(collect_one,items),1):
                rows.extend(batch)
                if i%8==0:
                    print(name,i,len(rows),round(perf_counter()-start,2),flush=True)
            frame = pd.DataFrame(rows)
            if legacy:
                before = pd.read_csv(v2.OUT/f"synthetic_{stage}.csv")
                keys = ["image_id","kind","level"]
                a,b = (t.set_index(keys).sort_index() for t in (frame,before))
                if not a.index.equals(b.index) or (a[v1.METRICS]-b[v1.METRICS]).abs().max().max()>1e-12:
                    raise ValueError("Sai biến thể V2")
            save(name+".csv",frame)
        save(name+".json",dict(seconds=perf_counter()-start,rss=peak.peak,workers=workers,
             count=len(rows),sha256=sha256((OUT/(name+".csv")).read_bytes()).hexdigest()))


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage",choices=["fit","hold"])
    parser.add_argument("--workers",type=int,choices=[1,2],default=2)
    a = parser.parse_args()
    collect(a.stage,a.workers)
