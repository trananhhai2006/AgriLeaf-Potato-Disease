"""M6 · Dò biên và làm nét có kiểm soát. Không ghi tệp hay sửa đầu vào."""

from __future__ import annotations

from hashlib import sha256
from time import perf_counter
from typing import Literal

import cv2
import numpy as np

from ._image import Image, Mask, check_image
from .m01_quality import rgb_to_gray
from .m05_core.config import digest, locked

__all__ = ["process_edges"]

DETECTORS = ("canny", "sobel", "prewitt", "laplacian", "roberts", "kirsch")


def _validate(image: Image, leaf: Mask, lesion: Mask, report: dict) -> None:
    check_image(image, rgb=True)
    if min(image.shape[:2]) < 8:
        raise ValueError("Ảnh phải có kích thước tối thiểu 8×8")
    for mask in (leaf, lesion):
        if not isinstance(mask, np.ndarray) or mask.dtype != bool or mask.shape != image.shape[:2]:
            raise ValueError("Mặt nạ phải là bool H×W cùng kích thước ảnh")
    if (lesion & ~leaf).any():
        raise ValueError("Ứng viên tổn thương nằm ngoài mặt nạ lá")
    cfg = locked()
    if (
        not isinstance(report, dict)
        or report.get("module") != "M5"
        or report.get("version") != cfg["version"]
        or report.get("config_sha256") != digest(cfg)
        or not isinstance(report.get("image_id"), str)
        or not report["image_id"]
        or type(report.get("review_required")) is not bool
        or type(report.get("mask_trusted")) is not bool
    ):
        raise ValueError("Báo cáo M5 không đúng hợp đồng")
    reasons = report.get("review_reasons", [])
    if not isinstance(reasons, list) or any(not isinstance(reason, str) for reason in reasons):
        raise ValueError("Lý do rà soát M5 không hợp lệ")
    for key in (
        "inherited_review",
        "frequency_review",
        "blur_warning",
        "spectral_uncertainty",
        "ringing_risk",
        "texture_risk",
        "periodic_noise_detected",
    ):
        value = report.get(key)
        if value is not None and type(value) is not bool:
            raise ValueError(f"Cờ M5 không hợp lệ: {key}")
    quality = report.get("quality_after", {})
    if not isinstance(quality, dict) or not isinstance(quality.get("policy_flags", {}), dict):
        raise ValueError("Bằng chứng chất lượng M5 không hợp lệ")
    if "rgb" in report and not np.array_equal(report["rgb"], image):
        raise ValueError("Ảnh không khớp báo cáo M5")


def _edges(gray: np.ndarray, detector: str, low: int, high: int) -> tuple[np.ndarray, np.ndarray]:
    source = gray.astype(np.float32)
    if detector in ("roberts", "kirsch"):
        # Reflect without repeating the border. Roberts is anchored at top left.
        p = np.pad(source, 1, mode="reflect")
        if detector == "roberts":
            magnitude = np.hypot(source - p[2:, 2:], p[1:-1, 2:] - p[2:, 1:-1])
        else:
            ring = [p[:-2, :-2], p[:-2, 1:-1], p[:-2, 2:], p[1:-1, 2:],
                    p[2:, 2:], p[2:, 1:-1], p[2:, :-2], p[1:-1, :-2]]
            # Three adjacent +5 weights and five -3 weights per compass direction.
            total = sum(ring)
            ring.extend(ring[:2])
            magnitude = np.zeros_like(source)
            for i in range(8):
                np.maximum(magnitude, 8 * sum(ring[i:i+3]) - 3 * total, out=magnitude)
        edges = magnitude >= max(1.0, float(np.percentile(magnitude, 75)))
    elif detector == "canny":
        edges = cv2.Canny(gray, low, high) > 0
        dx = cv2.Sobel(source, cv2.CV_32F, 1, 0, ksize=3)
        dy = cv2.Sobel(source, cv2.CV_32F, 0, 1, ksize=3)
        magnitude = cv2.magnitude(dx, dy)
    elif detector == "sobel":
        dx = cv2.Sobel(source, cv2.CV_32F, 1, 0, ksize=3)
        dy = cv2.Sobel(source, cv2.CV_32F, 0, 1, ksize=3)
        magnitude = cv2.magnitude(dx, dy)
        threshold = max(1.0, float(np.percentile(magnitude, 75)))
        edges = magnitude >= threshold
    elif detector == "prewitt":
        kx = np.array([[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]], np.float32)
        ky = kx.T
        dx = cv2.filter2D(source, cv2.CV_32F, kx)
        dy = cv2.filter2D(source, cv2.CV_32F, ky)
        magnitude = cv2.magnitude(dx, dy)
        threshold = max(1.0, float(np.percentile(magnitude, 75)))
        edges = magnitude >= threshold
    else:
        magnitude = np.abs(cv2.Laplacian(source, cv2.CV_32F, ksize=3))
        threshold = max(1.0, float(np.percentile(magnitude, 75)))
        edges = magnitude >= threshold
    return edges, magnitude


def _sharpen(
    image: Image, leaf: Mask, lesion: Mask, method: str, amount: float, sigma: float
) -> tuple[np.ndarray, dict]:
    gray = rgb_to_gray(image).astype(np.float32)
    if method == "unsharp":
        base = cv2.GaussianBlur(gray, (0, 0), sigmaX=sigma, sigmaY=sigma)
        detail = gray - base
    else:
        detail = -cv2.Laplacian(gray, cv2.CV_32F, ksize=3) / 4.0
    delta = amount * detail
    region = leaf & ~lesion
    raw = image.astype(np.float32) + delta[..., None]
    candidate = image.copy()
    candidate[region] = np.clip(raw[region], 0, 255).astype(np.uint8)
    clipped = (raw < 0) | (raw > 255)
    before_clip = (image == 0) | (image == 255)
    new_clipped = (clipped & ~before_clip).any(axis=2) & region

    original_gradient = cv2.magnitude(
        cv2.Sobel(gray, cv2.CV_32F, 1, 0), cv2.Sobel(gray, cv2.CV_32F, 0, 1)
    )
    result_gray = rgb_to_gray(candidate).astype(np.float32)
    result_gradient = cv2.magnitude(
        cv2.Sobel(result_gray, cv2.CV_32F, 1, 0), cv2.Sobel(result_gray, cv2.CV_32F, 0, 1)
    )
    supported = region & (original_gradient > 0)
    edge_ratio = (
        float(np.mean(result_gradient[supported] / original_gradient[supported]))
        if supported.any()
        else None
    )
    metrics = {
        "amount": amount,
        "changed_pixels": int(np.any(candidate != image, axis=2).sum()),
        "newly_clipped_fraction": float(new_clipped.sum() / max(int(region.sum()), 1)),
        "edge_magnitude_ratio": edge_ratio,
        "protected_pixels_unchanged": bool(np.array_equal(candidate[~region], image[~region])),
    }
    return candidate, metrics


def process_edges(
    image: Image,
    leaf_mask: Mask,
    lesion_mask: Mask,
    m5_report: dict,
    *,
    detector: Literal["canny", "sobel", "prewitt", "laplacian", "roberts", "kirsch"] = "canny",
    canny_thresholds: tuple[int, int] = (50, 150),
    sharpen: bool = False,
    sharpen_method: Literal["unsharp", "laplacian"] = "unsharp",
    amount: float = 0.5,
    sigma: float = 1.0,
) -> dict:
    """Tính bản đồ biên và tùy chọn làm nét vùng lá, bảo vệ tổn thương.

    Làm nét bị chặn nếu M5 yêu cầu rà soát hoặc mặt nạ không đáng tin. Khi
    được phép, vùng ngoài lá và mặt nạ tổn thương luôn giữ nguyên.
    """
    start = perf_counter()
    _validate(image, leaf_mask, lesion_mask, m5_report)
    if detector not in DETECTORS:
        raise ValueError("Bộ dò biên không hợp lệ")
    if (
        not isinstance(canny_thresholds, tuple)
        or len(canny_thresholds) != 2
        or any(type(v) is not int or v < 0 for v in canny_thresholds)
        or canny_thresholds[0] >= canny_thresholds[1]
    ):
        raise ValueError("Ngưỡng Canny phải là cặp số nguyên tăng dần")
    if type(sharpen) is not bool or sharpen_method not in ("unsharp", "laplacian"):
        raise ValueError("Tham số làm nét không hợp lệ")
    if (
        isinstance(amount, (bool, np.bool_))
        or isinstance(sigma, (bool, np.bool_))
        or not isinstance(amount, (int, float, np.integer, np.floating))
        or not isinstance(sigma, (int, float, np.integer, np.floating))
        or not np.isfinite([amount, sigma]).all()
        or not 0 < amount <= 1
        or sigma <= 0
    ):
        raise ValueError("Cường độ phải thuộc (0, 1] và sigma phải dương")

    inherited = bool(
        m5_report["review_required"]
        or m5_report.get("inherited_review")
        or not m5_report["mask_trusted"]
        or any(
            m5_report.get(key)
            for key in (
                "frequency_review",
                "blur_warning",
                "spectral_uncertainty",
                "ringing_risk",
                "texture_risk",
                "periodic_noise_detected",
            )
        )
        or any(
            m5_report.get("quality_after", {}).get("policy_flags", {}).get(key)
            for key in ("blur", "severe_blur", "jpeg")
        )
    )
    out = image.copy()
    selected = "identity"
    metrics = None
    rejection_reasons = []
    if sharpen and inherited:
        rejection_reasons.append("upstream_review_blocks_sharpening")
    elif sharpen:
        attempts = []
        accepted = None
        for scale in (1.0, 0.5, 0.25, 0.125, 0.0625):
            candidate, trial_metrics = _sharpen(
                image, leaf_mask, lesion_mask, sharpen_method, amount * scale, sigma
            )
            reasons = []
            if trial_metrics["changed_pixels"] == 0:
                reasons.append("no_sharpening_effect")
            if trial_metrics["newly_clipped_fraction"] > 0.01:
                reasons.append("excessive_clipping")
            if (
                trial_metrics["edge_magnitude_ratio"] is not None
                and trial_metrics["edge_magnitude_ratio"] < 0.9
            ):
                reasons.append("edge_loss")
            if not trial_metrics["protected_pixels_unchanged"]:
                reasons.append("protected_region_changed")
            attempts.append({"amount": amount * scale, "reasons": reasons})
            if not reasons:
                accepted = candidate, trial_metrics
                break
            if "no_sharpening_effect" in reasons:
                break
        if accepted is not None:
            out, metrics = accepted
            metrics["attempts"] = attempts
            selected = sharpen_method
        else:
            metrics = trial_metrics
            metrics["attempts"] = attempts
            rejection_reasons = sorted(set(reasons + ["candidate_rejected"]))

    gray = rgb_to_gray(out)
    edge_mask, magnitude = _edges(gray, detector, *canny_thresholds)
    normalized = cv2.normalize(magnitude, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    review_reasons = list(m5_report.get("review_reasons") or [])
    review_required = inherited or bool(rejection_reasons)
    if inherited and not review_reasons:
        review_reasons.append("upstream_evidence_requires_review")
    if rejection_reasons:
        review_reasons.extend(rejection_reasons)
    return {
        "module": "M6",
        "version": "1.0",
        "image_id": m5_report["image_id"],
        "rgb": out,
        "image_sha256": sha256(out.tobytes()).hexdigest(),
        "edge_map": edge_mask,
        "edge_magnitude": normalized,
        "leaf_edge_map": edge_mask & leaf_mask,
        "detector": detector,
        "selected_sharpening": selected,
        "sharpening_metrics": metrics,
        "sharpening_requested": sharpen,
        "inherited_review": inherited,
        "review_required": review_required,
        "review_reasons": sorted(set(review_reasons)),
        "status": (
            "review_required"
            if review_required
            else "accepted" if selected != "identity" else "identity"
        ),
        "processing_time_ms": (perf_counter() - start) * 1000,
    }
