"""Đối chứng màu trên tập hiệu chuẩn và các phép đo bổ sung, không chọn lại chính sách."""

import numpy as np
import pandas as pd
import json
from modules.m05_core.spectrum import select
from modules.m05_core.config import locked
import cv2
from modules.m05_core.fourier import forward, invert
from modules.m05_core.filters import notch, band, transfer
from modules.m05_core.policy import strength, reconstruct, measures
from modules.m05_core.spectrum import describe
from .data import OUT, LAB, M4, m, subset, load, write
from .scenes import scene, byte


def colors():
    rows = []
    for r in subset("calibration").iloc[::7].itertuples():
        x, y, a, b, q = load(r)
        frac = cv2.boxFilter(a.astype("float32"), -1, (64, 64), borderType=cv2.BORDER_CONSTANT)
        cy, cx = np.unravel_index(frac.argmax(), a.shape)
        patch = y[cy - 32 : cy + 32, cx - 32 : cx + 32].astype(float)
        window = np.outer(np.hanning(64), np.hanning(64))
        patch_high = describe(forward((patch - patch.mean()) * window))["high"]
        noisy, truth, _ = scene(x, r.image_id, 3)
        fy, fx, _ = truth[0]
        mask = notch(y.shape, [(fy, fx)], 2.5 / 256)
        for source in ["roundtrip", "achromatic", "red"]:
            z = x.copy()
            if source == "achromatic":
                z = noisy
            if source == "red":
                z[:, :, 0] = noisy[:, :, 0]
            u = m.rgb_to_gray(z)

            def apply(v, h=mask):
                return v.astype(float) if source == "roundtrip" else invert(forward(v) * h)[0]

            t = apply(u)
            variants = {
                "rgb": np.stack([byte(apply(c)) for c in cv2.split(z)], axis=-1),
                "common": reconstruct(z, u, t, 1),
                "regional": reconstruct(z, u, t, strength(z, a, b)),
            }
            for space in ["YCrCb", "LAB"]:
                c = cv2.cvtColor(z, getattr(cv2, "COLOR_RGB2" + space))
                c[..., 0] = byte(apply(c[..., 0]))
                variants[space] = cv2.cvtColor(c, getattr(cv2, "COLOR_" + space + "2RGB"))
            if source != "roundtrip":
                variants["directional"] = reconstruct(
                    z,
                    u,
                    apply(u, band(y.shape, np.hypot(fy, fx), 2.5 / 256, angle=np.arctan2(fy, fx))),
                    1,
                )
                variants["emphasis"] = reconstruct(
                    z, u, apply(u, 1 + 0.15 * transfer(y.shape, "gaussian", 0.18, high=True)), 1
                )
            for method, result in variants.items():
                col, edges, tex, ring = measures(z, u, result, a, b)
                rows.append(
                    dict(
                        image_id=r.image_id,
                        method=method,
                        source=source,
                        leaf_coverage=frac[cy, cx],
                        patch_high=patch_high,
                        gray_mae=np.mean(abs(m.rgb_to_gray(result).astype(float) - y)),
                        rgb_mae=np.mean(abs(result.astype(float) - x)),
                        **col,
                        **edges,
                        **tex,
                        **ring,
                    )
                )
    write(LAB / "color_trials.csv", rows)
    plans = pd.read_csv(LAB / "plans.csv")
    write(
        OUT / "notch_selection.csv",
        plans.groupby(["family", "width", "order", "alpha"])[["mae", "mse", "ssim", "loss", "ms"]]
        .mean()
        .reset_index(),
    )


def audit_ideal():
    """Kiểm tra sửa đối xứng không thay đổi bất kỳ lần đo Ideal nào."""
    validation = pd.read_csv(LAB / "validation.csv").set_index(["image_id", "case"])
    tests = (
        pd.read_csv(LAB / "plans.csv")
        .query("family=='ideal'")
        .drop_duplicates(["image_id", "case", "width"])
    )
    log = []
    for t in tests.itertuples():
        points = select(
            json.loads(validation.at[(t.image_id, t.case), "peaks"]), locked()["detector"]
        )
        log.append((points, t.width))
    for t in pd.read_csv(LAB / "decisions.csv").itertuples():
        log.append((json.loads(t.detected_peaks), 1.5))
    for points, width in log:
        # Chỉ ô sát ngưỡng cắt trong sai số làm tròn mới có thể đổi trạng thái.
        for p in points:
            y, x = np.array([p["fy"], p["fx"]]) * 256
            a, b = np.mgrid[-4:5, -4:5]
            diff = np.abs(np.hypot(a + round(y) - y, b + round(x) - x) - width)
            assert diff.min() > 1e-10
    print("Ideal boundary audit", len(log))


def candidate_timings():
    """Đo riêng đường có ứng viên vì lô thực không có lần lọc nào."""
    from modules.m05_frequency import process_frequency

    rows = []
    for r in subset("calibration").iloc[::7].itertuples():
        x, _, a, b, q = load(r)
        meta = {
            k: q[k]
            for k in (
                "module",
                "version",
                "image_id",
                "config_sha256",
                "review_required",
                "mask_trusted",
                "m5_decision",
                "periodic_noise",
            )
        }
        for j in (2, 3, 5):
            v = process_frequency(scene(x, r.image_id, j)[0], a, b, meta)
            rows.append(
                dict(
                    image_id=r.image_id,
                    case=j,
                    status=v["status"],
                    ms=v["processing_time_ms"],
                    **v["timings"],
                )
            )
    write(LAB / "candidate_timings.csv", rows)


def quality():
    all_rows = []
    for r in pd.read_csv(OUT / "m06_handoff.csv").itertuples():
        before = m.measure(np.load(M4 / r.folder / "04_spatial_clean.npy", allow_pickle=False))
        after = m.measure(np.load(OUT / r.gray_output, allow_pickle=False))
        all_rows.append(
            dict(
                image_id=r.image_id,
                **{"before_" + k: v for k, v in before.items()},
                **{"after_" + k: v for k, v in after.items()},
            )
        )
    write(OUT / "quality_comparison.csv", all_rows)


if __name__ == "__main__":
    cv2.setNumThreads(1)
    audit_ideal()
    colors()
    candidate_timings()
    quality()
