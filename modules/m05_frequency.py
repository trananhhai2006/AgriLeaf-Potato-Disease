"""API M5. Không ghi tệp, không sửa ảnh nguồn hay mặt nạ."""

from typing import Literal
from time import perf_counter
from hashlib import sha256
import numpy as np
from ._image import Image, Mask, check_image
from .m01_quality import assess_quality, rgb_to_gray
from .m05_core.config import checked, locked, digest
from .m05_core.fourier import forward, invert
from .m05_core.spectrum import describe, display_spectrum, peaks, select, profiles
from .m05_core.policy import centers, strength, reconstruct, make_mask, measures, preservation, veto

__all__ = ["process_frequency"]


def _validate(x, a, b, q, cfg):
    check_image(x, rgb=True)
    if min(x.shape[:2]) < 8:
        raise ValueError("Ảnh quá nhỏ")
    for mask in (a, b):
        if not isinstance(mask, np.ndarray) or mask.dtype != bool or mask.shape != x.shape[:2]:
            raise ValueError("Sai mặt nạ")
    if (b & ~a).any():
        raise ValueError("Ứng viên nằm ngoài lá")
    if (
        not isinstance(q, dict)
        or q.get("module") != "M4"
        or q.get("version") != "2.0"
        or q.get("config_sha256") != cfg["m4"]
        or not isinstance(q.get("image_id"), str)
        or not q["image_id"]
    ):
        raise ValueError("Sai hợp đồng M4")
    if any(type(q.get(k)) != bool for k in ("review_required", "mask_trusted")):
        raise ValueError("Thiếu trạng thái M4")
    if q.get("m5_decision", "insufficient_evidence") not in ("review", "insufficient_evidence"):
        raise ValueError("Sai chỉ dẫn M4")
    for k, v in [("rgb", x), ("leaf_mask", a), ("lesion_mask", b)]:
        if k in q and not np.array_equal(q[k], v):
            raise ValueError("Sai liên kết " + k)
    if (
        q.get("selected_filter") == "identity"
        and "upstream_hash" in q
        and q["upstream_hash"] != sha256(x.tobytes()).hexdigest()
    ):
        raise ValueError("Sai ảnh nguồn M4")


def process_frequency(
    image: Image,
    leaf_mask: Mask,
    lesion_mask: Mask,
    m04_report: dict,
    mode: Literal["adaptive", "research"] = "adaptive",
    config: dict | None = None,
) -> dict:
    """Đánh giá phổ trên RGB uint8. Tâm (fy,fx) theo chu kỳ/điểm, mặt nạ bool cùng ảnh.

    Giữ nguyên khi thiếu bằng chứng, có hậu kiểm hoặc không có ứng viên an toàn.
    Chế độ nghiên cứu trả thêm phân bố phổ và kiểm tra M1 đầy đủ.
    """
    start = perf_counter()
    x, a, b, q = image, leaf_mask, lesion_mask, m04_report
    cfg = locked()
    if mode not in ("adaptive", "research") or (config is not None and checked(config) != cfg):
        raise ValueError("Sai chế độ hoặc cấu hình")
    _validate(x, a, b, q, cfg)
    trust = bool(q["mask_trusted"] and 0.1 <= a.mean() < 1)
    inherited = bool(
        q["review_required"]
        or q.get("m5_decision") == "review"
        or any(
            q.get(k)
            for k in ("prior_conflict", "inherited_review", "m4_review", "cross_module_conflict")
        )
    )
    y = rgb_to_gray(x)
    if "gray" in q and not np.array_equal(q["gray"], y):
        raise ValueError("Sai ảnh xám M4")
    times = dict(mask_ms=0.0, filter_ms=0.0, ifft_ms=0.0, quality_ms=0.0)
    t = perf_counter()
    f = forward(y)
    times["fft_ms"] = 1000 * (perf_counter() - t)
    t = perf_counter()
    stats = describe(f)
    picture = display_spectrum(f)
    times["spectrum_ms"] = 1000 * (perf_counter() - t)
    t = perf_counter()
    potential = peaks(y)
    items = select(potential, cfg["detector"])
    times["detection_ms"] = 1000 * (perf_counter() - t)
    level = "research" if mode == "research" or items else "adaptive"
    t = perf_counter()
    before = assess_quality(x, a, level, mask_trusted=trust)
    times["quality_ms"] += 1000 * (perf_counter() - t)
    flags = before["policy_flags"]
    blurred = bool(
        flags.get("blur")
        or flags.get("severe_blur")
        or q.get("quality_after", {}).get("policy_flags", {}).get("blur")
    )
    blocked = inherited or not trust or blurred
    out = x.copy()
    after = before
    plan = cfg["notch"]
    chosen = "identity"
    params = {}
    trials = []
    metrics = None
    im_error = 0.0
    if items and not blocked:
        t = perf_counter()
        h = make_mask(y.shape, items, plan)
        times["mask_ms"] = 1000 * (perf_counter() - t)
        t = perf_counter()
        filtered = h * f
        times["filter_ms"] = 1000 * (perf_counter() - t)
        t = perf_counter()
        target, im_error = invert(filtered)
        times["ifft_ms"] = 1000 * (perf_counter() - t)
        w = strength(x, a, b)
        for alpha in (plan["alpha"], plan["alpha"] * cfg["fallback"]):
            t = perf_counter()
            z = reconstruct(x, y, target, w * alpha)
            change = measures(x, y, z, a, b)
            spectral = preservation(f, forward(rgb_to_gray(z)), h, items)
            reasons = veto(change, spectral, cfg["limits"])
            new = []
            candidate = None
            if not reasons:
                candidate = assess_quality(z, a, level, mask_trusted=trust)
                if any(
                    candidate[k] != before[k]
                    for k in ("config_version", "version", "mode", "mask_status")
                ):
                    raise ValueError("Không cùng phạm vi M1")
                new = sorted(
                    k for k, v in candidate["policy_flags"].items() if v and not flags.get(k)
                )
                if new:
                    reasons.append("new_m1_flags")
                if candidate["review_required"] and not before["review_required"]:
                    reasons.append("new_review")
            trials.append(
                dict(alpha=alpha, metrics=change, spectral=spectral, new_flags=new, reasons=reasons)
            )
            times["quality_ms"] += 1000 * (perf_counter() - t)
            if not reasons:
                out = z
                after = candidate
                metrics = change
                chosen = plan["family"] + "_notch"
                params = dict(plan, alpha=alpha, radius=plan["width"] / min(y.shape))
                break
            if "residual_peak" in reasons:
                break
    color, edges, texture, ring = metrics or measures(x, y, x, a, b)
    rejected = sorted({s for c in trials for s in c["reasons"]})
    changed = chosen != "identity"
    reasons = list(q.get("review_reasons") or []) if inherited else []
    if inherited:
        reasons.append("M4_review")
    if not trust:
        reasons.append("mask")
    if items and not changed:
        reasons.append("unresolved_peak")
    risk = any(v in rejected for v in ("halo", "border", "overshoot", "undershoot"))
    uncertain = bool((potential and not items) or (items and not changed) or min(y.shape) < 16)
    status = (
        "accepted"
        if changed
        else (
            "review_required"
            if blocked and reasons
            else "rejected" if trials else "uncertain" if uncertain else "identity"
        )
    )
    advice = []
    if reasons:
        advice.append("Rà soát trước khi xử lý tiếp")
    if blurred:
        advice.append("Kiểm tra mờ, chưa tự động làm nét")
    if items:
        advice.append("Đối chiếu đỉnh phổ và kết cấu trước khi tăng cường biên")
    if not advice:
        advice.append("Giữ nguyên nếu chưa có bằng chứng cần làm nét")
    if mode == "research":
        radial, angular = profiles(f)
        stats.update(radial=radial.tolist(), angular=angular.tolist())
    return dict(
        module="M5",
        version=cfg["version"],
        mode=mode,
        image_id=q["image_id"],
        config_sha256=digest(cfg),
        rgb=out,
        gray=rgb_to_gray(out),
        spectrum=picture,
        selected_filter=chosen,
        filter_parameters=params,
        cutoff_frequency=None,
        filter_order=params.get("order") if plan["family"] == "butterworth" else None,
        notch_centers=centers(items) if changed else [],
        notch_bandwidth=params.get("radius"),
        periodic_noise_detected=bool(items) if min(y.shape) >= 16 else None,
        periodic_noise_evidence=items,
        spectral_peaks=potential,
        spectral_uncertainty=uncertain,
        prior_periodic=q.get("periodic_noise"),
        spectrum_statistics=stats,
        candidate_evaluations=trials,
        rejection_reasons=rejected,
        imaginary_error=im_error,
        ringing_metrics=ring,
        ringing_risk=risk,
        texture_risk=bool(
            set(rejected) & {"texture", "candidate", "candidate_edge", "strong", "weak"}
        ),
        quality_before=before,
        quality_after=after,
        color_preservation=color,
        edge_preservation=edges,
        texture_preservation=texture,
        inherited_review=inherited,
        frequency_review=bool(not trust or (items and not changed)),
        review_required=bool(reasons),
        review_reasons=sorted(set(reasons)),
        mask_trusted=trust,
        blur_warning=blurred,
        status=status,
        recommendations=advice,
        timings=times,
        processing_time_ms=1000 * (perf_counter() - start),
    )
