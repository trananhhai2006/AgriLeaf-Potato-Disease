"""Định vị thô rồi tinh chỉnh tại độ phân giải gốc. Góc dương ngược kim đồng hồ."""

from functools import lru_cache
import numpy as np
import cv2
from .._image import Image, Mask, check_image
from .template_matching import suppress


@lru_cache(128)
def _warp(data: bytes, shape: tuple, angle: float, scale: float) -> tuple[Image, Mask]:
    t = np.frombuffer(data, np.uint8).reshape(shape)
    h, w = [max(1, round(s * scale)) for s in shape]
    z = cv2.resize(t, (w, h), interpolation=cv2.INTER_LINEAR)
    M = cv2.getRotationMatrix2D(((w - 1) / 2, (h - 1) / 2), angle, 1)
    # Giới hạn trong cửa sổ gốc đã đổi tỷ lệ. Chỉ chấm nếu toàn bộ hỗ trợ nội suy nằm trong mẫu.
    mask = cv2.warpAffine(np.ones((h, w), "float32"), M, (w, h)) > 0.99999
    z = cv2.warpAffine(z, M, (w, h))
    z[~mask] = int(z[mask].mean()) if mask.any() else 0
    z.flags.writeable = mask.flags.writeable = False
    return z, mask


def rotated(t: Image, angle: float, scale: float) -> tuple[Image, Mask]:
    check_image(t)
    if not np.isfinite([angle, scale]).all() or not 0 < scale <= 4:
        raise ValueError("Sai tỷ lệ hoặc góc")
    return _warp(t.tobytes(), t.shape, angle % 360, float(scale))


def repair(y: Image) -> Image:
    """Bản sao chẩn đoán xung mạnh chỉ cho khớp mẫu."""
    m = cv2.medianBlur(y, 3)
    d = cv2.absdiff(y, m)
    bad = (d > 95) & ((y < 6) | (y > 249))
    return np.where(bad, m, y)


def peaks(y: Image, t: Image, mask: Mask | None, opt: dict, robust: bool = True) -> list[dict]:
    """Xếp hạng thô trên ảnh thu nhỏ. Chỉ chấm cuối trên các điểm hợp lệ."""
    check_image(y)
    check_image(t)
    if mask is not None and (mask.shape != y.shape or mask.dtype != bool):
        raise ValueError("Sai mặt nạ")
    if t.std() < 3 or y.max() == y.min() or (mask is not None and not mask.any()):
        return []
    u = repair(y) if robust else y
    step = opt["step"]
    scaled = cv2.resize(
        u, (max(1, y.shape[1] // step), max(1, len(y) // step)), interpolation=cv2.INTER_AREA
    )
    shortlist = []
    for s in opt["scales"]:
        for angle in opt["angles"]:
            target, valid = rotated(t, angle, s)
            h, w = target.shape
            if h > len(y) or w > y.shape[1] or min(h, w) < 6:
                continue
            small = cv2.resize(target, (w // step, h // step), interpolation=cv2.INTER_AREA)
            rough = cv2.matchTemplate(scaled, small, cv2.TM_CCOEFF_NORMED)
            _, high, _, pos = cv2.minMaxLoc(rough)
            for i in range(2):
                if high < 0.25:
                    break
                cx, cy = pos
                shortlist.append((high, s, angle, cx * step, cy * step))
                if i == 0:
                    rough[
                        max(0, cy - h // (2 * step)) : cy + h // (2 * step) + 1,
                        max(0, cx - w // (2 * step)) : cx + w // (2 * step) + 1,
                    ] = -2
                    _, high, _, pos = cv2.minMaxLoc(rough)
    boxes = []
    for high, s, angle, x0, y0 in sorted(shortlist, reverse=True)[: opt["refine"]]:
        ref, valid = rotated(t, angle, s)
        h, w = ref.shape
        x1, y1 = max(0, x0 - step - 1), max(0, y0 - step - 1)
        roi = u[y1 : y0 + h + step + 2, x1 : x0 + w + step + 2]
        # Bỏ mọi điểm đệm khi tính điểm cuối.
        support = valid.astype("uint8")
        if (
            mask is not None
            and mask[y1 : y1 + roi.shape[0], x1 : x1 + roi.shape[1]].sum() < 0.85 * valid.sum()
        ):
            continue
        z = cv2.matchTemplate(roi, ref, cv2.TM_CCOEFF_NORMED, mask=support)
        z[~np.isfinite(z)] = -2
        _, _, _, (i, j) = cv2.minMaxLoc(z)
        x = x1 + i
        v = y1 + j
        if mask is not None and mask[v : v + h, x : x + w][valid].mean() < 0.85:
            continue
        a = u[v : v + h, x : x + w][valid].astype(float)
        b = ref[valid].astype(float)
        if a.std() < 3 or b.std() < 3:
            continue
        co = float((a @ b) / (np.linalg.norm(a) * np.linalg.norm(b)))
        a -= a.mean()
        b -= b.mean()
        zn = float((a @ b) / (np.linalg.norm(a) * np.linalg.norm(b)))
        boxes.append(
            dict(
                x=x,
                y=v,
                width=w,
                height=h,
                scale=s,
                rotation=angle,
                similarity_score=co,
                zncc=zn,
                coarse=high,
            )
        )
    return suppress(boxes, 0.3, top=5)


def decide(boxes: list[dict], opt: dict) -> dict:
    """Tính chênh lệch giữa hai vị trí sau khi loại hộp trùng."""
    valid = [b for b in boxes if b["similarity_score"] >= opt["min_cos"]]
    first = valid[0] if valid else None
    best = first["zncc"] if first else 0.0
    margin = best - valid[1]["zncc"] if len(valid) > 1 else None
    status = "no_match"
    reason = "Không đạt đồng thuận Cosine và ZNCC"
    if best >= opt["threshold"]:
        if margin is not None and margin < opt["margin"]:
            status = "uncertain_match"
            reason = "Hai vị trí có điểm gần nhau"
        else:
            status = "match"
            reason = None
    return dict(
        status=status,
        matches=[first] if status == "match" else [],
        peak_cosine=max((b["similarity_score"] for b in boxes), default=None),
        peak_zncc=best,
        margin=margin,
        reason=reason,
        proposal=first,
    )


def locate(y: Image, t: Image, mask: Mask | None, opt: dict) -> dict:
    return decide(peaks(y, t, mask, opt, opt["repair"]), opt)
