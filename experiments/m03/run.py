"""Chạy lô từ M2 chỉ đọc, lưu các trường bàn giao và đối chứng."""

from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

import cv2
import numpy as np
import pandas as pd
import psutil

from modules.m03_histogram import process_histogram
from modules.m03_core.config import locked, digest
from modules.m03_core.histogram import summary
from .data import m, OUT, STUDY, legacy_limits, load, sources, save, write


def one(row) -> tuple:
    """Tái sử dụng dữ liệu đã xác minh và đúng mặt nạ M2."""
    t = perf_counter()
    x, y, a, b, z = load(row)
    read_ms = 1000 * (perf_counter() - t)
    r = process_histogram(x, a, b, z, mode="research")
    folder = OUT / "processing" / row.label / row.image_id
    t = perf_counter()
    folder.mkdir(exist_ok=True, parents=True)
    np.save(folder / "03_norm_local.npy", r["gray"], allow_pickle=False)
    if not cv2.imwrite(
        str(folder / "03_rgb.png"),
        cv2.cvtColor(r["rgb"], cv2.COLOR_RGB2BGR),
        [cv2.IMWRITE_PNG_COMPRESSION, 1],
    ):
        raise OSError(folder)
    info = {k: v for k, v in r.items() if not isinstance(v, np.ndarray)}
    info.update(source=row.image, upstream=row.folder, gamma=row.gamma)
    save(folder / "03_metrics.json", info)
    write_ms = 1000 * (perf_counter() - t)
    tags = dict(image_id=row.image_id, label=row.label, split=row.split, method=r["method"])
    qa = dict(
        **tags,
        review=r["review_required"],
        audit=r["audit"],
        tried=len(r["trials"]),
        rejected=any(t["reasons"] for t in r["trials"]),
        decision=r["decision"],
    )
    stats = []
    for key, gray in (("before", y), ("after", r["gray"])):
        report = r["m1_" + key]
        values = report["quality_metrics"]
        qa[key + "_legacy"] = any(m.diagnose(values, locked()["legacy"]).values())
        qa[key + "_policy"] = any(report["policy_flags"].values())
        for k in [
            *m.METRICS,
            "lap",
            "ten",
            "rms",
            "noise_flat",
            "dct_noise",
            "black",
            "white",
            "illumination",
            "cast_center",
        ]:
            qa[key + "_" + k] = values.get(k)
        qa.update({key + "_" + k: v for k, v in r["zones_" + key].items()})
        for scope, mask in [("global", None), ("leaf", a), ("candidate", b), ("other", a & ~b)]:
            values = r["leaf_" + key] if scope == "leaf" else summary(gray, mask)
            stats.append(dict(**tags, stage=key, scope=scope, trusted=r["mask_trusted"], **values))
    flags = r["m1_after"]["policy_flags"]
    hand = dict(
        **tags,
        image=row.image,
        folder=folder.relative_to(OUT).as_posix(),
        m02_folder=row.folder,
        alpha=r["blending_alpha"],
        reference_id=r["selected_reference"],
        inherited_review=r["inherited_review"],
        m3_review=r["m3_review"],
        processing_uncertainty=r["processing_uncertainty"],
        **{
            k: r["preservation"][k]
            for k in (
                "noise_ratio",
                "mad_ratio",
                "haar_ratio",
                "edge_ratio",
                "candidate_edge",
                "dark_change",
            )
        },
        mask_status=row.mask_status,
        gamma=row.gamma,
        review=r["review_required"],
        audit=row.audit,
        **{k: flags[k] for k in ("noise", "impulse", "jpeg", "blur", "clipping", "uneven")},
        mixed=sum(
            bool(flags[k]) for k in ("noise", "impulse", "jpeg", "blur", "dark", "bright", "uneven")
        )
        > 1,
        advice=" | ".join(r["recommendations"]),
        reason=" | ".join(r["uncertainty"]),
    )
    watch = dict(**tags, **r["preservation"])
    times = dict(
        **tags,
        read_ms=read_ms,
        write_ms=write_ms,
        api_ms=r["processing_time_ms"],
        policy_ms=r["policy_ms"],
        total_ms=1000 * (perf_counter() - t) + read_ms + r["processing_time_ms"],
    )
    failed = [
        dict(**tags, trial=t["method"], reason="|".join(t["reasons"]))
        for t in r["trials"]
        if t["reasons"]
    ]
    if r["review_required"] or (r["trials"] and r["method"] == "identity"):
        failed.append(dict(**tags, trial="policy", reason=hand["reason"] or "no_accepted_gain"))
    return qa, hand, watch, times, stats, failed


def run(workers: int = 2) -> None:
    """Duy trì tối đa hai ảnh đang tính, một luồng OpenCV mỗi lượt."""
    if workers not in (1, 2):
        raise ValueError("Chỉ dùng một hoặc hai luồng")
    cv2.setNumThreads(1)
    rows = sources()
    cfg = locked()
    if legacy_limits() != cfg["legacy"]:
        raise ValueError("Ngưỡng M1 đã thay đổi")
    if set(rows[rows.audit].image_id) != set(cfg["audit_ids"]):
        raise ValueError("Danh sách hậu kiểm đã đổi")
    if (
        not (STUDY / "v1" / "run.json").exists()
        or not (STUDY / "optimization" / "locked.json").exists()
    ):
        raise RuntimeError("Cần bản đối chứng và cấu hình đã khóa")
    save(OUT / "parameters.json", dict(parameters=cfg, sha256=digest(cfg)))
    start = perf_counter()
    all_rows = []
    with ThreadPoolExecutor(workers) as pool:
        for i, result in enumerate(pool.map(one, rows.itertuples()), 1):
            all_rows.append(result)
            if i % 250 == 0:
                print(i, round(perf_counter() - start, 2), flush=True)
    qa, hand, watch, times = [pd.DataFrame(d) for d in list(zip(*all_rows))[:4]]
    assert (
        len(qa) == 2152
        and (qa.loc[qa.audit, "method"] == "identity").all()
        and qa.loc[qa.audit, "review"].all()
    )
    write(OUT / "quality_comparison.csv", qa)
    write(OUT / "m04_handoff.csv", hand)
    write(OUT / "review_queue.csv", hand[hand.review])
    write(OUT / "color_preservation.csv", watch)
    write(
        OUT / "noise_amplification.csv",
        watch[
            [
                "image_id",
                "label",
                "split",
                "method",
                "mad_before",
                "mad_after",
                "energy_before",
                "energy_after",
                "noise_ratio",
                "mad_ratio",
                "gradient_ratio",
                "edge_ratio",
            ]
        ],
    )
    write(OUT / "benchmark.csv", times)
    write(OUT / "histogram_statistics.csv", [entry for row in all_rows for entry in row[4]])
    write(STUDY / "optimization/rejected.csv", [entry for row in all_rows for entry in row[5]])
    elapsed = perf_counter() - start
    mem = psutil.Process().memory_info()
    report = dict(
        images=len(rows),
        workers=workers,
        cv_threads=cv2.getNumThreads(),
        seconds=elapsed,
        throughput=len(rows) / elapsed,
        peak_mib=getattr(mem, "peak_wset", mem.rss) / 2**20,
        median=times.select_dtypes("number").median().to_dict(),
        p95=times.select_dtypes("number").quantile(0.95).to_dict(),
        config=digest(cfg),
        methods=qa.method.value_counts().to_dict(),
        review=int(qa.review.sum()),
        before=int(qa.before_legacy.sum()),
        after=int(qa.after_legacy.sum()),
    )
    save(OUT / "run.json", report)
    print(report)


if __name__ == "__main__":
    run()
