"""Chạy theo thứ tự extract, fit, evaluate. Không chỉnh mốc đã nghiệm thu."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
from threading import Event, Thread

import cv2
import numpy as np
import pandas as pd
import psutil

from . import m01_quality as old
from . import m01_quality_metrics as q
from . import m01_quality_v2 as v
from .m01_quality_v2 import OUT, SECOND

SEED = 45601
LEVELS = {"gaussian_blur": [.6, 1.3, 2.5], "motion": [3, 7, 13], "defocus": [1, 3, 5],
          "gaussian_noise": [4, 12, 25], "salt_pepper": [.005, .025, .07],
          "under": [.85, .6, .35], "over": [1.15, 1.5, 2.], "contrast": [.8, .55, .3],
          "uneven": [.2, .5, .8], "jpeg": [75, 35, 10], "cast": [.08, .2, .4],
          "mixed": [.6, 1.3, 2.5]}


def dump(path: Path, obj: dict) -> None:
    """Chỉ ghi trong cây V2. Chặn NaN, Infinity hoặc đường dẫn không hợp lệ."""
    if not path.resolve().is_relative_to(OUT.resolve()):
        raise ValueError("Đích phải nằm trong M1 V2")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2),
                    encoding="utf8")


def read(path: Path) -> dict:
    """Đọc cấu hình đã lưu."""
    return json.loads(path.read_text(encoding="utf8"))


def table(df: pd.DataFrame, name: str) -> None:
    """Xuất CSV có ký hiệu NA tường minh."""
    if Path(name).name != name or not name.endswith(".csv"):
        raise ValueError("Yêu cầu tên bảng CSV")
    df.to_csv(OUT/name, index=False, na_rep="NA", encoding="utf-8-sig")


def inputs() -> pd.DataFrame:
    """Khóa định danh bằng đúng phép chia M1. Không chia lại sau khi tạo biến thể."""
    df = pd.read_csv(old.OUTPUT/"quality.csv", converters={k: float for k in old.METRICS})
    paths = {f.relative_to(old.SOURCE).as_posix() for f in old.image_paths()}
    if not df.image.is_unique or paths != set(df.image) or not old.split_calibration(df).equals(df.calibration):
        raise ValueError("Sai định danh hoặc phép chia M1")
    df["image_id"] = df.image.map(v.image_id)
    if not df.image_id.is_unique:
        raise ValueError("Trùng mã rà soát")
    return df


class Peak:
    """Theo dõi bộ nhớ thường trú của tiến trình đang chạy mỗi 50 ms."""

    def __init__(self) -> None:
        self.end = Event()
        self.process = psutil.Process()
        self.peak = self.process.memory_info().rss
        self.start = self.peak

    def poll(self) -> None:
        """Lấy mẫu cho tới khi kết thúc giai đoạn đo."""
        while not self.end.wait(.05):
            self.peak = max(self.peak, self.process.memory_info().rss)

    def __enter__(self) -> Peak:
        self.thread = Thread(target=self.poll, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *args: object) -> None:
        self.end.set()
        self.thread.join()


def _one(row: dict) -> dict:
    from .m02_experiment import reference
    t = perf_counter()
    name = row["image"]
    rgb = old.read_rgb(old.SOURCE/name)
    y = np.load(old.OUTPUT/name/"01_gray.npy", allow_pickle=False)
    if not np.array_equal(y, old.rgb_to_gray(rgb)):
        raise ValueError(f"Không khớp màu và xám {name}")
    mask = v.load_mask(SECOND/name/"02_leaf_mask.png")
    cand = v.load_mask(SECOND/name/"02_disease_candidate_mask.png")
    io = perf_counter()-t
    values, _ = v.features(rgb, mask)
    if any(row[k] != values[k] for k in old.METRICS):
        raise ValueError(f"Sai khác M1 {name}")
    ref, corr = reference(name, y)
    result = dict(image_id=row["image_id"], image=name, label=row["label"],
                  calibration=row["calibration"], **{"v1_"+k: row[k] for k in old.FLAGS},
                  **values, **v.sensitivity(y, mask, values), **v.regions(y, mask, cand),
                  ref_corr=corr, ref_valid=corr >= .90, candidate_area=float(cand.sum()/mask.sum())
                  if mask.any() else None,
                  ref_error=float((ref != mask).mean()) if corr >= .9 else None, io_s=io)
    result["elapsed_s"] = perf_counter()-t
    return result


def extract(workers: int) -> None:
    """Thu đặc trưng từng ảnh, chưa khớp mô hình hay chọn ngưỡng."""
    cv2.setNumThreads(1)
    start = perf_counter()
    OUT.mkdir(exist_ok=True, parents=True)
    data = inputs()
    rows = []
    memory = psutil.virtual_memory()
    with Peak() as peak, ThreadPoolExecutor(workers) as pool:
        for r in pool.map(_one, data.to_dict("records")):
            rows.append(r)
            if len(rows) % 400 == 0:
                print(len(rows), round(perf_counter()-start, 1), flush=True)
        df = pd.DataFrame(rows)
        written = perf_counter()
        table(df, "features.csv")
        write_seconds = perf_counter()-written
    dump(OUT/"extraction.json", dict(seconds=perf_counter()-start, workers=workers,
         peak_rss=peak.peak, start_rss=peak.start, total_ram=memory.total, free_ram=memory.available,
         images=len(df), write_seconds=write_seconds, median_image_seconds=df.elapsed_s.median(),
         mean_image_seconds=df.elapsed_s.mean(), input_seconds_sum=df.io_s.sum()))


def degrade(rgb: q.Image, kind: str, level: int, identifier: str, seed: int = SEED) -> q.Image:
    """Tạo một ảnh suy giảm, cùng trường ngẫu nhiên khi tăng cường độ."""
    q.check_image(rgb, rgb=True)
    if kind not in LEVELS or level not in (1, 2, 3):
        raise ValueError("Loại hoặc mức suy giảm không hợp lệ")
    val = LEVELS[kind][level-1]
    key = f"{seed}/{identifier}/{kind}".encode()
    rng = np.random.default_rng(int.from_bytes(sha256(key).digest()[:8], "big"))
    h, w = rgb.shape[:2]
    if kind == "gaussian_blur":
        return cv2.GaussianBlur(rgb, (0, 0), val)
    if kind in ("motion", "defocus"):
        if kind == "motion":
            kernel = np.ones((1, val), float)
        else:
            i, j = np.ogrid[-val:val+1, -val:val+1]
            kernel = (i*i+j*j <= val**2).astype(float)
        return cv2.filter2D(rgb, -1, kernel/kernel.sum())
    if kind == "salt_pepper":
        x = rgb.copy()
        u = rng.random((h,w))
        x[u < val/2] = 0
        x[u > 1-val/2] = 255
        return x
    if kind == "jpeg":
        ok, buffer = cv2.imencode(".jpg", rgb[:,:,::-1], [cv2.IMWRITE_JPEG_QUALITY,val])
        if not ok:
            raise RuntimeError("Không mã hóa được JPEG")
        return cv2.imdecode(buffer, cv2.IMREAD_COLOR)[:,:,::-1].copy()
    x = rgb.astype(float)
    if kind == "mixed":
        x = cv2.GaussianBlur(x, (0,0), val)*LEVELS["under"][level-1]
        x += rng.normal(0, LEVELS["gaussian_noise"][level-1], (h,w,1))
    elif kind == "gaussian_noise":
        x += rng.normal(0, val, (h,w,1))
    elif kind in ("under","over"):
        x *= val
    elif kind == "contrast":
        center = float(old.rgb_to_gray(rgb).mean())
        x = center + val*(x-center)
    elif kind == "uneven":
        x *= np.linspace(1-val, 1+val, w)[None,:,None]
    elif kind == "cast":
        x *= np.array([1+val, 1., 1-val])
    return np.floor(np.clip(x, 0, 255)+.5).astype("uint8")


def synth_ids(df: pd.DataFrame, calibration: bool, n: int = 64) -> list[str]:
    """Lấy mẫu cố định theo mã đã băm, không dùng nhãn hay đặc trưng."""
    return sorted(df.loc[df.calibration == calibration, "image_id"])[:n]


def _variants(row: dict) -> list[dict]:
    name, identifier = row["image"], row["image_id"]
    rgb = old.read_rgb(old.SOURCE/name)
    mask = v.load_mask(SECOND/name/"02_leaf_mask.png")
    result = []
    for kind in LEVELS:
        for level in (1,2,3):
            new = degrade(rgb, kind, level, identifier)
            f, _ = v.features(new, mask, detailed=False)
            result.append(dict(image_id=identifier, calibration=row["calibration"],
                               kind=kind, level=level, **f))
    return result


def synthetic(calibration: bool, workers: int) -> None:
    """Chỉ xử lý tập giữ riêng khi cấu hình đã khóa."""
    cv2.setNumThreads(1)
    start = perf_counter()
    df = inputs()
    ids = synth_ids(df, calibration)
    stage = "fit" if calibration else "hold"
    if not calibration:
        from .m01_quality_calibration import locked
        p = locked()
        if p["levels"] != LEVELS or p["seed"] != SEED:
            raise ValueError("Cấu hình suy giảm đã thay đổi")
        if set(p["fit_ids"]) & set(ids) or ids != p["hold_ids"]:
            raise ValueError("Rò rỉ hoặc thay đổi định danh")
    rows = []
    with Peak() as peak, ThreadPoolExecutor(workers) as pool:
        for batch in pool.map(_variants, df[df.image_id.isin(ids)].to_dict("records")):
            rows.extend(batch)
            if len(rows) % 576 == 0:
                print(stage, len(rows), round(perf_counter()-start, 1), flush=True)
        masks = pd.read_csv(OUT/"features.csv", usecols=["image_id","mask_delta","ref_error"])
        table(pd.DataFrame(rows).merge(masks, on="image_id", validate="many_to_one"),
              f"synthetic_{stage}.csv")
    dump(OUT/f"time_{stage}.json", dict(seconds=perf_counter()-start, peak_rss=peak.peak,
         variants=len(rows), seed=SEED, levels=LEVELS))


def main() -> None:
    """Chạy từng giai đoạn có thể kiểm tra độc lập."""
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["extract", "fit", "evaluate", "report", "benchmark"])
    parser.add_argument("--workers", type=int, choices=(1,2), default=2)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    if args.stage == "extract":
        extract(args.workers)
    elif args.stage == "fit":
        from .m01_quality_calibration import freeze
        synthetic(True, args.workers)
        freeze()
    elif args.stage == "evaluate":
        synthetic(False, args.workers)
    elif args.stage == "report":
        from .m01_v2_reports import report
        report()
    else:
        from .m01_v2_reports import benchmark
        benchmark()


if __name__ == "__main__":
    main()
