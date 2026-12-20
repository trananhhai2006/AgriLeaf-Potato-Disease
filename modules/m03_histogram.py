"""M3 · Xử lý biểu đồ mức xám có kiểm tra điều kiện bảo toàn."""

from __future__ import annotations

from hashlib import sha256
from time import perf_counter
from typing import Literal

import numpy as np

from . import m01_quality as m
from ._image import Image, Mask, check_image
from .m03_core.config import locked, checked, digest
from .m03_core.evaluation import zones
from .m03_core.histogram import valid, distribution
from .m03_core.policy import profile, problems, suggest
from .m03_core.decision import choose, probe, illumination_range

__all__ = ["process_histogram"]


def process_histogram(
    image: Image,
    leaf_mask: Mask,
    lesion_mask: Mask,
    m02_report: dict,
    mode: Literal["adaptive", "research"] = "adaptive",
    config: dict | None = None,
) -> dict:
    """Nhận RGB sau M2 và hai mặt nạ logic. Không ghi tệp hoặc sửa đầu vào.

    Truyền báo cáo JSON hoặc kết quả M2 trong bộ nhớ. Cấu hình tùy chọn là
    toàn bộ tài liệu đã khóa. Chế độ nghiên cứu đo thêm hồ sơ M1 và vùng.
    """
    start = perf_counter()
    check_image(image, rgb=True)
    if min(image.shape[:2]) < 8 or mode not in ("adaptive", "research"):
        raise ValueError("Ảnh tối thiểu 8×8 và chế độ adaptive hoặc research")
    cfg = locked()
    if config is not None and checked(config) != cfg:
        raise ValueError("Khác khóa M3")
    for a in (leaf_mask, lesion_mask):
        valid(a, image.shape[:2])
        if a is None:
            raise ValueError("Thiếu mặt nạ")
    if (lesion_mask & ~leaf_mask).any():
        raise ValueError("Ứng viên vượt ra ngoài lá")
    r = m02_report
    if (
        not isinstance(r, dict)
        or r.get("module") != "M2"
        or r.get("version") != "2.0"
        or r.get("config_sha256") != cfg["m2_hash"]
        or not isinstance(r.get("image_id"), str)
        or type(r.get("review_required")) != bool
        or not isinstance(r.get("mask_reliability"), dict)
        or r.get("leaf_pixels") != int(leaf_mask.sum())
        or r.get("lesion_pixels") != int(lesion_mask.sum())
    ):
        raise ValueError("Hồ sơ M2 không tương ứng")
    for k, a in (("rgb", image), ("leaf_mask", leaf_mask), ("lesion_mask", lesion_mask)):
        if k in r and not np.array_equal(r[k], a):
            raise ValueError("Mảng không khớp kết quả M2")
    uid = r["image_id"]
    audit = bool(
        r.get("audit")
        or uid in cfg["audit_ids"]
        or sha256(image.tobytes()).hexdigest() in cfg["audit_pixels"]
    )
    trusted = (
        r["mask_reliability"].get("status") == "provisional" and 0.1 <= float(leaf_mask.mean()) < 1
    )
    reasons = []
    if audit:
        reasons.append("M2 yêu cầu hậu kiểm")
    if r["review_required"]:
        reasons.append("M2 yêu cầu rà soát")
    if not trusted:
        reasons.append("Mặt nạ lá thiếu tin cậy")
    y = m.rgb_to_gray(image)
    pre = profile(y, leaf_mask, cfg)
    flags = r.get("m1_after", {}).get("policy_flags", {})
    hazards = ("blur", "noise", "impulse", "severe_blur", "jpeg", "clipping")
    detailed = mode == "research" or any(flags.get(k) for k in hazards)

    def assess(x, full):
        return m.assess_quality(
            x, leaf_mask, "research" if full else "adaptive", mask_trusted=trusted
        )

    before = assess(image, detailed)
    f = before["policy_flags"]
    issues = problems(pre, f, cfg)
    if not detailed and (issues or any(f.get(k) for k in hazards) or before["review_required"]):
        before = assess(image, True)
        f = before["policy_flags"]
        issues = problems(pre, f, cfg)
    if before["review_required"] or any(f.get(k) for k in hazards):
        reasons.append("Cần kiểm tra chất lượng M1")
    start_policy = perf_counter()
    picked = None
    trials = []
    rgb, after = image.copy(), before
    if issues and not reasons:
        rgb, after, picked, trials = choose(
            image, leaf_mask, lesion_mask, pre, issues, before, cfg, assess
        )
    chosen = picked["method"] if picked else "identity"
    ref = cfg["adaptive"]
    ref_id = f"{ref['ref']}_{ref['size']}" if chosen == "match" else None
    parameters = {k: cfg[k] for k in ("grid", "clip", "window", "strength", "reference", "feather")}
    if picked:
        parameters.update(picked["parameters"])
    parameters.update(strength=parameters.get("alpha", 0.0), reference=ref_id)
    parameters.setdefault("alpha", 0.0)
    policy_ms = 1000 * (perf_counter() - start_policy)
    t = m.rgb_to_gray(rgb)
    h, _, cdf = distribution(y)
    h2, _, cdf2 = distribution(t)
    watch = picked["metrics"] if picked else probe(image, rgb, leaf_mask, lesion_mask)
    msg = (
        "Giữ để rà soát"
        if reasons
        else (
            "Ứng viên qua kiểm tra"
            if chosen != "identity"
            else "Không ứng viên nào đạt" if trials else "Không phát hiện nhu cầu điều chỉnh"
        )
    )
    result = dict(
        module="M3",
        version=cfg["version"],
        mode=mode,
        image_id=uid,
        config_sha256=digest(cfg),
        input_rgb=image.copy(),
        rgb=rgb,
        gray=t,
        leaf_mask=leaf_mask.copy(),
        lesion_mask=lesion_mask.copy(),
        histogram_before=h,
        histogram_after=h2,
        cdf_before=cdf,
        cdf_after=cdf2,
        method=chosen,
        parameters=parameters,
        selected_method=chosen,
        blending_alpha=parameters["alpha"],
        selected_reference=ref_id,
        inherited_review=bool(audit or r["review_required"]),
        m3_review=bool(reasons and not (audit or r["review_required"])),
        processing_uncertainty=bool(trials and not picked),
        illumination_metrics=dict(
            before=illumination_range(before), after=illumination_range(after)
        ),
        m1_before=before,
        m1_after=after,
        audit=audit,
        mask_trusted=trusted,
        issues=issues,
        review_required=bool(reasons),
        uncertainty=reasons,
        decision=msg,
        trials=trials,
        leaf_before=pre,
        leaf_after=profile(t, leaf_mask, cfg) if chosen != "identity" else pre,
        preservation=watch,
        recommendations=suggest(after["policy_flags"], bool(reasons)),
        policy_ms=policy_ms,
    )
    if mode == "research":
        result["zones_before"] = zones(y, leaf_mask, lesion_mask)
        result["zones_after"] = (
            zones(t, leaf_mask, lesion_mask) if chosen != "identity" else result["zones_before"]
        )
    result["processing_time_ms"] = 1000 * (perf_counter() - start)
    return result
