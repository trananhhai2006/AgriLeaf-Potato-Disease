"""M4 · Lọc không gian thích ứng và khớp mẫu. Không ghi tệp hay phân vùng lại."""

from __future__ import annotations
from time import perf_counter
from typing import Literal
import numpy as np
from ._image import Image, Mask, check_image
from . import m01_quality as m
from .m04_core.config import locked, checked, digest, template, TEMPLATE
from .m04_core.noise_analysis import analyze, classify
from .m04_core.evaluation import colors, structure
from .m04_core.policy import choose
from .m04_core.template_matching import match

__all__ = ["process_spatial"]


def process_spatial(
    image: Image,
    leaf_mask: Mask,
    lesion_mask: Mask,
    m03_report: dict,
    mode: Literal["adaptive", "research"] = "adaptive",
    config: dict | None = None,
) -> dict:
    """Nhận RGB uint8 của M3 và hai mặt nạ bool cùng nguồn.

    Chế độ nghiên cứu đo M1 đầy đủ. Chế độ thích ứng dùng M1 thích ứng và
    xác minh thêm khi có tín hiệu nhiễu. Hộp mẫu dùng góc trên trái (x,y).
    Cờ rà soát trước M4 có quyền phủ quyết mọi hiệu chỉnh.
    """
    start = perf_counter()
    cfg = locked()
    if config is not None and checked(config) != cfg:
        raise ValueError("Cấu hình M4 chưa khóa")
    x, a, b, r = image, leaf_mask, lesion_mask, m03_report
    check_image(x, rgb=True)
    if min(x.shape[:2]) < 8 or mode not in ("adaptive", "research"):
        raise ValueError("Sai chế độ hoặc ảnh nhỏ hơn 8×8")
    for mask in (a, b):
        if not isinstance(mask, np.ndarray) or mask.dtype != bool or mask.shape != x.shape[:2]:
            raise ValueError("Sai mặt nạ")
    if (b & ~a).any():
        raise ValueError("Ứng viên ngoài lá")
    if (
        not isinstance(r, dict)
        or r.get("version") != "2.0"
        or r.get("module") != "M3"
        or r.get("config_sha256") != cfg["m3_hash"]
        or not isinstance(r.get("image_id"), str)
        or type(r.get("review_required")) != bool
        or type(r.get("mask_trusted")) != bool
    ):
        raise ValueError("Sai hợp đồng M3")
    for key, v in [("rgb", x), ("leaf_mask", a), ("lesion_mask", b)]:
        if key in r and not np.array_equal(v, r[key]):
            raise ValueError("Không khớp " + key)
    if "leaf_after" in r and r["leaf_after"]["n"] != int(a.sum()):
        raise ValueError("Sai diện tích lá")
    trusted = bool(r["mask_trusted"] and 0.1 <= a.mean() < 1)
    inherited = bool(
        any(r.get(k) for k in ("review_required", "inherited_review", "m3_review", "audit"))
    )
    info = analyze(m.rgb_to_gray(x))
    d = info[0]
    kind = classify(d, cfg["thresholds"])
    noise_ms = (perf_counter() - start) * 1000
    level = "research" if mode == "research" or kind != "uncertain" else "adaptive"
    before = m.assess_quality(x, a, level, mask_trusted=trusted)
    flags = before["policy_flags"]
    block = inherited or not trusted or bool(flags["blur"])
    out, sel, residual, trials, filter_ms, measure_ms = choose(x, a, b, info, cfg, block)
    unchanged = sel["name"] == "identity"
    after = before if unchanged else m.assess_quality(out, a, level, mask_trusted=trusted)
    quality_ms = 1000 * (perf_counter() - start) - noise_ms - filter_ms - measure_ms
    y = m.rgb_to_gray(out)
    if unchanged:
        metric = dict(**colors(x, out, a, b), **structure(x, out, a, b, np.zeros_like(a)))
    else:
        metric = trials[-1]["metrics"]
    t = perf_counter()
    opts = cfg["matching"]
    loc = (
        match(
            y,
            template(),
            a,
            threshold=opts["threshold"],
            min_cos=opts["min_cos"],
            scales=opts["scales"],
        )
        if trusted and TEMPLATE.is_file()
        else dict(matches=[], status="no_match", peak_cosine=None, peak_zncc=None)
    )
    match_ms = 1000 * (perf_counter() - t)
    uncertain = bool(trials and unchanged)
    review = bool(
        not trusted or flags["blur"] or uncertain or (not unchanged and after["review_required"])
    )
    advice = []
    if not TEMPLATE.is_file():
        advice.append("Thiếu data/template.png, chưa đánh giá khớp mẫu")
    if inherited or review:
        advice.append("Rà soát trước khi biến đổi tiếp")
    if flags["blur"]:
        advice.append("Kiểm tra mất nét, chuyển thông tin cho M6")
    if flags["jpeg"]:
        advice.append("Kiểm tra dấu nén trên ảnh gốc")
    advice.append("Chỉ khảo sát nhiễu tuần hoàn ở M5 nếu có bằng chứng lặp có hướng")
    return dict(
        module="M4",
        version=cfg["version"],
        config_sha256=digest(cfg),
        mode=mode,
        image_id=r["image_id"],
        rgb=out,
        gray=y,
        selected_filter=sel["name"],
        selected_kernel=sel["k"],
        selected_parameters=sel,
        blending_alpha=sel["alpha"],
        noise_type=kind,
        noise_estimate=d,
        residual_noise=residual,
        noise_uncertainty=kind in ("uncertain", "random") or uncertain,
        candidate_evaluations=trials,
        rejection_reasons=sorted({k for row in trials for k in row["reasons"]}),
        decision=(
            "Giữ để rà soát"
            if block
            else (
                "Thiếu bằng chứng nhiễu"
                if kind == "uncertain"
                else "Không đạt an toàn" if uncertain else "Đạt điều kiện giảm nhiễu và bảo toàn"
            )
        ),
        quality_before=before,
        quality_after=after,
        mask_trusted=trusted,
        inherited_review=inherited,
        m4_review=review and not inherited,
        review_required=inherited or review,
        processing_uncertainty=uncertain,
        upstream_uncertainty=bool(r.get("processing_uncertainty")),
        template_uncertainty=not trusted or loc["status"] == "no_match" or inherited,
        template_status=loc["status"],
        template_matches=loc["matches"],
        template_similarity=loc["peak_cosine"],
        template_zncc=loc["peak_zncc"],
        color_preservation={
            k: metric[k]
            for k in (
                "delta_e",
                "delta_ab",
                "hue_shift",
                "sat_shift",
                "clip_before",
                "clip_after",
                "clip_gain",
                "dark_ab",
                "brown_ab",
                "yellow_ab",
                "candidate_ab",
                "color_edge",
            )
        },
        edge_preservation={
            k: metric[k]
            for k in ("edge_ratio", "leaf_edge", "candidate_edge", "halo", "vein_change")
        },
        texture_preservation={
            k: metric[k]
            for k in (
                "texture_ratio",
                "candidate_texture",
                "flat_before",
                "flat_after",
                "dark_change",
                "background_change",
            )
        },
        recommendations=advice,
        periodic_noise=None,
        timings=dict(
            noise_ms=noise_ms,
            filter_ms=filter_ms,
            evaluation_ms=measure_ms,
            quality_ms=quality_ms,
            template_ms=match_ms,
        ),
        processing_time_ms=1000 * (perf_counter() - start),
    )
