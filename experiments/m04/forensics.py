"""Điều tra xung cô lập, đo ngoài bộ chọn và đối chiếu hai chế độ M1."""

import json
import cv2
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from modules.m04_core.evaluation import colors, gradient, structure
from modules.m04_core.noise_analysis import analyze
from .data import ROOT, M2, records, load, write, read, save, m
from .protocol import OLD, W


def run():
    cv2.setNumThreads(1)
    ids = set(pd.read_csv(OLD / "changed_pixels.csv").image_id)
    with (ROOT / "outputs/m01/assessment/reports.jsonl").open(encoding="utf8") as f:
        base = {r["image_id"]: r for r in map(json.loads, f) if r["image_id"] in ids}
    assert len(base) == 2
    df = records()
    rows = []
    for r in df[df.image_id.isin(ids)].itertuples():
        uid = r.image_id
        x, a, b, q = load(r, True)
        t = m.read_rgb(m.SOURCE / r.image)
        u = m.read_rgb(M2 / r.folder / "02_rgb.png")
        z = m.read_rgb(OLD / r.folder / "04_rgb.png")
        v = read(OLD / r.folder / "04_metrics.json")
        y = m.rgb_to_gray(x)
        d, s, rand = analyze(y)
        change = np.any(z != x, 2)
        assert np.array_equal(s | rand, change) and np.array_equal(
            cv2.medianBlur(x, 3)[change], z[change]
        )
        report = {
            "original": base[uid]["policy_flags"],
            "m2": read(M2 / r.folder / "02_metrics.json")["decision"],
            "m3": q["method"],
            "m4": v["decision"],
            "legacy_trials": v["candidate_evaluations"],
        }
        print(
            uid,
            "same raw/M2/M3",
            np.array_equal(t, u),
            np.array_equal(u, x),
            change.sum(),
            int(((x.max(2) == x.min(2)) & change).sum()),
        )
        for mode in ["adaptive", "research"]:
            for stage, img in [("before", x), ("after", z)]:
                p = m.assess_quality(img, a, mode, mask_trusted=True)
                if mode == "research":
                    assert p["policy_flags"] == v["quality_" + stage]["policy_flags"]
                print(mode, stage, p["evidence"]["noise"])
                detail = p["quality_metrics"]
                rows.append(
                    dict(
                        image_id=uid,
                        mode=mode,
                        stage=stage,
                        **p["evidence"]["noise"],
                        **{k: detail.get(k) for k in ["dct_noise", "dct_zero", "patch", "haar"]},
                        changed=change.sum(),
                        in_leaf=(change & a).sum(),
                        gray_changed=((x.max(2) == x.min(2)) & change).sum(),
                        **structure(x, z, a, b, np.zeros_like(a)),
                        **colors(x, z, a, b),
                    )
                )
        save(W / (uid + ".json"), report)

        def tex(v):
            y = m.rgb_to_gray(v).astype("float32")
            return np.sqrt(np.maximum(0, cv2.blur(y * y, (5, 5)) - cv2.blur(y, (5, 5)) ** 2))

        cy, cx = np.unravel_index(cv2.blur(change.astype("float32"), (32, 32)).argmax(), a.shape)
        i, j = np.clip([cy, cx], 24, 232)
        sl = np.s_[i - 24 : i + 24, j - 24 : j + 24]
        fig, axes = plt.subplots(3, 4, figsize=(14, 10))
        for ax, (name, img) in zip(
            axes.flat,
            [
                ("RGB gốc", t),
                ("M2", u),
                ("M3 trước lọc", x),
                ("M4 cũ", z),
                ("Sai khác tuyệt đối", cv2.absdiff(x, z)),
                ("Điểm thay", change),
                ("Độ lệch chuẩn sau − trước", tex(z) - tex(x)),
                ("Phần dư trung vị", cv2.absdiff(y, cv2.medianBlur(y, 3))),
                ("Độ lớn Sobel", gradient(y)),
                ("Trước · vùng 48×48", x[sl]),
                ("Sau · vùng 48×48", z[sl]),
            ],
        ):
            ax.imshow(img, cmap="magma")
            ax.axis("off")
            ax.set_title(name)
        axes[-1, -1].hist(
            [y.ravel(), m.rgb_to_gray(z).ravel()], bins=128, histtype="step", label=["Trước", "Sau"]
        )
        axes[-1, -1].legend()
        fig.suptitle(uid)
        fig.tight_layout()
        fig.savefig(W / (uid + ".png"))
        plt.close(fig)
    write(W / "forensics.csv", rows)


if __name__ == "__main__":
    run()
