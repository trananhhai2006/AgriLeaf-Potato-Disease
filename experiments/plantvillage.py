"""Shared PlantVillage input and RGB processing for the M5 review and M6–M7 benchmark."""

import csv
import json
from pathlib import Path

import cv2
import numpy as np

from modules.m02_point_piecewise import process_image
from modules.m03_histogram import process_histogram
from modules.m04_spatial_filter import process_spatial
from modules.m05_frequency import process_frequency

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ARCHIVE = ROOT.parent / "archive.zip"
CLASS_COUNTS = {"Potato___Early_blight": 1000, "Potato___Late_blight": 1000, "Potato___healthy": 152}
CLASSES = tuple(CLASS_COUNTS)


def decode_rgb(data: bytes, name: str) -> np.ndarray:
    bgr = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError(f"Cannot decode source image: {name}")
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def save_rgb(path: Path, image: np.ndarray) -> None:
    if not cv2.imwrite(str(path), cv2.cvtColor(image, cv2.COLOR_RGB2BGR)):
        raise OSError(f"Cannot write sample image: {path}")


def process_to_m5(image: np.ndarray):
    """Reuse the same M2 masks throughout the RGB pipeline."""
    m2 = process_image(image)
    leaf, lesion = m2["leaf_mask"], m2["lesion_mask"]
    m3 = process_histogram(m2["rgb"], leaf, lesion, m2)
    m4 = process_spatial(m3["rgb"], leaf, lesion, m3)
    m5 = process_frequency(m4["rgb"], leaf, lesion, m4)
    return leaf, lesion, m4, m5


def write_report(path: Path, rows: list[dict], summary: dict, fields=None) -> None:
    """Keep the CSV header even when the review queue is empty."""
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    path.with_name("summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
