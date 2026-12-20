"""Đánh giá tập ảnh màu bằng API chính thức. Không ghi vào đầu ra M2."""
from concurrent.futures import ThreadPoolExecutor
import json
from hashlib import sha256
from time import perf_counter

import cv2
import pandas as pd

from modules import m01_quality as m
from modules.m01_core.config import portable
from modules.m01_core.mask_quality import image_id, load_mask
from .baseline import Peak

OUT = m.OUTPUT / "assessment"


def run(workers: int = 2) -> dict:
    """Đo thích ứng theo ảnh, ghi từng báo cáo để giới hạn bộ nhớ."""
    if workers not in (1, 2):
        raise ValueError("Chọn một hoặc hai luồng")
    cv2.setNumThreads(1)
    params = portable()
    OUT.mkdir(parents=True, exist_ok=True)
    paths = m.image_paths()

    def process(name: str) -> tuple[dict, float]:
        start = perf_counter()
        rgb = m.read_rgb(m.SOURCE / name)
        path = m.ROOT / "outputs/research/m02/v1" / name / "02_leaf_mask.png"
        mask = load_mask(path) if path.is_file() else None
        io = perf_counter() - start
        return m.assess_quality(rgb, mask, config=params, image_id=image_id(name)), io

    names = [f.relative_to(m.SOURCE).as_posix() for f in paths]
    rows, plans = [], []
    written = 0.
    start = perf_counter()
    tmp = OUT / "reports.jsonl.tmp"
    with Peak() as ram, ThreadPoolExecutor(workers) as pool, tmp.open("w", encoding="utf8") as stream:
        for name, (report, io) in zip(names, pool.map(process, names), strict=True):
            uid = report["image_id"]
            plans.extend(dict(image_id=uid, **step) for step in report["recommendations"])
            targets = sorted({step["target"] for step in report["recommendations"]})
            row = dict(image_id=uid, image=name, mask_status=report["mask_status"],
                       targets="|".join(targets), keep=targets == ["Keep"],
                       review=report["review_required"], read_ms=io * 1000,
                       compute_ms=report["processing_time_ms"])
            for group, prefix in [("quality_metrics", ""), ("quality_flags", "flag_"),
                                  ("degradation_scores", "score_"), ("policy_flags", "policy_")]:
                row.update({prefix+k: v for k, v in report[group].items() if not isinstance(v, dict)})
            rows.append(row)
            tick = perf_counter()
            stream.write(json.dumps(report, ensure_ascii=False, allow_nan=False) + "\n")
            written += perf_counter() - tick
        frame = pd.DataFrame(rows)
        if not frame.image_id.is_unique:
            raise ValueError("Trùng mã ảnh")
        tick = perf_counter()
        for name, df in [("quality_metrics", frame), ("recommendations", pd.DataFrame(plans)),
                         ("review_queue", frame[frame.review]), ("m02_handoff", frame[frame.flag_mask])]:
            df.to_csv(OUT / f"{name}.csv", encoding="utf-8-sig", index=False, na_rep="NA")
        written += perf_counter() - tick
    tmp.replace(OUT / "reports.jsonl")
    elapsed = perf_counter() - start
    info = dict(images=len(rows), workers=workers, mode="adaptive", version=params["version"],
                seconds=elapsed, per_second=len(rows)/elapsed, write_seconds=written,
                read_seconds_sum=float(frame.read_ms.sum()/1000), peak_rss=ram.peak,
                median_ms=float(frame.compute_ms.median()), p95_ms=float(frame.compute_ms.quantile(.95)),
                review=int(frame.review.sum()), keep=int(frame.keep.sum()), mask=int(frame.flag_mask.sum()),
                config_sha256=sha256((m.ROOT / "configs/m01_quality.json").read_bytes()).hexdigest())
    (OUT / "run.json").write_text(json.dumps(info, indent=2, allow_nan=False), encoding="utf8")
    return info


if __name__ == "__main__":
    print(run())
