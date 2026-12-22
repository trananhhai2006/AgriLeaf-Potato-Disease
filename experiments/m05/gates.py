"""Chọn giữa hai bộ giới hạn trên xác thực trước khi đánh giá cuối."""

import numpy as np
import cv2, json
import pandas as pd
from modules.m05_core.fourier import forward, invert
from modules.m05_core.policy import make_mask, reconstruct, strength, measures, preservation, veto
from modules.m05_core.spectrum import select
from experiments.m03.evaluate import structural
from .data import subset, load, m, LAB, write, read, save
from .scenes import scene
from .select import LIMITS


def run():
    cv2.setNumThreads(1)
    opt = read(LAB / "detector.json")
    plan = read(LAB / "plan.json")
    v = pd.read_csv(LAB / "validation.csv").set_index(["image_id", "case"])
    policies = [LIMITS, dict(LIMITS, texture=0.75, edge=0.75, halo=5.0, border=6.0, delta_e=6.0)]
    data = []
    for i, r in enumerate(subset("validation").itertuples()):
        x, y, a, b, q = load(r)
        for j in (1 + i % 5, 6 + i % 4, 10 + i % 5):
            noisy, *_ = scene(x, r.image_id, j)
            items = select(json.loads(v.at[(r.image_id, j), "peaks"]), opt)
            if not items:
                continue
            g = m.rgb_to_gray(noisy)
            h = make_mask(g.shape, items, plan)
            f = forward(g)
            target = invert(f * h)[0]
            z = reconstruct(noisy, g, target, plan["alpha"] * strength(noisy, a, b))
            u = m.rgb_to_gray(z)
            metrics = measures(noisy, g, z, a, b)
            spec = preservation(f, forward(u), h, items)
            gain = np.mean((g.astype(float) - y) ** 2) - np.mean((u.astype(float) - y) ** 2)
            for k, limits in enumerate(policies):
                reasons = veto(metrics, spec, limits)
                data.append(
                    dict(
                        image_id=r.image_id,
                        case=j,
                        gate=k,
                        accepted=not reasons,
                        reasons="|".join(reasons),
                        gain=gain,
                        ssim_gain=structural(y, u) - structural(y, g),
                        **spec,
                        **metrics[0],
                        **metrics[1],
                        **metrics[3],
                    )
                )
    d = pd.DataFrame(data)
    write(LAB / "safety_validation.csv", d)
    value = d.accepted * (np.sign(d.gain) + np.sign(d.ssim_gain) - 2 * (d.gain < 0).astype(float))
    scores = value.groupby(d.gate).mean()
    print(scores, d.groupby("gate").accepted.sum())
    pick = int(scores.idxmax())
    save(LAB / "limits.json", policies[pick])


if __name__ == "__main__":
    run()
