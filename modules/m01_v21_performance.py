"""Đo lặp cùng dãy ảnh, tách thời gian tính, truy cập tệp và bộ nhớ tiến trình."""
from __future__ import annotations

import csv
import json
import platform
from tempfile import TemporaryDirectory
from pathlib import Path
from time import perf_counter
from concurrent.futures import ThreadPoolExecutor

import cv2
import psutil
import numpy as np
import pandas as pd

from .m01_v21_data import OUT, prior, v1, v2, save, sources
from .m01_quality_v21 import assess_quality, MODES
from .m01_v21_features import Frame, noise, light, q
from .m01_v21_calibration import locked


def stats(times: list, stage: str, peak: prior.Peak) -> dict:
    """Độ trễ theo từng ảnh và thông lượng tuần tự, kể cả thao tác vào ra nếu có."""
    return dict(task=stage,n=len(times),median_ms=float(np.median(times)),
                p95_ms=float(np.percentile(times,95)),iqr_ms=float(np.ptp(np.percentile(times,[25,75]))),
                images_s=1000/np.mean(times),rss_mib=peak.peak/2**20,start_mib=peak.start/2**20)


def benchmark(n: int=12, repeats: int=3) -> None:
    """Không chạy đồng thời với các đợt đánh giá khác. Ngẫu nhiên hóa thứ tự mỗi lượt."""
    cv2.setNumThreads(1)
    p = locked()
    rows = sources().query("calibration").sort_values("image_id").head(n)
    def read(i: int) -> tuple:
        a = rows.iloc[i]
        return v1.read_rgb(v1.SOURCE/a.image),v2.load_mask(v2.SECOND/a.image/"02_leaf_mask.png")
    images = [read(i) for i in range(n)]
    def execute(i: int, mode: str, io: bool=False) -> dict:
        rgb,m = read(i) if io else images[i]
        result = assess_quality(rgb,m,mode,p,image_id=rows.iloc[i].image_id)
        if io:
            output(i,result)
        return result

    def sample(tasks: dict) -> pd.DataFrame:
        for task in tasks.values():
            task(0)
        times = {k:[] for k in tasks}
        rng = np.random.default_rng(45621)
        memory = {}
        for _ in range(repeats):
            for name in rng.permutation(list(tasks)):
                with prior.Peak() as peak:
                    for i in range(n):
                        start = perf_counter()
                        tasks[name](i)
                        times[name].append((perf_counter()-start)*1000)
                if name not in memory or memory[name].peak<peak.peak:
                    memory[name] = peak
        return pd.DataFrame([stats(t,k,memory[k]) for k,t in times.items()])

    with TemporaryDirectory(dir=OUT) as folder:
        def output(i: int, report: dict) -> None:
            with (Path(folder)/f"{i}.json").open("w",encoding="utf8") as f:
                json.dump(report,f,allow_nan=False,ensure_ascii=False)
        def write_csv(i: int) -> None:
            with (Path(folder)/"test.csv").open("w",encoding="utf8",newline="") as f:
                csv.writer(f).writerow(pre[i].d.values())
        tasks = {"v1":lambda i:v1.measure(v1.rgb_to_gray(images[i][0])),
                 "v2_features":lambda i:v2.features(*images[i]),
                 "v2_api":lambda i:v2.assess(images[i][0],p["previous"],images[i][1])}
        for mode in MODES:
            tasks[mode] = lambda i,k=mode:execute(i,k)
            tasks[mode+"_io"] = lambda i,k=mode:execute(i,k,True)
        table = sample(tasks)
        print(table.round(3).to_string(index=False),flush=True)
        save("benchmark.csv",table)
        pre = [Frame(*pair) for pair in images]
        example = execute(0,"adaptive")
        tests = dict(read_pair=read,grayscale=lambda i:v1.rgb_to_gray(images[i][0]),
            histogram=lambda i:v1.histogram(pre[i].y),gradient=lambda i:v1.gradients(pre[i].x),
            hsv=lambda i:cv2.cvtColor(pre[i].rgb,cv2.COLOR_RGB2HSV),
            lab=lambda i:cv2.cvtColor(pre[i].rgb,cv2.COLOR_RGB2LAB),
            sobel=lambda i:cv2.Sobel(pre[i].x,-1,1,0),
            laplacian=lambda i:cv2.Laplacian(pre[i].x,-1),
            median=lambda i:cv2.medianBlur(pre[i].y,3),
            median_numpy=lambda i:noise.local_stats(pre[i].y,3),
            gaussian=lambda i:cv2.GaussianBlur(pre[i].x,(5,5),.9),
            haar=lambda i:q.haar_noise(pre[i].x,pre[i].m),
            band=lambda i:noise.band(pre[i].y),
            local_entropy=lambda i:[q.entropy(b) for b in noise.blocks(pre[i].y,32)],
            mask=lambda i:q.support(images[i][1]),maps=lambda i:pre[i].maps(),
            impulse=lambda i:noise.impulse(pre[i].y,pre[i].valid),
            field=lambda i:light.field(pre[i].x,pre[i].m,20),
            regional=lambda i:light.spatial(pre[i].y,pre[i].m),
            json_write=lambda i:output(i,example),csv_write=write_csv)
        profile = sample(tests)
        save("profiling_results.csv",profile)
        batches = []
        for workers in (1,2):
            with prior.Peak() as mem,ThreadPoolExecutor(workers) as pool:
                for rep in range(repeats):
                    t = perf_counter()
                    list(pool.map(lambda i:execute(i,"adaptive",True),range(n)))
                    elapsed = perf_counter()-t
                    batches.append(dict(workers=workers,repeat=rep,images_s=n/elapsed,
                                        ms_per_image=elapsed*1000/n,rss_mib=mem.peak/2**20))
        save("workers.csv",pd.DataFrame(batches))
    save("memory_usage.csv",pd.concat([table,profile])[["task","start_mib","rss_mib"]])
    save("machine.json",dict(python=platform.python_version(),numpy=np.__version__,
        opencv=cv2.__version__,pandas=pd.__version__,ram=psutil.virtual_memory().total,
        physical=psutil.cpu_count(logical=False),logical=psutil.cpu_count(),ids=rows.image_id.tolist(),
        repeats=repeats,opencv_threads=cv2.getNumThreads()))


if __name__=="__main__":
    benchmark()
