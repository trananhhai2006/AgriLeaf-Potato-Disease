"""Run a stratified M6→M7 check on 36 real PlantVillage color images."""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from contextlib import nullcontext
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

import cv2
import numpy as np

from experiments.m06_m07.reference import (
    laplacian_numpy,
    prewitt_numpy,
    rle_encode,
    sobel_numpy,
)
from experiments.plantvillage import (
    CLASSES,
    DEFAULT_ARCHIVE,
    ROOT,
    decode_rgb,
    process_to_m5,
    save_rgb,
    write_report,
)
from modules.m01_quality import rgb_to_gray
from modules.m06_edges import process_edges
from modules.m07_compression import compress_image

DEFAULT_OUTPUT = ROOT / "outputs/research/m06_m07"
SAMPLE_PER_CLASS = 12
SEED = 607


def _opencv_numpy_errors(gray: np.ndarray) -> dict[str, float]:
    source = gray.astype(np.float32)
    sx, sy = sobel_numpy(source)
    px, py = prewitt_numpy(source)
    lap = laplacian_numpy(source)
    references = {
        "sobel_x": cv2.Sobel(
            source, cv2.CV_32F, 1, 0, ksize=3, borderType=cv2.BORDER_REFLECT_101
        ),
        "sobel_y": cv2.Sobel(
            source, cv2.CV_32F, 0, 1, ksize=3, borderType=cv2.BORDER_REFLECT_101
        ),
        "prewitt_x": cv2.filter2D(
            source,
            cv2.CV_32F,
            np.array([[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]], np.float32),
            borderType=cv2.BORDER_REFLECT_101,
        ),
        "prewitt_y": cv2.filter2D(
            source,
            cv2.CV_32F,
            np.array([[-1, -1, -1], [0, 0, 0], [1, 1, 1]], np.float32),
            borderType=cv2.BORDER_REFLECT_101,
        ),
        "laplacian": cv2.Laplacian(
            source, cv2.CV_32F, ksize=1, borderType=cv2.BORDER_REFLECT_101
        ),
    }
    outputs = {
        "sobel_x": sx,
        "sobel_y": sy,
        "prewitt_x": px,
        "prewitt_y": py,
        "laplacian": lap,
    }
    return {
        f"{name}_max_abs_error": float(np.max(np.abs(outputs[name] - reference)))
        for name, reference in references.items()
    }


def _summarize(rows: list[dict]) -> dict:
    def metrics(items: list[dict]) -> dict:
        raw = sum(row["raw_rgb_bytes"] for row in items)
        png = sum(row["png_bytes"] for row in items)
        return {
            "images": len(items),
            "raw_rgb_bytes_total": raw,
            "png_bytes_total": png,
            "raw_to_png_ratio_aggregate": raw / png,
            "raw_to_png_ratio_mean_per_image": mean(
                row["raw_to_png_ratio"] for row in items
            ),
            "png_to_source_jpeg_ratio_mean_per_image": mean(
                row["png_to_source_jpeg_ratio"] for row in items
            ),
            "png_to_reencoded_jpeg_ratio_mean_per_image": mean(
                row["png_to_reencoded_jpeg_ratio"] for row in items
            ),
            "rle_bytes_mean": mean(row["rle_bytes"] for row in items),
            "m5_review_required": sum(row["m5_review_required"] for row in items),
            "m5_spectral_uncertainty": sum(
                row["m5_spectral_uncertainty"] for row in items
            ),
        }

    per_class = {
        label: metrics([row for row in rows if row["label"] == label])
        for label in CLASSES
    }
    return {
        **metrics(rows),
        "class_counts": dict(Counter(row["label"] for row in rows)),
        "per_class": per_class,
        "opencv_numpy_max_abs_error": {
            key: max(row[key] for row in rows)
            for key in rows[0]
            if key.endswith("_max_abs_error")
        },
    }


def build(archive_path: Path, output: Path, *, per_class: int = SAMPLE_PER_CLASS) -> dict:
    if not archive_path.exists():
        raise FileNotFoundError(f"PlantVillage ZIP not found: {archive_path}")
    if type(per_class) is not int or not 1 <= per_class <= 50:
        raise ValueError("per_class must be an integer from 1 to 50")
    cv2.setNumThreads(1)
    output.mkdir(parents=True, exist_ok=True)
    assets = output / "assets"
    assets.mkdir(parents=True, exist_ok=True)

    directory = archive_path.is_dir()
    with (nullcontext(archive_path) if directory else ZipFile(archive_path)) as source:
        names = ([f.relative_to(source).as_posix() for f in source.glob("*/*") if f.is_file()]
                 if directory else source.namelist())
        members_by_class = {
            label: sorted(
                member
                for member in names
                if (directory or "/plantvillage dataset/color/" in ("/" + member.lower()))
                and member.lower().endswith(".jpg")
                and Path(member).parent.name == label
            )
            for label in CLASSES
        }
        for label, members in members_by_class.items():
            if len(members) < per_class:
                raise ValueError(
                    f"Only {len(members)} images found for {label}; need {per_class}"
                )
        rng = random.Random(SEED)
        selected = [
            (label, member)
            for label in CLASSES
            for member in sorted(rng.sample(members_by_class[label], per_class))
        ]

        rows = []
        saved_examples = set()
        for index, (label, member) in enumerate(selected, 1):
            original_bytes = (source / member).read_bytes() if directory else source.read(member)
            image = decode_rgb(original_bytes, member)
            leaf, lesion, _, m5 = process_to_m5(image)
            m6 = process_edges(m5["rgb"], leaf, lesion, m5, detector="canny")
            m7 = compress_image(m6["rgb"], m6, compression_level=6)
            if not m7["round_trip_exact"]:
                raise RuntimeError(f"PNG round-trip failed for {member}")

            ok, jpeg_buffer = cv2.imencode(
                ".jpg",
                cv2.cvtColor(m6["rgb"], cv2.COLOR_RGB2BGR),
                [cv2.IMWRITE_JPEG_QUALITY, 95],
            )
            if not ok:
                raise RuntimeError(f"JPEG comparison encode failed for {member}")
            gray = rgb_to_gray(m5["rgb"])
            errors = _opencv_numpy_errors(gray)
            image_id = m5["image_id"]
            raw_size = int(m6["rgb"].nbytes)
            png_size = int(m7["compressed_size_bytes"])
            source_size = len(original_bytes)
            jpeg_size = len(jpeg_buffer)
            rows.append(
                {
                    "image_id": image_id,
                    "label": label,
                    "source_path": member,
                    "source_jpeg_bytes": source_size,
                    "raw_rgb_bytes": raw_size,
                    "png_bytes": png_size,
                    "raw_to_png_ratio": raw_size / png_size,
                    "png_to_source_jpeg_ratio": png_size / source_size,
                    "reencoded_jpeg_quality_95_bytes": jpeg_size,
                    "png_to_reencoded_jpeg_ratio": png_size / jpeg_size,
                    "rle_bytes": len(rle_encode(m6["rgb"].tobytes())),
                    "m5_review_required": int(m5["review_required"]),
                    "m5_spectral_uncertainty": int(m5["spectral_uncertainty"]),
                    "m6_edge_pixels": int(m6["edge_map"].sum()),
                    "m7_round_trip_exact": int(m7["round_trip_exact"]),
                    **errors,
                }
            )

            if label not in saved_examples:
                save_rgb(assets / f"{image_id}_input.png", image)
                save_rgb(assets / f"{image_id}_m6.png", m6["rgb"])
                save_rgb(assets / f"{image_id}_m7.png", m7["decoded_rgb"])
                edge = (m6["edge_map"].astype(np.uint8) * 255)
                if not cv2.imwrite(str(assets / f"{image_id}_edges.png"), edge):
                    raise OSError(f"Cannot write M6 edge map for {member}")
                saved_examples.add(label)
            print(f"{index}/{len(selected)} {label} {image_id}", flush=True)

    if len(rows) != per_class * len(CLASSES):
        raise RuntimeError(f"Processed {len(rows)} images, expected {per_class * len(CLASSES)}")
    if len({row["image_id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate M5 image IDs in sample")

    summary = {
        "sample_size": len(rows),
        "sample_per_class": per_class,
        "seed": SEED,
        "source_archive": archive_path.name,
        "method": "stratified sample; M2→M5 run to satisfy M6 input contract, then M6→M7",
        "sharpening": "disabled; real-image independent edge labels unavailable",
        "m7_png_lossless_relative_to_m6": True,
        "m7_png_is_not_claimed_lossless_relative_to_original_jpg": True,
        "compression_level": 6,
        **_summarize(rows),
    }
    write_report(output / "sample_metrics.csv", rows, summary)
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    inputs.add_argument("--data-dir", type=Path, help="Root containing Potato___* folders")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--per-class", type=int, default=SAMPLE_PER_CLASS)
    args = parser.parse_args()
    build((args.data_dir or args.archive).resolve(), args.output.resolve(), per_class=args.per_class)


if __name__ == "__main__":
    main()
