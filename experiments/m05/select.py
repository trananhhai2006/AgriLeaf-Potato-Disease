"""Cho điểm phương án trên xác thực. Chỉ dùng tham chiếu để đo sau khi xử lý."""

import cv2, numpy as np, pandas as pd, json
from time import perf_counter
from modules.m05_core.fourier import forward, invert
from modules.m05_core.spectrum import select
from modules.m05_core.policy import make_mask, reconstruct, strength
from modules.m05_core.filters import transfer
from experiments.m03.evaluate import structural
from .data import subset, load, m, LAB, OUT, write, read, save, CONFIG, sha, M4, SEED
from .scenes import scene

LIMITS = dict(
    edge=0.63,
    texture=0.58,
    delta_ab=2.5,
    delta_e=8.0,
    clip_gain=0.004,
    hue=4.0,
    saturation=17.0,
    halo=8.0,
    border=9.0,
    overshoot=28.0,
    undershoot=28.0,
    attenuation=0.30,
    outside_error=0.04,
)


def validate():
    cv2.setNumThreads(1)
    detector = read(LAB / "detector.json")
    info = pd.read_csv(LAB / "validation.csv").set_index(["image_id", "case"])
    rows = []
    cuts = []
    for i, r in enumerate(subset("validation").itertuples()):
        x, y, a, b, q = load(r)
        for j in (1 + i % 5, 6 + i % 4, 10 + i % 5, 15 + i % 3):
            noisy, truth, _ = scene(x, r.image_id, j)
            g = m.rgb_to_gray(noisy)
            f = forward(g)
            items = select(json.loads(info.at[(r.image_id, j), "peaks"]), detector)

            def score(u):
                err = u.astype(float) - y
                return dict(mae=np.abs(err).mean(), mse=np.mean(err * err), ssim=structural(y, u))

            init = score(g)
            for freq in [0.02, 0.04, 0.08, 0.12, 0.18, 0.25, 0.35]:
                z = invert(f * transfer(g.shape, "gaussian", freq))[0]
                v = np.clip(np.rint(z), 0, 255).astype("uint8")
                cuts.append(
                    dict(
                        image_id=r.image_id,
                        case=j,
                        frequency=freq,
                        baseline=init["mse"],
                        **score(v),
                    )
                )
            if j >= 15:
                continue
            w = strength(noisy, a, b)
            for family in ("ideal", "gaussian", "butterworth"):
                for width in (0.8, 1.5, 2.5):
                    plan = dict(family=family, width=width, order=2)
                    t = perf_counter()
                    if items:
                        h = make_mask(y.shape, items, plan)
                        target = invert(f * h)[0]
                    ms = (perf_counter() - t) * 1000
                    for alpha in (0, 0.1, 0.25, 0.5, 0.75, 1.0):
                        if items and alpha:
                            v = reconstruct(noisy, g, target, w * alpha)
                            metrics = score(m.rgb_to_gray(v))
                        else:
                            metrics = init
                        rows.append(
                            dict(
                                image_id=r.image_id,
                                case=j,
                                **plan,
                                ms=ms,
                                alpha=alpha,
                                **metrics,
                                loss=metrics["mse"] > init["mse"],
                            )
                        )
        if i % 10 == 9:
            print(i + 1, flush=True)
    d = pd.DataFrame(rows)
    write(LAB / "plans.csv", d)
    write(OUT / "cutoff_selection.csv", cuts)
    avg = d.groupby(["family", "width", "order", "alpha"])[
        ["mae", "mse", "ssim", "loss", "ms"]
    ].mean()
    rank = avg.assign(ssim=-avg.ssim).rank().mul([1, 1, 1, 2, 0.1]).sum(axis=1)
    print(avg.loc[rank.nsmallest(5).index])
    family, width, order, alpha = rank.idxmin()
    proposal = dict(family=family, width=float(width), order=int(order), alpha=float(alpha))
    save(LAB / "plan.json", proposal)
    print(proposal)


def freeze():
    d = dict(
        version="1.0",
        seed=SEED,
        m4=read(M4 / "parameters.json")["sha256"],
        detector=read(LAB / "detector.json"),
        notch=read(LAB / "plan.json"),
        limits=read(LAB / "limits.json"),
        source_hash=sha((LAB / "sources.csv").read_bytes()),
        fallback=0.5,
        policy="paired_notch",
    )
    doc = dict(parameters=d, sha256=sha(json.dumps(d, sort_keys=True, allow_nan=False).encode()))
    for path in (CONFIG, LAB / "locked.json"):
        if path.exists() and read(path) != doc:
            raise RuntimeError("Không thay cấu hình đã khóa")
    for path in (CONFIG, LAB / "locked.json", OUT / "parameters.json"):
        save(path, doc)
    print(doc)


if __name__ == "__main__":
    import sys

    if "lock" in sys.argv:
        freeze()
    else:
        validate()
