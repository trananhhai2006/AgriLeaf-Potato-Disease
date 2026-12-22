"""Chỉ đọc M3, giữ toàn bộ định danh và trạng thái rà soát."""

from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
import cv2
import json
import numpy as np
import pandas as pd
import psutil
from modules.m04_spatial_filter import process_spatial
from modules.m04_core.config import locked, template, digest
from modules.m04_core.rotation import rotated
from .data import load, records, write, save, read, CONFIG, OUT, ST, sha


def one(r):
    t = perf_counter()
    x, a, b, meta = load(r)
    io = (perf_counter() - t) * 1000
    o = process_spatial(x, a, b, meta)
    start = perf_counter()
    folder = OUT / r.folder
    folder.mkdir(parents=True, exist_ok=True)
    y = o.pop("gray")
    rgb = o.pop("rgb")
    np.save(folder / "04_spatial_clean.npy", y, allow_pickle=False)
    if not cv2.imwrite(
        str(folder / "04_rgb.png"), rgb[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1]
    ):
        raise IOError(folder)
    o.update(
        source=r.image,
        m03_folder=r.folder,
        m02_folder=r.m02_folder,
        upstream_method=r.method,
        upstream_hash=sha(x.tobytes()),
    )
    save(folder / "04_metrics.json", o)
    write_ms = (perf_counter() - start) * 1000
    tag = dict(image_id=r.image_id, split=r.split, label=r.label)
    noise = dict(
        **tag, **o["noise_estimate"], **{"after_" + k: v for k, v in o["residual_noise"].items()}
    )
    time = dict(
        **tag,
        read_ms=io,
        write_ms=write_ms,
        api_ms=o["processing_time_ms"],
        **o["timings"],
        total_ms=(perf_counter() - t) * 1000,
    )
    flags = o["quality_after"]["policy_flags"]
    p = o["selected_parameters"]
    row = dict(
        **tag,
        image=r.image,
        folder=r.folder,
        m03_folder=r.folder,
        m02_folder=r.m02_folder,
        m3_method=r.method,
        m1_report=r.folder + "/04_metrics.json",
        m3_report=r.folder + "/03_metrics.json",
        leaf_mask=r.m02_folder + "/02_leaf_mask.png",
        lesion_mask=r.m02_folder + "/02_disease_candidate_mask.png",
        filter=o["selected_filter"],
        kernel=p["k"],
        sigma=p.get("sigma"),
        parameters=json.dumps(p, sort_keys=True),
        alpha=p["alpha"],
        noise_type=o["noise_type"],
        filter_policy=o["filter_policy"],
        diagnostic_noise_type=o["diagnostic_noise_type"],
        noise_estimate=noise["flat_sigma"],
        dct_global=noise["sigma"],
        rgb_output=r.folder + "/04_rgb.png",
        gray_output=r.folder + "/04_spatial_clean.npy",
        cross_module_conflict=o["cross_module_conflict"],
        prior_conflict=o["prior_conflict"],
        review_reasons="|".join(o["review_reasons"]),
        inspect_before_m5=o["review_required"],
        texture_uncertainty=o["texture_uncertainty"],
        texture_ratio=o["texture_preservation"]["texture_ratio"],
        delta_ab=o["color_preservation"]["delta_ab"],
        delta_e=o["color_preservation"]["delta_e"],
        new_flags="|".join(o["new_quality_flags"]),
        resolved_flags="|".join(o["cross_module_consistency"]["resolved"]),
        safety_status=o["status"],
        n_candidates=len(o["candidate_evaluations"]),
        m5_decision="review" if o["review_required"] else "insufficient_evidence",
        **o["structure_preservation"],
        residual_noise=noise["after_flat_sigma"],
        impulse_rate=noise["extreme"],
        periodic_noise=None,
        m1_before=any(o["quality_before"]["policy_flags"].values()),
        m1_after=any(flags.values()),
        blur=flags.get("blur"),
        jpeg=flags.get("jpeg"),
        mixed=r.mixed,
        clipping=flags.get("clipping"),
        edge_ratio=o["edge_preservation"]["edge_ratio"],
        **{
            k: o[k]
            for k in (
                "inherited_review",
                "m4_review",
                "review_required",
                "processing_uncertainty",
                "upstream_uncertainty",
                "noise_uncertainty",
                "template_uncertainty",
                "mask_trusted",
                "template_status",
                "decision",
            )
        },
        recommendations=" | ".join(o["recommendations"]),
        rejections="|".join(o["rejection_reasons"]),
    )
    loc = dict(
        **tag,
        status=o["template_status"],
        score=o["template_similarity"],
        peak_zncc=o["template_zncc"],
        **(o["template_matches"][0] if o["template_matches"] else {}),
    )
    return (
        row,
        noise,
        loc,
        time,
        dict(**tag, **o["color_preservation"]),
        dict(**tag, **o["texture_preservation"], **o["edge_preservation"]),
    )


def drawings(h):
    t = template()
    for r in (
        pd.concat([h.groupby("template_status").head(2), h.groupby("filter").head(1)])
        .drop_duplicates("image_id")
        .itertuples()
    ):
        folder = OUT / r.folder
        y = np.load(folder / "04_spatial_clean.npy", allow_pickle=False)
        boxes = read(folder / "04_metrics.json")["template_matches"]
        scale = boxes[0]["scale"] if boxes else 1.0
        ref, mask = rotated(t, boxes[0]["rotation"] if boxes else 0, scale)
        s = cv2.matchTemplate(y, ref, cv2.TM_CCORR_NORMED, mask=mask.astype("uint8"))
        s[~np.isfinite(s)] = 0
        np.save(folder / "cosine.npy", s, allow_pickle=False)
        heat = cv2.applyColorMap(np.uint8(np.clip(s, 0, 1) * 255), cv2.COLORMAP_VIRIDIS)
        canvas = cv2.imread(str(folder / "04_rgb.png"))
        for z in boxes:
            x, j = z["x"], z["y"]
            cv2.rectangle(
                canvas, (x, j), (x + z["width"] - 1, j + z["height"] - 1), (240, 80, 255), 1
            )
        cv2.imwrite(str(folder / "matches.png"), np.hstack([canvas, cv2.resize(heat, (256, 256))]))


def run():
    cv2.setNumThreads(1)
    assert read(CONFIG) == read(ST / "locked.json")
    if (OUT / "processing").exists():
        raise FileExistsError("Cần lưu lô cũ trước khi chạy lại")
    cfg = locked()
    template()
    df = records()
    start = perf_counter()
    data = []
    with ThreadPoolExecutor(2) as pool:
        for i, result in enumerate(pool.map(one, df.itertuples()), 1):
            data.append(result)
            if i % 250 == 0:
                print(i, round(perf_counter() - start, 2), flush=True)
    tables = [pd.DataFrame(t) for t in zip(*data)]
    hand, noise, loc, times, color, edge = tables
    for table, name in zip(
        tables,
        [
            "m05_handoff",
            "noise_statistics",
            "template_matching",
            "benchmark",
            "color_preservation",
            "structure_preservation",
        ],
    ):
        write(OUT / (name + ".csv"), table)
    write(
        OUT / "filter_selection.csv",
        hand[["image_id", "filter", "kernel", "parameters", "alpha", "decision", "rejections"]],
    )
    write(OUT / "review_queue.csv", hand[hand.review_required])
    write(
        OUT / "failure_cases.csv",
        hand[hand.processing_uncertainty | hand.review_required | hand.rejections.ne("")],
    )
    write(OUT / "cross_module_conflicts.csv", hand[hand.cross_module_conflict])
    write(
        OUT / "safety_gate_results.csv",
        hand[
            [
                "image_id",
                "safety_status",
                "n_candidates",
                "new_flags",
                "resolved_flags",
                "rejections",
                "review_reasons",
            ]
        ],
    )
    write(
        OUT / "edge_preservation.csv",
        hand[
            [
                "image_id",
                "edge_ratio",
                "continuity",
                "orientation",
                "new_edges",
                "lost",
                "displacement",
                "weak_retained",
                "strong_retained",
            ]
        ],
    )
    write(
        OUT / "texture_preservation.csv",
        edge[
            [
                "image_id",
                "texture_ratio",
                "candidate_texture",
                "flat_before",
                "flat_after",
                "dark_change",
            ]
        ],
    )
    save(OUT / "parameters.json", read(CONFIG))
    sec = perf_counter() - start
    mem = psutil.Process().memory_info()
    summary = dict(
        n=len(hand),
        seconds=sec,
        throughput=len(hand) / sec,
        peak_mib=getattr(mem, "peak_wset", mem.rss) / 2**20,
        workers=2,
        threads=cv2.getNumThreads(),
        filters=hand["filter"].value_counts().to_dict(),
        types=hand.noise_type.value_counts().to_dict(),
        inherited=int(hand.inherited_review.sum()),
        review=int(hand.review_required.sum()),
        matches=int(loc.status.eq("match").sum()),
        p50=times.median(numeric_only=True).to_dict(),
        p99=times.quantile(0.99, numeric_only=True).to_dict(),
        p95=times.quantile(0.95, numeric_only=True).to_dict(),
        config=digest(cfg),
    )
    save(OUT / "run.json", summary)
    print(summary, flush=True)
    drawings(hand)


if __name__ == "__main__":
    run()
