"""So sánh hai tiến trình tách biệt, cùng mã ảnh, thứ tự và số lần gọi."""
from __future__ import annotations

import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

import cv2
import numpy as np
from PIL import Image
import psutil


def sample(root: Path, destination: Path, version: str) -> None:
    """Đọc cặp ảnh, đo API rồi ghi kết quả tạm. Loại thời gian khỏi đối chiếu."""
    if version == "before":
        from modules.m01_quality_v21 import portable, assess_quality, MODES
    else:
        from modules.m01_quality import assess_quality, MODES
        from modules.m01_core.config import portable
    cv2.setNumThreads(1)
    config = portable()
    data = root / "outputs/research/m01/v21"
    ids = json.loads((data / "machine.json").read_text())["ids"]
    with (data / "quality_metrics.csv").open(encoding="utf-8-sig") as f:
        names = {r["image_id"]: r["image"] for r in csv.DictReader(f)}

    def read(uid: str) -> tuple:
        with Image.open(root / "data/raw/color" / names[uid]) as im:
            rgb = np.array(im.convert("RGB"))
        with Image.open(root / "outputs/research/m02/v1" / names[uid] / "02_leaf_mask.png") as im:
            mask = np.array(im) == 255
        return rgb, mask

    jobs = [(uid, mode) for uid in ids for mode in MODES]
    samples = {mode: [] for mode in MODES}
    checks = {}
    rng = np.random.default_rng(231)
    for mode in MODES:
        assess_quality(*read(ids[0]), mode, config)
    for _ in range(4):
        rng.shuffle(jobs)
        for uid, mode in jobs:
            start = perf_counter()
            rgb, mask = read(uid)
            loaded = perf_counter()
            result = assess_quality(rgb, mask, mode, config, image_id=uid)
            computed = perf_counter()
            result.pop("processing_time_ms")
            raw = json.dumps(result, allow_nan=False, sort_keys=True).encode()
            (destination / "sample.json").write_bytes(raw)
            end = perf_counter()
            key = uid + "_" + mode
            digest = sha256(raw).hexdigest()
            if checks.setdefault(key, digest) != digest:
                raise ValueError("Kết quả không ổn định " + key)
            samples[mode].append([loaded-start, computed-loaded, end-computed, end-start])
    results = {}
    mem = psutil.Process().memory_info()
    for mode, times in samples.items():
        ms = 1000 * np.array(times)
        results[mode] = dict(n=len(ms), read_ms=np.median(ms[:, 0]), median_ms=np.median(ms[:, 1]),
                             p95_ms=np.percentile(ms[:, 1], 95), write_ms=np.median(ms[:, 2]),
                             total_ms=np.median(ms[:, 3]), throughput=1000/ms[:, 3].mean(),
                             peak_mib=getattr(mem, "peak_wset", mem.rss)/2**20)
    (destination / (version + ".json")).write_text(json.dumps([results, checks]), encoding="utf8")


def benchmark() -> None:
    """Khôi phục tạm đúng tag trước hợp nhất. Mỗi bên dùng một tiến trình mới."""
    from .reproduce import ROOT, restore
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        restore(tmp / "original")
        reports = {}
        for version, base in (("before", tmp / "original"), ("after", ROOT)):
            env = dict(os.environ, PYTHONPATH=str(base), OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
            subprocess.run([sys.executable, str(Path(__file__).resolve()), str(ROOT), folder, version],
                           check=True, env=env, cwd=base)
            reports[version] = json.loads((tmp / (version + ".json")).read_text())
        if reports["before"][1] != reports["after"][1]:
            raise ValueError("Khác báo cáo trước và sau hợp nhất")
        result = {k: v[0] for k, v in reports.items()}
        result["matching"] = len(reports["after"][1])
        target = ROOT / "outputs/m01/assessment"
        target.mkdir(parents=True, exist_ok=True)
        (target / "benchmark.json").write_text(json.dumps(result, indent=2), encoding="utf8")
        print(result)


if __name__ == "__main__":
    if __package__:
        benchmark()
    else:
        sample(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
