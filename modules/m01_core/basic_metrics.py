"""M1 – đo chất lượng toàn khung hình theo phiếu thực hành CSE456, bài 1.1."""

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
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


def image_paths(source: Path = SOURCE) -> list[Path]:
    paths = sorted(p for p in source.glob("*/*") if p.suffix.lower() in {".jpg", ".jpeg"})
    if not paths:
        raise FileNotFoundError(f"Không tìm thấy ảnh JPEG trong {source}")
    return paths


def read_rgb(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        return np.array(image.convert("RGB"))


def rgb_to_gray(rgb: np.ndarray) -> np.ndarray:
    """Độ chói xấp xỉ từ RGB 8 bit, làm tròn nửa lên bằng số nguyên."""
    if rgb.dtype != np.uint8 or rgb.ndim != 3 or rgb.shape[-1] != 3 or not rgb.size:
        raise ValueError("Cần ảnh RGB 8 bit, kích thước M × N × 3, không rỗng")
    r, g, b = rgb.astype(np.int32).transpose(2, 0, 1)
    return ((299 * r + 587 * g + 114 * b + 500) // 1000).astype(np.uint8)


def histogram(gray: np.ndarray) -> np.ndarray:
    if gray.dtype != np.uint8 or gray.ndim != 2 or not gray.size:
        raise ValueError("Cần ma trận xám 8 bit không rỗng")
    return np.bincount(gray.ravel(), minlength=256)


def gradients(intensity: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Sai phân tiến theo hàng, cột. Giữ 0 ở biên theo từng hướng."""
    gx = np.zeros_like(intensity, dtype=np.float64)
    gy = np.zeros_like(gx)
    np.subtract(intensity[1:], intensity[:-1], out=gx[:-1], dtype=np.float64)
    np.subtract(intensity[:, 1:], intensity[:, :-1], out=gy[:, :-1], dtype=np.float64)
    return gx, gy


def measure(gray: np.ndarray, *, counts: np.ndarray | None = None) -> dict[str, float]:
    """Trung bình, phương sai tổng thể, entropy (bit) và độ sắc nét G."""
    counts = histogram(gray) if counts is None else counts
    p = counts[counts > 0] / gray.size
    intensity = gray.astype(np.float64) / 255
    mu = intensity.sum() / gray.size
    variance = (intensity ** 2).sum() / gray.size - mu ** 2
    gx, gy = gradients(intensity)
    g = np.sqrt(gx ** 2 + gy ** 2).sum() / gray.size
    return dict(mean=float(mu), variance=float(max(0, variance)),
                entropy=float(-np.sum(p * np.log2(p))), sharpness=float(g))


def split_calibration(frame: pd.DataFrame) -> pd.Series:
    """Chọn 80% từng nhãn theo thứ tự băm đường dẫn, độc lập với chỉ số."""
    selected = pd.Series(False, index=frame.index)
    for _, group in frame.groupby("label"):
        order = group["image"].map(lambda s: hashlib.sha256(s.encode()).hexdigest())
        selected.loc[order.sort_values().index[:int(0.8 * len(group))]] = True
    return selected


def thresholds(calibration: pd.DataFrame, tail: float = 0.05) -> dict[str, float]:
    """Giới hạn ngân sách rà soát từng phía trên tập hiệu chuẩn."""
    if calibration.empty or not 0 < tail < 0.5:
        raise ValueError("Cần tập hiệu chuẩn và tỷ lệ đuôi trong (0, 0.5)")
    q = calibration[METRICS].quantile(tail)
    return dict(dark=float(q["mean"]), bright=float(calibration["mean"].quantile(1-tail)),
                low_contrast=float(q["variance"]), low_entropy=float(q["entropy"]),
                blur=float(q["sharpness"]))


def diagnose(metrics: dict | pd.DataFrame, limits: dict) -> dict:
    """Cho phép nhiều cảnh báo đồng thời. Bằng ngưỡng thì không cảnh báo."""
    return {
        "dark": metrics["mean"] < limits["dark"],
        "bright": metrics["mean"] > limits["bright"],
        "low_contrast": metrics["variance"] < limits["low_contrast"],
        "low_entropy": metrics["entropy"] < limits["low_entropy"],
        "blur": metrics["sharpness"] < limits["blur"],
    }
