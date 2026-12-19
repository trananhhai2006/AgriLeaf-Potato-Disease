"""Biến thể đối chứng và bảng đầu vào có cùng định danh với lần đo gốc."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from threading import Event, Thread
from time import perf_counter
from PIL import Image, ImageDraw

import cv2
import numpy as np
import pandas as pd
import psutil

from modules import m01_quality as old
from modules.m01_quality import (
    image_paths, read_rgb, rgb_to_gray, measure, histogram, METRICS, FLAGS,
    split_calibration, thresholds, diagnose,
)
from modules.m01_core import advanced_metrics as q

OUT = old.ROOT / "outputs/research/m01/replay/baseline"
SEED = 45601
LEVELS = {"gaussian_blur": [.6, 1.3, 2.5], "motion": [3, 7, 13], "defocus": [1, 3, 5],
          "gaussian_noise": [4, 12, 25], "salt_pepper": [.005, .025, .07],
          "under": [.85, .6, .35], "over": [1.15, 1.5, 2.], "contrast": [.8, .55, .3],
          "uneven": [.2, .5, .8], "jpeg": [75, 35, 10], "cast": [.08, .2, .4],
          "mixed": [.6, 1.3, 2.5]}


def dump(path: Path, obj: dict) -> None:
    """Chỉ ghi trong thư mục tái lập. Chặn NaN, Infinity hoặc đường dẫn không hợp lệ."""
    if not path.resolve().is_relative_to(OUT.resolve()):
        raise ValueError("Đích phải nằm trong thư mục tái lập")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2),
                    encoding="utf8")


def table(df: pd.DataFrame, name: str) -> None:
    """Xuất CSV có ký hiệu NA tường minh."""
    if Path(name).name != name or not name.endswith(".csv"):
        raise ValueError("Yêu cầu tên bảng CSV")
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT/name, index=False, na_rep="NA", encoding="utf-8-sig")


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


def save_histogram(gray: np.ndarray, path: Path) -> None:
    """Một cột cho mỗi mức xám, trục dọc hiển thị số điểm ảnh."""
    counts = histogram(gray)
    peak = int(counts.max())
    canvas = Image.new("RGB", (588, 288), "white")
    draw = ImageDraw.Draw(canvas)
    for tick in [0, peak // 2, peak]:
        y = 248 - round(tick / peak * 224)
        draw.line((48, y, 560, y), fill="#ccd6d8")
        draw.text((43, y), str(tick), fill="#203640", anchor="rm")
    for k, count in enumerate(counts):
        if count:
            h = max(1, round(count / peak * 224))
            draw.line((49 + 2*k, 248, 49 + 2*k, 248-h), fill="#087669", width=2)
    for k in [0, 64, 128, 192, 255]:
        draw.text((49 + 2*k, 258), str(k), fill="#203640", anchor="mt")
    draw.text((8, 2), "n(k)", fill="#203640")
    draw.text((575, 258), "k", fill="#203640")
    canvas.save(path)


def run(source: Path, output: Path) -> dict:
    """Ghi kết quả theo đường dẫn tương đối, giữ cả nhãn và đuôi tệp."""
    if output.exists() and any(p.name != "assessment" for p in output.iterdir()):
        raise FileExistsError("Cần thư mục trống để tạo đầu vào tương thích M2")
    start = perf_counter()
    rows = []
    for path in image_paths(source):
        name = path.relative_to(source).as_posix()
        gray = rgb_to_gray(read_rgb(path))
        metrics = measure(gray)
        directory = output / name
        directory.mkdir(parents=True, exist_ok=True)
        np.save(directory / "01_gray.npy", gray, allow_pickle=False)
        save_histogram(gray, directory / "histogram.png")
        rows.append(dict(image=name, label=path.parent.name, **metrics))

    frame = pd.DataFrame(rows)
    frame["calibration"] = split_calibration(frame)
    limits = thresholds(frame[frame.calibration])
    flags = diagnose(frame, limits)
    frame = frame.assign(**flags)
    for row in frame.to_dict("records"):
        row["diagnosis"] = [label for key, label in FLAGS.items() if row[key]]
        row["thresholds"] = limits
        row["scale"] = "I = gray / 255; entropy = bit"
        path = output / row["image"] / "qa_baseline.json"
        path.write_text(json.dumps(row, ensure_ascii=False, indent=2, allow_nan=False),
                        encoding="utf-8")
    frame.to_csv(output / "quality.csv", index=False, encoding="utf-8-sig")
    frame[METRICS].describe(percentiles=[.05, .25, .5, .75, .95]).T.to_csv(
        output / "statistics.csv", encoding="utf-8-sig")
    report = dict(images=len(frame), calibration=int(frame.calibration.sum()),
                  thresholds=limits, flags={k: int(frame[k].sum()) for k in FLAGS},
                  flagged=int(frame[list(FLAGS)].any(axis=1).sum()),
                  seconds=round(perf_counter()-start, 3))
    (output / "run.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(run(old.SOURCE, old.OUTPUT))
