"""Kiểm tra nhiều tầng. Mọi thay đổi tiềm năng đều phải đối chiếu M1 cùng chế độ."""

from time import perf_counter
import cv2
import numpy as np
from .._image import Image, Mask
from .. import m01_quality as m
from .evaluation import colors, structure, gradient, mean
from .policy import weights, blend
from .filters import apply
from .noise_analysis import analyze
from .evidence import evidence, detect


def compare(before: dict, after: dict) -> dict:
    """Phân biệt cờ đo, cờ điều phối, chuyển ngưỡng và cờ không đo."""
    for k in ("mode", "version", "config_version", "mask_status"):
        if before[k] != after[k]:
            raise ValueError("Phạm vi M1 không đồng nhất")
    a, b = before["policy_flags"], after["policy_flags"]
    old = {k for k in a if a[k]}
    new = {k for k in b if b[k]}
    transitions = {}
    for k in new ^ old:
        if k in before["evidence"]:
            transitions[k] = [view["evidence"][k] for view in (before, after)]
    return dict(
        existing=sorted(old & new),
        new=sorted(new - old),
        resolved=sorted(old - new),
        unmeasured=[k for k in a if a[k] is None or b[k] is None],
        transitions=transitions,
        raw_new=[
            k for k, v in after["quality_flags"].items() if v and not before["quality_flags"].get(k)
        ],
        uncertainty=after["uncertainty"],
    )


def edge_check(x: Image, z: Image, a: Mask) -> dict:
    """Dùng vị trí cố định, kể cả điểm đã sửa. Đo sai lệch hướng, độ liên tục và dịch chuyển."""

    def grad(im):
        y = cv2.blur(m.rgb_to_gray(im), (3, 3))
        dx, dy = [cv2.Sobel(y, cv2.CV_32F, i, j) for i, j in [(1, 0), (0, 1)]]
        return cv2.magnitude(dx, dy), cv2.phase(dx, dy, angleInDegrees=True)

    g, o = grad(x)
    h, p = grad(z)
    low, high = np.percentile(g[a], [50, 90])
    old = a & (g >= max(high, 1))
    new = a & (h >= max(high, 1))
    weak = a & (g >= max(low, 1)) & ~old

    def rate(u, v):
        return float((u & v).sum() / v.sum()) if v.any() else None

    diff = np.abs(o - p) % 180
    dist = cv2.distanceTransform((~new).astype("uint8"), 2, 3)
    linked = cv2.dilate(new.astype("uint8"), np.ones((3, 3), "uint8")) > 0
    return dict(
        strong_retained=rate(new, old),
        weak_retained=rate(h >= low, weak),
        new_edges=rate(~old, new),
        orientation=mean(np.minimum(diff, 180 - diff), old & new),
        displacement=mean(dist, old) if new.any() else None,
        continuity=rate(linked, old),
        lost=rate(~new, old),
    )


def propose(
    x: Image,
    a: Mask,
    b: Mask,
    kind: str,
    ev: tuple,
    cfg: dict,
    *,
    protect: bool = True,
    light: bool = False,
    alpha_override: float | None = None,
) -> tuple:
    e, s, r = ev
    sigma = e["flat"]
    bad = (
        (
            s | r
            if kind == "random" or (kind == "mixed" and e["random_rate"] > 2 * e["salt_rate"])
            else s
        )
        if kind in ("random", "mixed", "impulse")
        else np.zeros_like(a)
    )
    base = x.copy()
    k = 5 if bad.mean() > 0.07 else 3
    if bad.any():
        base[bad] = cv2.medianBlur(x, k)[bad]
    if kind in ("impulse", "random"):
        return base, dict(name="switch", k=k, alpha=1.0), bad
    plan = cfg["plans"]["light" if sigma < 8 else "strong"]
    k = 3 if sigma < 14 else 5 if sigma < 29 else 7
    alpha = plan["alpha"] * (0.5 if light else 1.0) if alpha_override is None else alpha_override
    p = dict(name=plan["name"], k=k, color=max(3, 2 * sigma), space=2, eps=max(1, sigma * sigma))
    filtered = apply(m.rgb_to_gray(base), **p)
    out = blend(base, filtered, alpha * weights(base, a, b) if protect else alpha)
    return out, dict(**p, alpha=alpha, impulse_first=bool(bad.any())), bad


def evaluate(
    x: Image, z: Image, a: Mask, b: Mask, bad: Mask, kind: str, ev: tuple, cfg: dict
) -> tuple:
    """Đo riêng toàn vùng và phần không có xung nghi ngờ."""
    y = m.rgb_to_gray(z)
    post = analyze(y)
    later = evidence(z, post)[0]
    e = ev[0]
    key = {"random": "random_rate", "impulse": "salt_rate"}.get(kind, "flat")
    gain = 1 - later[key] / max(e[key], 1e-8)
    diff = cv2.absdiff(x, z).max(2)
    actual = structure(x, z, a, b, np.zeros_like(a))
    comp = structure(x, z, a, b, bad) if bad.any() else actual
    metrics = dict(
        **colors(x, z, a, b),
        **actual,
        reduction=gain,
        changed=int((diff > 0).sum()),
        changed_leaf=int(((diff > 0) & a).sum()),
        changed_candidate=int(((diff > 0) & b).sum()),
        residual_p95=float(np.percentile(diff, 95)),
        residual_max=int(diff.max()),
        supported_texture=comp["texture_ratio"],
        supported_edge=comp["edge_ratio"],
        **edge_check(x, z, a),
    )
    limits = cfg["safety"]
    reasons = []
    if not metrics["changed"] or gain < limits["min_gain"]:
        reasons.append("no_reduction")
    if kind in ("impulse", "random") and np.any(diff[~bad]):
        reasons.append("unrelated_changes")
    if kind == "mixed" and max(later["random_rate"], later["salt_rate"]) >= max(
        e["random_rate"], e["salt_rate"]
    ):
        reasons.append("residual_impulse")
    for k in ("edge_ratio", "leaf_edge", "candidate_edge", "texture_ratio", "candidate_texture"):
        threshold = limits["edge"] if "edge" in k else limits["texture"]
        if comp[k] is not None and comp[k] < threshold:
            reasons.append(k)
    if not bad.any() and e["flat"] < 8 and actual["texture_ratio"] < limits["light_texture"]:
        reasons.append("fine_structure")
    if actual["dark_change"] and not bad.any():
        reasons.append("dark_change")
    if comp["halo"] is not None and comp["halo"] > cfg["max"]["halo"]:
        reasons.append("halo")
    if metrics["continuity"] is not None and metrics["continuity"] < 0.65 and not bad.any():
        reasons.append("continuity")
    for k, limit in [
        ("clip_gain", cfg["max"]["clip_gain"]),
        ("delta_ab", cfg["max"]["delta_ab"]),
        ("delta_e", limits["max_delta_e"]),
        ("sat_shift", limits["max_saturation"]),
    ]:
        if metrics[k] > limit:
            reasons.append(k)
    if metrics["color_edge"] is not None and metrics["color_edge"] < cfg["min"]["color_edge"]:
        reasons.append("color_edge")
    return metrics, reasons, post[0]


def route(
    x: Image,
    a: Mask,
    b: Mask,
    info: tuple,
    ev: tuple,
    cfg: dict,
    before: dict,
    blocked: bool = False,
    research: bool = False,
    trace: dict | None = None,
) -> tuple:
    """Giới hạn hai ứng viên, không dùng ảnh sạch để xếp hạng."""
    kind = detect(ev[0], cfg["evidence"])
    trials = []
    tm = measure = 0.0
    selected = None
    if not blocked and kind != "uncertain":
        if before["mode"] != "research":
            raise ValueError("Cần đối chiếu M1 nghiên cứu")
        for light in [False, True] if kind in ("gaussian", "mixed") else [False]:
            start = perf_counter()
            z, p, bad = propose(x, a, b, kind, ev, cfg, light=light)
            tm += 1000 * (perf_counter() - start)
            start = perf_counter()
            metrics, reasons, post = evaluate(x, z, a, b, bad, kind, ev, cfg)
            delta = None
            if trace is not None and not light:
                trace["proposed"] = z
            if not reasons:
                after = m.assess_quality(z, a, "research", mask_trusted=True)
                delta = compare(before, after)
                if delta["new"]:
                    reasons.append("new_m1_flags")
                if after["review_required"] and not before["review_required"]:
                    reasons.append("new_review")
                if trace is not None and not light:
                    trace["safe"] = z
            trials.append(dict(parameters=p, metrics=metrics, reasons=reasons, consistency=delta))
            measure += 1000 * (perf_counter() - start)
            if not reasons and selected is None:
                selected = (z, p, post, after, metrics)
                if not research:
                    break
            if "no_reduction" in reasons:
                break
    if selected is None:
        selected = (x.copy(), dict(name="identity", k=1, alpha=0.0), info[0], before, None)
    return (*selected, trials, tm, measure)


def intact_support(x: Image, salt: Mask, isolated: Mask) -> Mask:
    """Kiểm tra cả cụm cực trị gốc, kể cả phần giữa ít lệch trung vị."""
    from .evidence import impulses

    a, b = impulses(x, salt, isolated)
    extreme = (x.max(2) == 0) | (x.min(2) == 255)
    _, index, stats, _ = cv2.connectedComponentsWithStats(
        (extreme | a | b).astype("uint8"), connectivity=8
    )
    return (a | b) & (stats[index, cv2.CC_STAT_AREA] <= 16)


def guarded(
    x: Image, a: Mask, b: Mask, info: tuple, cfg: dict, before: dict, blocked: bool
) -> tuple:
    """Bộ chọn đã nghiệm thu, có quyền phủ quyết độc lập trước khi xuất ảnh."""
    from .policy import choose
    from .noise_analysis import classify

    kind = classify(info[0], cfg["thresholds"])
    z, p, post, trials, tm, measure = choose(x, a, b, info, cfg, blocked)
    accepted = None
    for t in trials:
        t["consistency"] = None
    if p["name"] != "identity":
        if before["mode"] != "research":
            raise ValueError("Phải đối chiếu cùng chế độ nghiên cứu")
        start = perf_counter()
        t = trials[-1]
        salt, isolated = info[1:]
        bad = (
            salt | isolated
            if kind == "random"
            else salt if kind in ("impulse", "mixed") else np.zeros_like(a)
        )
        if bad.any() and (bad & ~intact_support(x, salt, isolated)).any():
            t["reasons"].append("unconfirmed_impulse")
        actual = {**t["metrics"], **structure(x, z, a, b, np.zeros_like(a)), **edge_check(x, z, a)}
        t["full_region"] = actual
        after = m.assess_quality(z, a, "research", mask_trusted=True)
        delta = compare(before, after)
        t["consistency"] = delta
        if delta["new"]:
            t["reasons"].append("new_m1_flags")
        if after["review_required"] and not before["review_required"]:
            t["reasons"].append("new_review")
        if not t["reasons"]:
            accepted = z, p, post, after, actual
        measure += 1000 * (perf_counter() - start)
    if accepted is None:
        accepted = (x.copy(), dict(name="identity", k=1, alpha=0.0), info[0], before, None)
    return (*accepted, trials, tm, measure)
