"""M1 – đo chất lượng toàn khung hình theo phiếu thực hành CSE456, bài 1.1."""

import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/raw/color"
OUTPUT = ROOT / "outputs/m01"
METRICS = ["mean", "variance", "entropy", "sharpness"]
FLAGS = {
    "dark": "Quá tối",
    "bright": "Quá sáng",
    "low_contrast": "Tương phản kém",
    "low_entropy": "Ít thông tin",
    "blur": "Nghi mờ",
}


def image_paths(source=SOURCE):
    paths = sorted(p for p in source.glob("*/*") if p.suffix.lower() in {".jpg", ".jpeg"})
    if not paths:
        raise FileNotFoundError(f"Không tìm thấy ảnh JPEG trong {source}")
    return paths


def read_rgb(path):
    with Image.open(path) as image:
        return np.array(image.convert("RGB"))


def rgb_to_gray(rgb):
    """Độ chói xấp xỉ từ RGB 8 bit, làm tròn nửa lên bằng số nguyên."""
    if rgb.dtype != np.uint8 or rgb.ndim != 3 or rgb.shape[-1] != 3 or not rgb.size:
        raise ValueError("Cần ảnh RGB 8 bit, kích thước M × N × 3, không rỗng")
    r, g, b = rgb.astype(np.int32).transpose(2, 0, 1)
    return ((299 * r + 587 * g + 114 * b + 500) // 1000).astype(np.uint8)


def histogram(gray):
    if gray.dtype != np.uint8 or gray.ndim != 2 or not gray.size:
        raise ValueError("Cần ma trận xám 8 bit không rỗng")
    return np.bincount(gray.ravel(), minlength=256)


def gradients(intensity):
    """Sai phân tiến theo hàng, cột. Giữ 0 ở biên theo từng hướng."""
    gx = np.zeros_like(intensity, dtype=np.float64)
    gy = np.zeros_like(gx)
    np.subtract(intensity[1:], intensity[:-1], out=gx[:-1], dtype=np.float64)
    np.subtract(intensity[:, 1:], intensity[:, :-1], out=gy[:, :-1], dtype=np.float64)
    return gx, gy


def measure(gray):
    """Trung bình, phương sai tổng thể, entropy (bit) và độ sắc nét G."""
    counts = histogram(gray)
    p = counts[counts > 0] / gray.size
    intensity = gray.astype(np.float64) / 255
    mu = intensity.sum() / gray.size
    variance = (intensity ** 2).sum() / gray.size - mu ** 2
    gx, gy = gradients(intensity)
    g = np.sqrt(gx ** 2 + gy ** 2).sum() / gray.size
    return dict(mean=float(mu), variance=float(max(0, variance)),
                entropy=float(-np.sum(p * np.log2(p))), sharpness=float(g))


def split_calibration(frame):
    """Chọn 80% từng nhãn theo thứ tự băm đường dẫn, độc lập với chỉ số."""
    selected = pd.Series(False, index=frame.index)
    for _, group in frame.groupby("label"):
        order = group["image"].map(lambda s: hashlib.sha256(s.encode()).hexdigest())
        selected.loc[order.sort_values().index[:int(0.8 * len(group))]] = True
    return selected


def thresholds(calibration, tail=0.05):
    """Giới hạn ngân sách rà soát từng phía trên tập hiệu chuẩn."""
    if calibration.empty or not 0 < tail < 0.5:
        raise ValueError("Cần tập hiệu chuẩn và tỷ lệ đuôi trong (0, 0.5)")
    q = calibration[METRICS].quantile(tail)
    return dict(dark=float(q["mean"]), bright=float(calibration["mean"].quantile(1-tail)),
                low_contrast=float(q["variance"]), low_entropy=float(q["entropy"]),
                blur=float(q["sharpness"]))


def diagnose(metrics, limits):
    """Cho phép nhiều cảnh báo đồng thời. Bằng ngưỡng thì không cảnh báo."""
    return {
        "dark": metrics["mean"] < limits["dark"],
        "bright": metrics["mean"] > limits["bright"],
        "low_contrast": metrics["variance"] < limits["low_contrast"],
        "low_entropy": metrics["entropy"] < limits["low_entropy"],
        "blur": metrics["sharpness"] < limits["blur"],
    }


def save_histogram(gray, path):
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


def run(source=SOURCE, output=OUTPUT):
    """Ghi kết quả theo đường dẫn tương đối, giữ cả nhãn và đuôi tệp."""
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
    print(json.dumps(run(), indent=2))
