"""M2 – hiệu chỉnh quang học, cắt lớp và ước lượng vùng nghi tổn thương."""
from __future__ import annotations

from hashlib import sha256
from time import perf_counter
from typing import Literal

import numpy as np

from . import m01_quality as m
from ._image import Image, Mask, check_image
from .m02_core import correction, leaf, lesions
from .m02_core.config import choose, digest
# Tên tương thích với bài thực hành và kiểm thử toán học.
from .m02_core.point_operations import (
    GAMMAS, _byte, negative, logarithm, gamma_correct, endpoints, stretch,
    slicing, make_lut, apply_lut, rgb_gamma, otsu, clean, leaf_mask,
    candidate_mask, severity, overlay,
)

__all__ = ["process_image"]


def process_image(image: Image, mode: Literal["adaptive", "research"] = "adaptive",
                  config: dict | None = None, *, image_id: str | None = None) -> dict:
    """Xử lý một ảnh RGB uint8, tối thiểu 8 × 8. Không ghi tệp, không sửa đầu vào.

    adaptive dùng M1 thích ứng và xác nhận ứng viên bằng M1 nghiên cứu.
    research luôn tính thêm hồ sơ vùng lá. image_id chỉ dùng khi trả kết quả.
    Các mặt nạ có kiểu bool. Tỷ lệ bằng None nếu mặt nạ chưa đáng tin.
    """
    start = perf_counter()
    check_image(image, rgb=True)
    if min(image.shape[:2]) < 8 or mode not in ("adaptive", "research"):
        raise ValueError("Cần ảnh ít nhất 8 × 8 và chế độ adaptive hoặc research")
    if image_id is not None and (not isinstance(image_id, str) or not image_id):
        raise ValueError("Mã ảnh phải là chuỗi khác rỗng")
    cfg = choose(config)
    uid = image_id or sha256(image.tobytes()).hexdigest()[:16]
    initial = m.assess_quality(image, mode="adaptive")
    t1 = perf_counter()
    y = m.rgb_to_gray(image)
    mask = leaf.segment(image, cfg["leaf"])
    reliability = leaf.reliability(image, y, mask, cfg)
    method = cfg["leaf"]["method"]
    if cfg["fallback"]:
        mask, reliability, method = leaf.fallback(image, y, mask, reliability, cfg)
    valid = reliability["status"] == "provisional"
    t2 = perf_counter()
    trials = correction.candidates(y, mask, cfg)
    proposal = correction.propose(trials, cfg) if valid else 1.
    flags = initial["policy_flags"]
    detailed = (mode == "research" or proposal != 1 or initial["review_required"] or
                any(flags[k] for k in ("noise", "impulse", "blur")))
    # Mã M1 của 116 mặt nạ cũ không được dùng để đánh rớt mặt nạ mới.
    before = (m.assess_quality(image, mask, "research", mask_trusted=valid)
              if detailed else initial)
    gamma, corrected, after = 1., image.copy(), before
    rejected, metrics = [], {}
    if proposal != 1:
        candidate = correction.correct(image, proposal, cfg["space"])
        trial = m.assess_quality(candidate, mask, "research", mask_trusted=valid)
        rule = dict(cfg, leaf=dict(method="v1", size=5)) if method == "v1" else cfg
        metrics, rejected = correction.assess_candidate(image, candidate, mask, rule, before, trial)
        if not rejected:
            gamma, corrected, after = proposal, candidate, trial
    photo = m.rgb_to_gray(corrected) if gamma != 1 else y
    roi = slicing(photo, *cfg["bounds"]) == 255
    t3 = perf_counter()
    # Quyết định màu luôn dùng RGB gốc để tránh tạo ứng viên do Gamma.
    lesion, removed = lesions.detect(image, y, mask, cfg["lesion"])
    estimate = severity(mask, lesion) if valid else None
    groups = lesions.regions(lesion)
    marked = overlay(corrected, mask, lesion)
    t4 = perf_counter()
    reasons = list(reliability["reasons"])
    if not valid:
        reasons.append("Chưa xác nhận vùng lá, giữ ảnh gốc và để trống tỷ lệ")
    if rejected:
        reasons.append("Ứng viên không qua kiểm tra bảo toàn")
    if after["review_required"]:
        reasons.extend(after["uncertainty"]["reasons"] or ["M1 yêu cầu xem lại"])
    review = bool(reasons)
    suggestion = ("review" if review else "local_check" if after["policy_flags"]["uneven"]
                  else "contrast_check" if after["policy_flags"]["low_contrast"] else "keep")
    return dict(module="M2", version=cfg["version"], mode=mode, image_id=uid,
                config_sha256=digest(cfg), rgb=corrected, gray=photo, gamma=gamma, proposal=proposal,
                roi_mask=roi, leaf_mask=mask, lesion_mask=lesion, overlay=marked,
                leaf_pixels=int(mask.sum()), lesion_pixels=int(lesion.sum()), roi_pixels=int(roi.sum()),
                severity_pct=estimate, estimate_only=True, regions=groups, removed=removed,
                leaf_method=method, mask_reliability=reliability, m1_before=before, m1_after=after,
                screening=initial["policy_flags"], gamma_trials=trials, proposal_metrics=metrics,
                rejection=rejected, uncertainty=reasons, review_required=review,
                decision=("Hiệu chỉnh đã qua kiểm tra" if gamma != 1 else
                          "Không đủ bằng chứng để hiệu chỉnh" if valid else "Mặt nạ chưa đáng tin"),
                recommendations=after["recommendations"], m03=suggestion,
                times_ms=dict(m1_initial=(t1-start)*1000, leaf=(t2-t1)*1000,
                              correction=(t3-t2)*1000, lesion=(t4-t3)*1000),
                processing_time_ms=(perf_counter()-start)*1000)
