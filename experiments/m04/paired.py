"""So sánh cùng dữ liệu và cùng phép chấm, chỉ mở ảnh tham chiếu cho bước tính sai số."""

from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
from time import perf_counter
import cv2
import numpy as np
import pandas as pd
from modules.m04_core.policy import choose, blend
from modules.m04_core.evidence import evidence, detect
from modules.m04_core.noise_analysis import analyze, classify
from modules.m04_core.filters import apply
from modules.m04_core.safety import route, propose
from modules.m04_core.config import locked, digest
from .data import ST, read, load, write, m, CONFIG, sha
from .protocol import W, OLD, CASES, SEED, corrupt
from .noise import CASES as PRIOR, degrade
from .evaluate import Score


def variants(x, a, b, info, ev, legacy, cfg, archive):
    d, s, r = info
    old = classify(d, legacy["thresholds"])
    current = detect(ev[0], cfg["evidence"])
    reports = {}

    def get(kind):
        mode = "adaptive" if kind == "uncertain" else "research"
        if mode not in reports:
            reports[mode] = m.assess_quality(x, a, mode, mask_trusted=True)
        return reports[mode]

    yield "identity", x, "identity", {}
    before = get(old)
    orig, prior, *_ = choose(x, a, b, info, legacy, before["policy_flags"]["blur"])
    yield "prior", orig, prior["name"], {}
    view = get(current)
    trace = {}
    res = route(x, a, b, info, ev, cfg, view, view["policy_flags"]["blur"], trace=trace)
    z, p, _, after, _, trials, _, _ = res
    why = sorted({k for item in trials for k in item["reasons"]})
    yield "policy", z, p["name"], dict(
        reason="|".join(why) or ("M1_blur" if view["policy_flags"]["blur"] else current),
        new_flags=sum(
            bool(v) and not view["policy_flags"].get(k) for k, v in after["policy_flags"].items()
        ),
        trials=len(trials),
    )
    if archive:
        return
    # Các nhánh dùng chung mặt nạ, không dùng ảnh đích khi dự đoán.
    estimate = dict(d, sigma=ev[0]["flat"])
    flat = classify(estimate, legacy["thresholds"])
    light = flat if flat != "uncertain" or current != "gaussian" else "gaussian"
    for name, k in [("estimation", flat), ("light", light), ("impulses", current)]:
        val = x
        if k != "uncertain":
            if k in ("random", "mixed", "impulse"):
                bad = (s | r if k == "random" else s) if name != "impulses" else ev[1] | ev[2]
                val = x.copy()
                val[bad] = cv2.medianBlur(x, 3)[bad]
            else:
                val = blend(x, apply(m.rgb_to_gray(x), "gaussian", 3, 0.65), 0.5)
        yield name, val, k, {}
    if current != "uncertain":
        for label, protect, alpha in [
            ("selection", False, 1.0),
            ("texture", True, 1.0),
            ("blend", True, None),
        ]:
            v, params, _ = propose(x, a, b, current, ev, cfg, protect=protect, alpha_override=alpha)
            yield label, v, params["name"], {}
    else:
        for label in ("selection", "texture", "blend"):
            yield label, x, "identity", {}
    yield "safety", trace.get("safe", x), current, {}
    yield "consistency", z if trials and not trials[0]["reasons"] else x, current, {}
    if current == "gaussian":
        v, _, _ = propose(x, a, b, current, ev, cfg, light=True)
        yield "gentle", v, current, {}
    else:
        yield "gentle", x, "identity", {}


def point(arg):
    row, archive = arg
    cv2.setNumThreads(1)
    r = SimpleNamespace(**row)
    cfg = locked()
    old = read(OLD / "parameters.json")["parameters"]
    folder = W / ("regression" if archive else "scores")
    file = folder / (r.image_id + ".csv")

    x, a, b, q = load(r, True)
    assert not q["review_required"] and q["mask_trusted"]
    if not archive:
        assert r.m3_hash == sha(x.tobytes())
    y = m.rgb_to_gray(x)
    rows = []
    for i, (k, s, p) in enumerate(PRIOR if archive else CASES):
        noisy = (degrade if archive else corrupt)(x, r.image_id, k, s, p)
        tag = dict(
            image_id=r.image_id,
            reference_id=r.image_id,
            split="historical" if archive else r.split,
            label=r.label,
            kind=k,
            added=s,
            rate=p,
            case_id=i,
            seed=45604 if archive else SEED,
            config_hash=digest(cfg),
        )
        start = perf_counter()
        info = analyze(m.rgb_to_gray(noisy))
        ev = evidence(noisy, info)
        detection = detect(ev[0], cfg["evidence"])
        tag.update(**ev[0], detected=detection, old_detected=classify(info[0], old["thresholds"]))
        judge = Score(y, noisy, a, b)
        cache = {}

        def log(name, v, choice, extra):
            nonlocal start
            ms = 1000 * (perf_counter() - start)
            key = sha(v.tobytes())
            if key not in cache:
                cache[key] = judge(v)
            rows.append(
                dict(
                    **tag, method=name, chosen=choice, **cache[key], **extra, output_hash=key, ms=ms
                )
            )
            start = perf_counter()

        for out in variants(noisy, a, b, info, ev, old, cfg, archive):
            log(*out)
        if (
            not archive
            and k
            in ("mixed", "random_mix", "jpeg", "blur", "impulse_blur", "enhanced", "post_hist")
            and (s or p)
        ):

            def bf(v):
                return cv2.bilateralFilter(v, 5, 30, 2)

            def med(v):
                return cv2.medianBlur(v, 3)

            selective = noisy.copy()
            bad = ev[1] | ev[2]
            selective[bad] = med(noisy)[bad]
            log(
                "switch_guided",
                blend(selective, apply(m.rgb_to_gray(selective), "guided", 5), 1.0),
                "guided",
                {},
            )
            log("median_bilateral", bf(med(noisy)), "order1", {})
            log("bilateral_median", med(bf(noisy)), "order2", {})
            log("regional", selective, "switch", {})
    write(file, rows)
    return r.image_id


def main():
    assert read(W / "locked.json") == read(CONFIG)
    frames = []
    for arch in (False, True):
        df = pd.read_csv((ST if arch else W) / "sources.csv")
        subset = df[df.split == "held"]
        frames.extend((r, arch) for r in subset.to_dict("records"))
    with ProcessPoolExecutor(2) as pool:
        for i, uid in enumerate(pool.map(point, frames), 1):
            print(i, uid, flush=True)


if __name__ == "__main__":
    main()
