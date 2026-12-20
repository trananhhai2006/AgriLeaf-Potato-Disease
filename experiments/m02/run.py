"""Đánh giá M2 đã khóa, hai luồng, xử lý riêng từng ảnh và không lưu biến thể."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
import pandas as pd
import psutil

from modules import m01_quality as m
from modules.m02_point_piecewise import process_image
from modules.m02_core.config import PATH, checked, digest
from modules.m02_core.leaf import compare
from .design import FINAL, OLD, OUT, pair
from functools import lru_cache


@lru_cache(maxsize=1)
def limits() -> dict:
    """Đọc ngưỡng bất biến để tính lại đối chứng."""
    return json.loads((OLD / "parameters.json").read_text())["thresholds"]

IMAGES = {"02_rgb": "rgb", "02_leaf_mask":"leaf_mask", "02_roi_mask":"roi_mask",
          "02_disease_candidate_mask":"lesion_mask", "02_overlay":"overlay"}


def save(path: Path, obj: dict) -> None:
    """Từ chối xuất các giá trị không hữu hạn."""
    path.write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False), encoding="utf8")


def process(row: dict) -> tuple:
    """Chỉ tên tương đối và mã được dùng để đọc hoặc ghi, không điều khiển thuật toán."""
    t = perf_counter()
    name, uid = row["image"], row["image_id"]
    x = m.read_rgb(m.SOURCE / name)
    read_ms = (perf_counter()-t)*1000
    z = process_image(x, image_id=uid)
    t = perf_counter()
    folder = FINAL / "processing" / row["label"] / uid
    folder.mkdir(parents=True, exist_ok=True)
    np.save(folder / "02_photo.npy", z.pop("gray"), allow_pickle=False)
    leaf, lesion = z["leaf_mask"], z["lesion_mask"]
    for filename, key in IMAGES.items():
        a = z.pop(key)
        if a.dtype == bool:
            a = a.astype("uint8")*255
        else:
            a = cv2.cvtColor(a, cv2.COLOR_RGB2BGR)
        if not cv2.imwrite(str(folder / (filename+".png")), a, [cv2.IMWRITE_PNG_COMPRESSION, 1]):
            raise OSError(filename)
    trials = z.pop("gamma_trials")
    save(folder / "02_metrics.json", dict(image=name, **z))
    write_ms = (perf_counter()-t)*1000
    tags = {k:row[k] for k in ("image_id","image","label","split")}
    prior = m.load_mask(OLD / name / "02_leaf_mask.png")
    cand = m.load_mask(OLD / name / "02_disease_candidate_mask.png")
    status = z["mask_reliability"]
    qa = dict(**tags, gamma=z["gamma"], proposal=z["proposal"], old_gamma=row["gamma"],
              accepted=z["gamma"] != 1., reason="|".join(z["rejection"]), decision=z["decision"],
              **z["proposal_metrics"])
    for stage in ("before","after"):
        report = z["m1_"+stage]
        d = report["quality_metrics"]
        qa.update({stage+"_"+k:d[k] for k in [*m.METRICS, "black","white","dct_noise"]})
        qa.update({stage+"_flag_"+k:v for k,v in report["policy_flags"].items()})
        qa[stage+"_leaf_mean"] = (d.get("leaf") or {}).get("mean")
        qa[stage+"_legacy_flag"] = any(m.diagnose(d, limits()).values())
    mask = dict(**tags, handoff=row["handoff"], reference=row["reference"], old_area=prior.mean(),
                method=z["leaf_method"], change=float((leaf ^ prior).mean()),
                area=status["area"], delta=status["mask_delta"], drift=status["threshold_delta"],
                unreliable=status["status"] != "provisional", reason="|".join(status["reasons"]))
    if row["reference"]:
        ref, corr, gap = pair(name, m.rgb_to_gray(x))
        assert corr >= .9 and gap > 0
        for method, a in (("old",prior), ("new",leaf)):
            mask.update({method+"_"+k:v for k,v in compare(a, ref).items()})
    regions = z["regions"]
    stats = dict(**tags, leaf_pixels=z["leaf_pixels"], lesion_pixels=z["lesion_pixels"],
                 severity_pct=z["severity_pct"], old_pct=row["severity_pct"], old_pixels=int(cand.sum()),
                 overlap=int((cand & lesion).sum()), added=int((lesion & ~cand).sum()),
                 lost=int((cand & ~lesion).sum()), outside=int((lesion & ~leaf).sum()),
                 regions=regions["regions"], largest=regions["largest"], mean_area=regions["mean_area"],
                 review=z["review_required"], uncertain=mask["unreliable"], **z["removed"])
    handoff = dict(**tags, folder=folder.relative_to(FINAL).as_posix(), mask_status=status["status"],
                   gamma=z["gamma"], review=z["review_required"], suggestion=z["m03"],
                   reasons="|".join(z["uncertainty"]),
                   **{k:z["m1_after"]["policy_flags"][k] for k in
                      ("clipping","bright","dark","low_contrast","noise","impulse","blur","uneven")})
    timing = dict(**tags, read_ms=read_ms, write_ms=write_ms, compute_ms=z["processing_time_ms"],
                  **z["times_ms"])
    timing["total_ms"] = timing["read_ms"]+timing["compute_ms"]+timing["write_ms"]
    return qa, mask, stats, handoff, timing, [dict(image_id=uid, **r) for r in trials]


def run(workers: int = 2) -> None:
    """Lưu bảng tổng hợp sau khi toàn bộ tác vụ thành công."""
    if workers not in (1, 2):
        raise ValueError("Chọn một hoặc hai luồng")
    cv2.setNumThreads(1)
    cfg = checked(json.loads(PATH.read_text()))
    FINAL.mkdir(parents=True, exist_ok=True)
    save(FINAL / "parameters.json", json.loads(PATH.read_text()))
    rows = pd.read_csv(OUT / "sources.csv")
    assert len(rows) == rows.image_id.nunique() == 2152
    start = perf_counter()
    records = []
    with ThreadPoolExecutor(workers) as pool:
        for i, result in enumerate(pool.map(process, rows.to_dict("records")), 1):
            records.append(result)
            if i%250 == 0:
                print(i, round(perf_counter()-start, 1), flush=True)
    qa, masks, stats, hand, times = [pd.DataFrame(group) for group in list(zip(*records))[:5]]
    trials = pd.DataFrame([item for r in records for item in r[-1]])
    def write(name, df):
        df.to_csv(FINAL / (name+".csv"), encoding="utf-8-sig", index=False, na_rep="NA")
    for name, df in zip(("quality_comparison","leaf_mask_evaluation","lesion_candidate_statistics",
                         "m03_handoff","benchmark","gamma_experiments"), (qa,masks,stats,hand,times,trials)):
        write(name,df)
    write("review_queue", hand[hand.review])
    write("failure_cases", masks[masks.unreliable | (masks.new_difference > cfg["ref_limit"]) |
                                 (masks.new_iou < masks.old_iou)].merge(
        qa[["image_id","reason"]].rename(columns={"reason":"gamma_reason"}),on="image_id"))
    write("handoff_116", masks[masks.handoff])
    result = stats.merge(qa[["image_id","accepted","before_legacy_flag","after_legacy_flag"]],on="image_id")
    table = []
    for key,g in [("all",result), *result.groupby("label")]:
        t = g.severity_pct
        table.append(dict(label=key, n=len(g), valid=t.count(), mean_leaf=g.leaf_pixels.mean()/65536,
                          mean=t.mean(), median=t.median(), std=t.std(), p05=t.quantile(.05), p95=t.quantile(.95),
                          nonempty=(g.lesion_pixels>0).sum(), old_pct=g.old_pct.mean(),
                          uncertain=g.uncertain.sum(), review=g.review.sum(), corrected=g.accepted.sum(),
                          unchanged=(~g.accepted).sum(), before=g.before_legacy_flag.sum(),
                          after=g.after_legacy_flag.sum(), overlap=g.overlap.sum(), old_pixels=g.old_pixels.sum(),
                          pixels=g.lesion_pixels.sum()))
    write("severity_statistics", pd.DataFrame(table))
    elapsed = perf_counter()-start
    memory = psutil.Process().memory_info()
    log = dict(images=len(rows), workers=workers, cv_threads=cv2.getNumThreads(), seconds=elapsed,
               throughput=len(rows)/elapsed, peak_mib=getattr(memory,"peak_wset",memory.rss)/2**20,
               median=times.select_dtypes("number").median().to_dict(),
               p95=times.select_dtypes("number").quantile(.95).to_dict(), hash=digest(cfg))
    save(FINAL / "run.json", log)
    print(log)


if __name__ == "__main__":
    run()
