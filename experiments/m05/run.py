"""Đọc từng ảnh và xuất bộ dữ liệu M6. Không ghi ngược các mô-đun trước."""

from concurrent.futures import ThreadPoolExecutor
import json
from time import perf_counter
import cv2
import numpy as np
import pandas as pd
import psutil
from modules.m05_frequency import process_frequency
from .data import rows, load, write, read, save, CONFIG, LAB, OUT


def one(r):
    start = perf_counter()
    x, y, a, b, q = load(r)
    io = 1000 * (perf_counter() - start)
    v = process_frequency(x, a, b, q)
    t = perf_counter()
    folder = OUT / r.folder
    folder.mkdir(exist_ok=True, parents=True)
    rgb, gray, pic = [v.pop(k) for k in ("rgb", "gray", "spectrum")]
    np.save(folder / "05_freq_clean.npy", gray, allow_pickle=False)
    for name, img in [("05_rgb.png", rgb[..., ::-1]), ("spectrum.png", pic)]:
        if not cv2.imwrite(str(folder / name), img, [cv2.IMWRITE_PNG_COMPRESSION, 1]):
            raise IOError(name)
    v.update(
        source=r.image,
        m4_hash=r.rgb_sha,
        leaf_hash=r.leaf,
        lesion_hash=r.candidate,
        m4_decision=r.m5_decision,
    )
    save(folder / "05_metrics.json", v)
    write_ms = 1000 * (perf_counter() - t)
    tag = dict(image_id=r.image_id, label=r.label, split=r.split)
    times = dict(
        **tag,
        read_ms=io,
        write_ms=write_ms,
        api_ms=v["processing_time_ms"],
        **v["timings"],
        total_ms=1000 * (perf_counter() - start),
    )
    flags = v["quality_after"]["policy_flags"]
    initial = v["quality_before"]["policy_flags"]
    spectral = v["candidate_evaluations"][-1]["spectral"] if v["status"] == "accepted" else {}
    selected = dict(
        **tag,
        folder=r.folder,
        rgb_output=r.folder + "/05_rgb.png",
        gray_output=r.folder + "/05_freq_clean.npy",
        spectrum_path=r.folder + "/spectrum.png",
        m1_report=r.folder + "/05_metrics.json",
        m4_report=r.m1_report,
        m3_report=r.m3_report,
        leaf_mask=r.leaf_mask,
        lesion_mask=r.lesion_mask,
        m4_decision=r.m5_decision,
        selected_filter=v["selected_filter"],
        cutoff=v["cutoff_frequency"],
        order=v["filter_order"],
        notch=json.dumps(v["filter_parameters"]),
        centers=json.dumps(v["notch_centers"]),
        evidence=json.dumps(v["periodic_noise_evidence"]),
        peak_count=len(v["spectral_peaks"]),
        periodic=v["periodic_noise_detected"],
        prior_periodic=q["periodic_noise"],
        residual_noise=spectral.get("residual"),
        attenuation=spectral.get("attenuation"),
        spatial_residual=r.residual_noise,
        ringing_risk=v["ringing_risk"],
        texture_risk=v["texture_risk"],
        blur=v["blur_warning"],
        jpeg=flags.get("jpeg"),
        noise=flags.get("noise"),
        impulse=flags.get("impulse"),
        edge=v["edge_preservation"]["strong"],
        texture=v["texture_preservation"]["texture"],
        delta_ab=v["color_preservation"]["delta_ab"],
        delta_e=v["color_preservation"]["delta_e"],
        inherited_review=v["inherited_review"],
        review_required=v["review_required"],
        frequency_review=v["frequency_review"],
        spectral_uncertainty=v["spectral_uncertainty"],
        m1_before=any(initial.values()),
        m1_after=any(flags.values()),
        new_flags="|".join(k for k, val in flags.items() if val and not initial.get(k)),
        status=v["status"],
        review_reasons="|".join(v["review_reasons"]),
        rejected="|".join(v["rejection_reasons"]),
        recommendations=" | ".join(v["recommendations"]),
        template_coordinates=json.dumps(q["template_matches"]),
        decision_m6=(
            "review" if v["review_required"] else "assess_blur" if v["blur_warning"] else "preserve"
        ),
    )
    return (
        selected,
        times,
        dict(**tag, **v["spectrum_statistics"], peaks=json.dumps(v["spectral_peaks"])),
        dict(**tag, **v["color_preservation"]),
        dict(**tag, **v["edge_preservation"], **v["texture_preservation"], **v["ringing_metrics"]),
    )


def run():
    cv2.setNumThreads(1)
    assert read(LAB / "locked.json") == read(CONFIG) == read(OUT / "parameters.json")
    assert read(LAB / "inputs.json")["n"] == 2152
    if (OUT / "processing").exists():
        raise FileExistsError("Lô đã có dữ liệu, cần lưu riêng trước khi chạy")
    df = rows()
    results = []
    failures = []
    t = perf_counter()
    with ThreadPoolExecutor(2) as pool:
        futures = [(r.image_id, pool.submit(one, r)) for r in df.itertuples()]
        for i, (uid, task) in enumerate(futures, 1):
            try:
                results.append(task.result())
            except Exception as exc:
                failures.append(dict(image_id=uid, error=repr(exc)))
                if len(failures) <= 3:
                    print(failures[-1], flush=True)
            if i % 200 == 0:
                print(i, round(perf_counter() - t, 2), flush=True)
    if failures:
        write(OUT / "errors.csv", failures)
        raise RuntimeError(f"{len(failures)}/{len(df)} lỗi, xem errors.csv")
    h, bench, stats, color, structure = [pd.DataFrame(t) for t in zip(*results)]
    for title, table in [
        ("m06_handoff", h),
        ("benchmark", bench),
        ("spectrum_statistics", stats),
        ("structure_preservation", structure),
        ("color_preservation", color),
        ("review_queue", h[h.review_required]),
        ("failure_cases", h[h.spectral_uncertainty | h.review_required | h.rejected.ne("")]),
        (
            "filter_selection",
            h[
                [
                    "image_id",
                    "selected_filter",
                    "cutoff",
                    "order",
                    "notch",
                    "centers",
                    "status",
                    "rejected",
                ]
            ],
        ),
        (
            "periodic_noise_detection",
            h[
                [
                    "image_id",
                    "prior_periodic",
                    "periodic",
                    "peak_count",
                    "evidence",
                    "spectral_uncertainty",
                    "residual_noise",
                ]
            ],
        ),
    ]:
        write(OUT / (title + ".csv"), table)
    elapsed = perf_counter() - t
    mem = psutil.Process().memory_info()
    out = dict(
        n=len(h),
        filters=h.selected_filter.value_counts().to_dict(),
        review=int(h.review_required.sum()),
        periodic=int(h.periodic.sum()),
        unusual=int(h.peak_count.gt(0).sum()),
        seconds=elapsed,
        throughput=len(h) / elapsed,
        peak_mib=getattr(mem, "peak_wset", mem.rss) / 2**20,
        threads=1,
        workers=2,
        **{f"p{k}": bench.quantile(k / 100, numeric_only=True).to_dict() for k in (50, 95, 99)},
    )
    save(OUT / "run.json", out)
    print(out)


if __name__ == "__main__":
    run()
