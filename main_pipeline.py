"""AgriLeaf classroom pipeline. A separate grayscale experiment, never edits research locks."""

import argparse
import csv
import io
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np

from modules.controls import FAMILIES, Options
from modules.demo import frequency, locate, spatial
from modules.m01_core.basic_metrics import (
    diagnose,
    histogram,
    measure,
    read_rgb,
    rgb_to_gray,
)
from modules.m02_core import point_operations as op
from modules.m02_point_piecewise import process_image
from modules.m03_core.config import locked
from modules.m03_core.histogram import equal_lut, match_lut
from modules.m03_core.local import tiled
from modules.m06_edge_sharpen import compare
from modules.m07_compression import encode_archive

ROOT = Path(__file__).resolve().parent


def write_json(path, obj):
    path.write_text(
        json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False, default=lambda v: v.item()),
        encoding="utf8",
    )


def verify(path, planes):
    raw = subprocess.check_output(
        [sys.executable, "-E", "-s", "-B", "-m", "modules.archive", str(path.resolve())], cwd=ROOT
    )
    stream = io.BytesIO(raw)
    for expected in planes:
        a = np.load(stream, allow_pickle=False)
        if (
            a.shape != expected.shape
            or a.dtype != expected.dtype
            or not np.array_equal(a, expected)
        ):
            raise ValueError("archive round trip failed")
    if stream.read():
        raise ValueError("unexpected bytes")


def normalize_photo(photo: np.ndarray, out: Path, save, report: dict) -> np.ndarray:
    """Match a real reference if available, then compare AHE with CLAHE."""
    gold = ROOT / "data/golden_ref.png"
    counts = histogram(photo)
    if (
        gold.exists()
        and sha256(gold.read_bytes()).hexdigest()
        != "d4519ad70efc78a92a76c3cbfba5e0286df7e0d3afb34665611f450b2df7d205"
    ):
        raise ValueError("golden reference differs from documented V1")
    ref = histogram(rgb_to_gray(read_rgb(gold))) if gold.exists() else counts
    save("03_equalized", equal_lut(counts)[photo])
    lut = match_lut(counts, ref)
    matched = lut[photo] if gold.exists() and np.ptp(photo) else photo.copy()
    save("03_matched", matched)
    np.savetxt(
        out / "03_cdf.csv",
        np.column_stack((counts.cumsum() / counts.sum(), ref.cumsum() / ref.sum(), lut)),
        delimiter=",",
        header="input,reference,lut",
        comments="",
    )
    local = tiled(matched, 8, None)
    save("03_local", local)
    clahe = tiled(matched, 8, 2.0, optimized=True)
    report["M3"] = {
        "reference": sha256(gold.read_bytes()).hexdigest() if gold.exists() else "missing_identity",
        "constant_bypass": not bool(np.ptp(photo)),
        "matched": measure(matched),
        "local": measure(local),
        "clahe": measure(clahe),
    }
    return matched if not np.ptp(photo) else clahe


def run(args: Options, timings: dict | None = None) -> dict:
    """Process a fresh image. Optional wall times include per-stage artifact I/O."""
    start = last = perf_counter()

    def mark(step):
        nonlocal last
        now = perf_counter()
        if timings is not None:
            timings[step] = (now - last) * 1000
        last = now

    cv2.setNumThreads(1)
    rgb = read_rgb(args.input)
    if min(rgb.shape[:2]) < 8:
        raise ValueError("minimum image size 8x8")
    out = args.output
    if out.exists() and any(out.iterdir()):
        raise ValueError("use an empty output directory")
    out.mkdir(parents=True, exist_ok=True)

    png_sizes = {}

    def save(name, a):
        data = cv2.imencode(".png", a)[1].tobytes()
        png_sizes[name] = (out / (name + ".png")).write_bytes(data)
        return data

    rows = []

    def stage(name, y):
        np.save(out / (name + ".npy"), y)
        save(name, y)
        metrics = measure(y)
        rows.append(dict(stage=name, sha256=sha256(y.tobytes()).hexdigest(), **metrics))
        return metrics

    y = rgb_to_gray(rgb)
    qa = stage("01_gray", y)
    limits = locked()["legacy"]
    flags = diagnose(qa, limits)
    write_json(
        out / "qa_baseline.json",
        {
            "metrics": qa,
            "limits": limits,
            "flags": flags,
            "scale": "uint8; mean, population variance and forward G on [0,1]; entropy bits",
            "source": "configs/m03_histogram.json legacy",
        },
    )
    mark("M1")
    gamma = (
        args.gamma
        if args.gamma is not None
        else (0.8 if flags["dark"] else 1.2 if flags["bright"] else 1.0)
    )
    parameters = {k: v for k, v in vars(args).items() if k not in ("input", "output")}
    parameters["gamma"] = gamma
    report = {"input_sha256": sha256(args.input.read_bytes()).hexdigest(), "parameters": parameters}
    masks = process_image(rgb)
    save("02_negative", op.negative(y))
    save("02_log", op.logarithm(y))
    save("02_stretch", op.apply_lut(y, op.make_lut(op.stretch, *op.endpoints(y))))
    photo = op.apply_lut(y, op.make_lut(op.gamma_correct, gamma))
    stage("02_photo", photo)
    roi = op.slicing(photo, args.low, args.high)
    save("02_roi_mask", roi)
    save("02_slice2", op.slicing(photo, args.low, args.high, 2))
    save("02_candidate", masks["lesion_mask"].astype("uint8") * 255)
    report["roi_pct"] = float(np.mean(roi > 0) * 100)
    overlay = rgb.copy()
    overlay[roi > 0] = (0.55 * rgb[roi > 0] + 0.45 * np.array([255, 160, 0])).astype("uint8")
    save("02_overlay", overlay[:, :, ::-1])
    save("02_leaf", masks["leaf_mask"].astype("uint8") * 255)
    mark("M2")
    norm = normalize_photo(photo, out, save, report)
    stage("03_norm_local", norm)
    mark("M3")
    location = locate(norm)
    report["location"] = location
    vis = cv2.cvtColor(norm, cv2.COLOR_GRAY2BGR)

    def draw_box(box, color, thickness):
        x, y = box["x"], box["y"]
        end = (x + box["width"] - 1, y + box["height"] - 1)
        cv2.rectangle(vis, (x, y), end, color, thickness)

    if candidate := location.get("candidate"):
        draw_box(candidate, (0, 220, 255), 1)
    for match in location["matches"]:
        draw_box(match, (0, 210, 70), 2)
    save("04_location", vis)
    clean, report["M4"] = spatial(norm, args.kernel, args.seed, save, args.sigma)
    stage("04_spatial_clean", clean)
    mark("M4")
    freq, report["M5"] = frequency(clean, args.d0, save, args.order, args.family)
    stage("05_freq_clean", freq)
    mark("M5")
    result, maps, trial, report["M6"] = compare(
        freq, masks, location, args.amount, (args.canny_low, args.canny_high)
    )
    save("06_laplacian_trial", trial)
    stage("06_sharpened", result)
    for k, a in maps.items():
        png = save("06_edge_" + k, a)
        if k == "canny":
            (out / "06_edges.png").write_bytes(png)  # Legacy filename used by the reports.
    edges = maps["canny"]
    mark("M6")
    planes = result, roi, edges
    blob, report["M7"] = encode_archive(*planes)
    path = out / "07_archive.bin"
    path.write_bytes(blob)
    verify(path, planes)
    report["M7"].update(
        verified_planes=3,
        sha256=sha256(blob).hexdigest(),
        png_bytes=png_sizes["06_sharpened"] + png_sizes["02_roi_mask"] + png_sizes["06_edge_canny"],
    )
    with (out / "metrics.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    report["stages"] = rows
    write_json(out / "metrics.json", report)
    mark("M7")
    if timings is not None:
        timings["total"] = (perf_counter() - start) * 1000
    return report


def parse(argv=None) -> Options:
    p = argparse.ArgumentParser(description=__doc__, argument_default=argparse.SUPPRESS)
    p.add_argument("--input", type=Path, required=True, help="one RGB or grayscale image")
    p.add_argument("--output", type=Path, required=True, help="new or empty output directory")
    p.add_argument("--gamma", type=float, help="positive exponent, default from M1")
    p.add_argument("--low", type=int, help="inclusive ROI lower level")
    p.add_argument("--high", type=int, help="inclusive ROI upper level")
    p.add_argument("--kernel", type=int, choices=range(3, 16, 2))
    p.add_argument("--d0", type=float, help="cutoff in cycles per pixel [1e-6,0.5]")
    p.add_argument("--seed", type=int, help="M4 noise seed")
    p.add_argument("--sigma", type=float, help="spatial Gaussian sigma in pixels [0.1, 20]")
    p.add_argument("--family", choices=FAMILIES, help="applied low-pass filter")
    p.add_argument("--order", type=int, help="Butterworth order [1, 32]")
    p.add_argument("--amount", type=float, help="Laplacian strength [0,1], 0 disables")
    p.add_argument("--canny-low", type=int)
    p.add_argument("--canny-high", type=int)
    try:
        return Options(**vars(p.parse_args(argv)))
    except ValueError as exc:
        p.error(str(exc))


if __name__ == "__main__":
    try:
        run(parse())
    except (OSError, ValueError, cv2.error) as exc:
        sys.exit(str(exc))
