"""Chạy M2 từ thư mục gốc bằng python -m modules.m02_experiment."""

from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
import pandas as pd
from PIL import Image

from . import m01_quality as m
from . import m02_point_piecewise as p

OUT = m.ROOT / "outputs/m02"
SEG = m.SOURCE.parent / "segmented"
LEAVES = {"rgb5": ("rgb", 5), "rgb10": ("rgb", 10), "rgb15": ("rgb", 15),
          "hsv30": ("hsv", 30), "hsv50": ("hsv", 50), "otsu": ("otsu", 0)}
TABLES = {g: p.make_lut(p.gamma_correct, g) for g in p.GAMMAS}
LEVELS = np.arange(256) / 255.
cv2.setNumThreads(1)


def inputs() -> tuple[pd.DataFrame, dict]:
    """Đọc danh sách và ngưỡng đã khóa của M1, không ghi vào M1."""
    df = pd.read_csv(m.OUTPUT / "quality.csv", converters={k: float for k in m.METRICS})
    run = json.loads((m.OUTPUT / "run.json").read_text())
    names = {f.relative_to(m.SOURCE).as_posix() for f in m.image_paths()}
    if len(df) != run["images"] or not df.image.is_unique or set(df.image) != names:
        raise ValueError("Danh sách M1 không khớp tập ảnh màu")
    return df, run["thresholds"]


def read_pair(name: str) -> tuple[p.Image, p.Image]:
    """Nạp RGB và ảnh xám theo cùng định danh đã kiểm tra."""
    rgb = m.read_rgb(m.SOURCE / name)
    gray = np.load(m.OUTPUT / name / "01_gray.npy", allow_pickle=False)
    if not np.array_equal(m.rgb_to_gray(rgb), gray):
        raise ValueError(f"Ảnh nguồn không khớp M1 {name}")
    return rgb, gray


def reference(name: str, gray: p.Image) -> tuple[p.Mask, float]:
    """Ghép theo nhãn, tên và hình học. Kiểm tra tương quan bên trong lá."""
    original = Path(name)
    ref = SEG / original.parent / (original.stem + "_final_masked.jpg")
    y = m.rgb_to_gray(m.read_rgb(ref))
    if y.shape != gray.shape:
        raise ValueError(f"Sai kích thước tham khảo {name}")
    # Giảm nhiễu nén JPEG quanh nền đen trước khi kiểm tra tương ứng.
    mask = cv2.medianBlur(y, 3) > 20
    inside = cv2.erode(mask.astype("uint8"), np.ones((7, 7), np.uint8)).astype(bool)
    if inside.sum() < 2:
        return mask, 0.
    x, z = gray[inside].astype(float), y[inside].astype(float)
    x -= x.mean()
    z -= z.mean()
    denom = np.sqrt((x*x).sum() * (z*z).sum())
    return mask, float((x*z).sum()/denom) if denom else 0.


def _calibration_row(row: dict) -> tuple:
    rgb, y = read_pair(row["image"])
    ref, corr = reference(row["image"], y)
    errors = {k: float((p.leaf_mask(rgb, *args) != ref).mean())
              for k, args in LEAVES.items()} if corr >= .9 else {}
    hist = m.histogram(y)
    means = {g: float((hist * table).sum() / (255 * y.size)) for g, table in TABLES.items()}
    return errors, hist, means, corr


def calibrate(frame: pd.DataFrame, limits: dict, pool: ProcessPoolExecutor) -> dict:
    """Khóa lựa chọn từ tập hiệu chuẩn. Không đọc dữ liệu giữ riêng."""
    if frame.empty or not frame.calibration.all():
        raise ValueError("Chỉ dùng tập hiệu chuẩn")
    data = list(pool.map(_calibration_row, frame.to_dict("records"), chunksize=12))
    errors, hist, means, corr = zip(*data)
    mismatch = pd.DataFrame(errors).mean().to_dict()
    leaf = min(mismatch, key=mismatch.get)
    target = float(frame.loc[~frame[list(m.FLAGS)].any(axis=1), "mean"].median())
    estimates = pd.DataFrame(means, index=frame.index)
    scores, choice = {}, {}
    for flag in ("dark", "bright"):
        allowed = [g for g in p.GAMMAS if (g <= 1 if flag == "dark" else g >= 1)]
        cohort = estimates.loc[frame[flag], allowed]
        scores[flag] = (cohort - target).abs().median().to_dict()
        choice[flag] = min(allowed, key=scores[flag].get)
    cdf = np.sum(hist, axis=0).cumsum()
    bounds = np.searchsorted(cdf, cdf[-1] * np.array([.05, .15, .25, .35])).tolist()
    return dict(thresholds=limits, target=target, gamma=choice, gamma_error=scores,
                leaf=leaf, leaf_params=LEAVES[leaf], leaf_error=mismatch,
                verified=sum(c >= .9 for c in corr), calibration=len(frame),
                bounds=bounds, kernel=5, hue=[0, 25], sat=35, value=30, candidate_kernel=3)


def save_json(path: Path, obj: dict) -> None:
    """Ghi số hữu hạn và dùng null cho diện tích không xác định."""
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False),
                    encoding="utf8")


def quality(a: p.Image, leaf: p.Mask, limits: dict) -> dict:
    """Cùng định nghĩa với M1. Trong lá chỉ lấy sai phân có cả hai đầu trong lá."""
    p.check_image(a)
    if leaf.dtype != bool or leaf.shape != a.shape:
        raise ValueError("Mặt nạ lá không hợp lệ")
    h = m.histogram(a)
    hist_leaf = np.bincount(a[leaf], minlength=256)
    x, y = m.gradients(a / 255.)
    g = np.hypot(x, y).mean()
    x[:-1] *= leaf[1:]
    y[:, :-1] *= leaf[:, 1:]
    gl = np.hypot(x, y)[leaf].mean() if leaf.any() else None

    def values(counts: np.ndarray, sharp: float | None) -> dict:
        if not counts.sum():
            return dict.fromkeys(m.METRICS)
        freq = counts / counts.sum()
        mu = float((freq * LEVELS).sum())
        nz = freq[freq > 0]
        return dict(mean=mu, variance=float((freq * (LEVELS-mu)**2).sum()),
                    entropy=float(-(nz * np.log2(nz)).sum()), sharpness=float(sharp))

    whole = values(h, g)
    inside = values(hist_leaf, gl)
    return {**whole, **{"leaf_"+k: v for k, v in inside.items()},
            **m.diagnose(whole, limits), "black_pct": float(100*h[0]/a.size),
            "white_pct": float(100*h[255]/a.size), "levels": int((h > 0).sum())}


def select_gamma(qa: dict, variants: dict[float, dict], params: dict) -> float:
    """Chỉ can thiệp phơi sáng nếu gần đích hơn và không tạo loại cờ mới."""
    group = "dark" if qa["dark"] else "bright" if qa["bright"] else None
    if not group:
        return 1.
    gamma = params["gamma"][group]
    new = variants[gamma]
    target = params["target"]
    if abs(new["mean"]-target) >= abs(qa["mean"]-target):
        return 1.
    if any(new[k] and not qa[k] for k in m.FLAGS):
        return 1.
    return gamma


def _process(job: tuple) -> tuple:
    row, params, representative = job
    name = row["image"]
    qa = json.loads((m.OUTPUT / name / "qa_baseline.json").read_text(encoding="utf8"))
    limits = params["thresholds"]
    if qa["thresholds"] != limits or any(qa[k] != v for k, v in row.items()):
        raise ValueError(f"Sai mốc M1 {name}")
    rgb, y = read_pair(name)
    directory = OUT / name
    directory.mkdir(exist_ok=True, parents=True)
    leaf = p.leaf_mask(rgb, *params["leaf_params"], size=params["kernel"])
    candidate = p.candidate_mask(rgb, leaf, tuple(params["hue"]), params["sat"],
                                 params["value"], params["candidate_kernel"])
    ref, corr = reference(name, y)
    valid = corr >= .9
    counts = {}
    methods = []

    def record(key: str, a: p.Image, **extra: float) -> dict:
        info = dict(image=name, label=row["label"], calibration=row["calibration"],
                    method=key, **quality(a, leaf, limits), **extra)
        methods.append(info)
        if representative:
            Image.fromarray(a).save(directory / (key + ".png"))
        return info

    base = record("original", y)
    if any(abs(base[k] - qa[k]) > 1e-12 for k in m.METRICS):
        raise ValueError(f"Lệch công thức M1 {name}")
    # Giữ đúng số thực tại các điểm bằng ngưỡng của M1.
    for k in (*m.METRICS, *m.FLAGS):
        base[k] = qa[k]
    record("negative", p.negative(y))
    record("log", p.logarithm(y))
    for method, low, high in (("minmax", 0, 100), ("p2_p98", 2, 98)):
        lo, hi = p.endpoints(y, low, high)
        table = p.make_lut(p.stretch, lo, hi)
        record(method, cv2.LUT(y, table), lo=lo, hi=hi,
               clip_low_pct=float(100*(y < lo).mean()) if lo < hi else 0.,
               clip_high_pct=float(100*(y > hi).mean()) if lo < hi else 0.)
    variants = {}
    for gamma, table in TABLES.items():
        if gamma == 1:
            variants[gamma] = dict(base, method="gamma_1", gamma=1.)
            methods.append(variants[gamma])
            if representative:
                Image.fromarray(y).save(directory / "gamma_1.png")
        else:
            variants[gamma] = record(f"gamma_{gamma:g}", cv2.LUT(y, table), gamma=gamma)
    gamma = select_gamma(qa, variants, params)
    photo = cv2.LUT(y, TABLES[gamma])
    selected = dict(variants[gamma], method="selected")
    if gamma == 1:
        selected.update(base, method="selected", gamma=1.)
    methods.append(selected)
    adjusted = p.rgb_gamma(rgb, gamma)
    record("rgb_y", m.rgb_to_gray(adjusted), gamma=gamma)
    if representative:
        Image.fromarray(adjusted).save(directory / "rgb_corrected.png")
    bounds = params["bounds"]
    for i, (a, b) in enumerate(zip(bounds, bounds[1:])):
        mask = p.slicing(photo, a, b)
        counts[f"band{i}_pct"] = float((mask > 0).mean()*100)
        record(f"band{i}_type1", mask, lo=a, hi=b)
        record(f"band{i}_type2", p.slicing(photo, a, b, 2), lo=a, hi=b)
        if i == 0:
            roi = mask
    stats = dict(image=name, label=row["label"], calibration=row["calibration"],
                 gamma=gamma, roi_pixels=int(np.count_nonzero(roi)),
                 roi_pct=counts["band0_pct"], leaf_pixels=int(leaf.sum()),
                 leaf_pct=float(100*leaf.mean()), candidate_pixels=int(candidate.sum()),
                 severity_pct=p.severity(leaf, candidate), **counts,
                 outside_leaf_pct=100*float(((roi > 0) & ~leaf).sum()) / max(1, np.count_nonzero(roi)),
                 ref_corr=corr, ref_valid=valid,
                 leaf_disagreement_pct=float(100*(leaf != ref).mean()) if valid else None)
    np.save(directory / "02_photo.npy", photo, allow_pickle=False)
    for key, img in (("roi_mask", roi), ("leaf_mask", leaf.astype("uint8")*255),
                     ("disease_candidate_mask", candidate.astype("uint8")*255),
                     ("overlay", p.overlay(rgb, leaf, candidate))):
        Image.fromarray(img).save(directory / f"02_{key}.png")
    save_json(directory / "02_metrics.json", dict(
        **stats, before=base, after=selected, thresholds=limits,
        roi_bounds=bounds[:2], leaf_params=params["leaf_params"], kernel=params["kernel"],
        hue=params["hue"], sat=params["sat"], value=params["value"],
        candidate_kernel=params["candidate_kernel"], rgb_channel="YCrCb.Y",
        estimate_only=True))
    return methods, stats


def examples(df: pd.DataFrame) -> list[str]:
    """Ba nhãn, hai cực phơi sáng và ảnh vừa mờ vừa ít tương phản."""
    candidates = df[df.low_contrast & df.blur]
    return [df.loc[df["mean"].idxmin(), "image"], df.loc[df["mean"].idxmax(), "image"],
            candidates.loc[candidates.sharpness.idxmin(), "image"],
            df.loc[df.image.str.contains("52dd2fdd-"), "image"].iloc[0],
            df.loc[df.image.str.contains("569206bf-"), "image"].iloc[0]]


def benchmark(images: list[p.Image], repeats: int = 9) -> pd.DataFrame:
    """Đo theo lô, bỏ lượt khởi động. Tách chi phí tìm phân vị chung."""
    if repeats < 3 or not images:
        raise ValueError("Cần ảnh mẫu và ít nhất ba lần đo")
    bounds = [p.endpoints(y) for y in images]
    result = []
    for key, fn, args in [
        ("negative", p.negative, ()), ("log", p.logarithm, ()),
        ("gamma", p.gamma_correct, (.7,)), ("stretch", p.stretch, ()),
        ("type1", p.slicing, (33, 78, 1)), ("type2", p.slicing, (33, 78, 2))
    ]:
        batch = [(y, b if key == "stretch" else args) for y, b in zip(images, bounds)]
        tables = [p.make_lut(fn, *a) for _, a in batch]
        for (y, a), t in zip(batch, tables):
            expected = fn(y, *a)
            if not (np.array_equal(expected, p.apply_lut(y, t))
                    and np.array_equal(expected, cv2.LUT(y, t))):
                raise ValueError(f"Bảng tra không khớp {key}")
        actions = {
            "direct": lambda: [fn(y, *a) for y, a in batch],
            "build": lambda: [p.make_lut(fn, *a) for _, a in batch],
            "numpy": lambda: [p.apply_lut(y, t) for y, t in zip(images, tables)],
            "opencv": lambda: [cv2.LUT(y, t) for y, t in zip(images, tables)],
            "total": lambda: [cv2.LUT(y, p.make_lut(fn, *a)) for y, a in batch],
        }
        if key == "stretch":
            actions["percentiles"] = lambda: [p.endpoints(y) for y in images]
        times = {k: [] for k in actions}
        for repeat in range(repeats+1):
            for k in np.roll(list(actions), repeat):
                start = perf_counter()
                actions[k]()
                if repeat:
                    times[k].append((perf_counter()-start)*1e6/len(images))
        row = dict(method=key, repeats=repeats, images=len(images))
        for k, t in times.items():
            row[k+"_us"] = np.median(t)
            row[k+"_iqr"] = np.percentile(t, 75) - np.percentile(t, 25)
        for k in ("opencv", "numpy", "total"):
            row["speedup_"+k] = row["direct_us"] / row[k+"_us"]
        result.append(row)
    return pd.DataFrame(result)


def run(workers: int = 4) -> dict:
    """Hiệu chuẩn một lần rồi đánh giá cả hai tập với cùng bộ tham số."""
    start = perf_counter()
    OUT.mkdir(parents=True, exist_ok=True)
    frame, limits = inputs()
    reps = examples(frame)
    calibration = frame[frame.calibration]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        params = calibrate(calibration, limits, pool)
        save_json(OUT / "parameters.json", params)
        fit_time = perf_counter()-start
        print("Đã khóa tham số", params["gamma"], params["leaf"], flush=True)
        jobs = [(row, params, row["image"] in reps) for row in frame.to_dict("records")]
        rows, stats = [], []
        for i, (batch, roi) in enumerate(pool.map(_process, jobs, chunksize=8), 1):
            rows.extend(batch)
            stats.append(roi)
            if i % 400 == 0:
                print(i, flush=True)
    quality_table = pd.DataFrame(rows)
    rois = pd.DataFrame(stats)
    gamma = quality_table[quality_table.method.str.startswith("gamma_")]
    quality_table.to_csv(OUT / "quality_comparison.csv", index=False)
    rois.to_csv(OUT / "roi_statistics.csv", index=False)
    gamma.to_csv(OUT / "gamma_experiments.csv", index=False)
    processing_time = perf_counter()-start-fit_time
    subset = calibration.sample(n=64, random_state=456).image
    bench = benchmark([np.load(m.OUTPUT / name / "01_gray.npy") for name in subset])
    bench.to_csv(OUT / "lut_benchmark.csv", index=False)
    report = dict(images=len(frame), params=params, examples=reps, workers=workers,
                  comparisons=len(quality_table), experiments=len(gamma),
                  fit_seconds=fit_time, processing_seconds=processing_time,
                  benchmark_seconds=perf_counter()-start-fit_time-processing_time,
                  seconds=perf_counter()-start)
    save_json(OUT / "run.json", report)
    return report


if __name__ == "__main__":
    print(run())
