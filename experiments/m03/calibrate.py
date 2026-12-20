"""Hiệu chuẩn trên ảnh cùng nguồn M2, không xem kết quả giữ riêng."""

from hashlib import sha256
import json
from time import perf_counter

import cv2
import numpy as np
import pandas as pd

from modules.m03_core.histogram import distribution, distances
from modules.m03_core.transforms import render, reference
from modules.m03_core.evaluation import compare, span
from modules.m03_core.config import digest
from .data import GOLD, OUT, STUDY, CONFIG, LOCK, legacy_limits, m, load, sources, save, write
from .synthetic import SEED, LEVELS, degrade


def rank(table: pd.DataFrame) -> pd.DataFrame:
    """Xếp hạng không đọc lớp, loại cả hậu kiểm và nguồn ngoài hiệu chuẩn."""
    a = table[
        (table.split == "calibration")
        & (table.clear == True)
        & ~table.audit
        & (table["mask"] == "provisional")
    ].copy()
    if a.empty:
        raise ValueError("Không có ảnh đủ điều kiện")
    # Đồng trọng số theo thứ hạng, không để đơn vị đo quyết định thứ tự.
    central = ["mean", "std", "saturation"]
    score = (a[central] - a[central].median()).abs().rank(pct=True)
    a["rank_score"] = (
        score.sum(axis=1) + a[["stable", "clip", "noise"]].rank(pct=True).sum(axis=1)
    ) / 6
    return a.sort_values(["rank_score", "image_id"])


def calibrate() -> None:
    """Chốt tham số và lưu toàn bộ phép so sánh, không sửa khóa đã tồn tại."""
    cv2.setNumThreads(1)
    df = pd.read_csv(STUDY / "input.csv")
    a = rank(df)
    src = sources().set_index("image_id", drop=False)
    bank = a.head(11)
    lookup = []
    for uid in bank.image_id:
        r = src.loc[uid]
        x, y, mask, _, z = load(r)
        h, p, f = distribution(y, mask)
        lookup.append(h.tolist())
        if uid == bank.iloc[0].image_id:
            if GOLD.exists() and not np.array_equal(m.read_rgb(GOLD), x):
                raise FileExistsError("Không thay ảnh tham chiếu có sẵn")
            if not GOLD.exists() and not cv2.imwrite(str(GOLD), cv2.cvtColor(x, cv2.COLOR_RGB2BGR)):
                raise OSError(GOLD)
            save(
                OUT / "golden_reference.json",
                dict(
                    image_id=uid,
                    source=r.image,
                    folder=r.folder,
                    sha256=sha256(GOLD.read_bytes()).hexdigest(),
                    source_sha256=sha256((m.SOURCE / r.image).read_bytes()).hexdigest(),
                    histogram=h.tolist(),
                    cdf=f.tolist(),
                    m1=z["m1_after"],
                    split=r.split,
                    status="Tham chiếu thuật toán, chưa có xác nhận chuyên gia",
                    criteria="Hạng trung bình của độ lệch trung vị sáng, độ lệch chuẩn, bão hòa và độ nhạy biên, nhiễu, cắt kênh.",
                ),
            )
    write(OUT / "reference_selection.csv", a.assign(selected=a.image_id.isin(bank.image_id)))
    cfg = dict(
        version="1.0",
        seed=SEED,
        bank=lookup,
        bank_ids=bank.image_id.tolist(),
        golden_sha256=sha256(GOLD.read_bytes()).hexdigest(),
        m2_hash=LOCK,
        legacy=legacy_limits(),
        reference="golden",
        strength=0.25,
        feather=6,
        grid=8,
        clip=2.0,
        window=15,
        audit_ids=sorted(df[df.audit].image_id),
        audit_pixels=sorted(df[df.audit].rgb_hash),
        simulations=LEVELS,
    )
    for key in ("mean", "std"):
        cfg[key] = a[key].quantile([0.1, 0.5, 0.9]).tolist()
    candidates = a[~a.image_id.isin(bank.image_id)].sort_values("image_id")
    selected = candidates.sample(32, random_state=SEED)
    trials = []
    measures = []
    for i, uid in enumerate(selected.image_id):
        x, y, mask, b, _ = load(src.loc[uid])
        measures.append(span(y, mask))
        if i >= 12:
            continue
        for kind in ("contrast", "uneven", "shadow", "dark", "bright"):
            z = degrade(x, uid, kind, 1)
            raw = m.rgb_to_gray(z)
            hist = distribution(raw, mask)[1]

            def add(family, method, rule, **kw):
                t = perf_counter()
                xx = render(z, method, rule, mask, b, strength=rule["strength"])
                ms = (perf_counter() - t) * 1000
                d = m.rgb_to_gray(xx)[mask].astype(float) - y[mask]
                trials.append(
                    dict(
                        image_id=uid,
                        kind=kind,
                        family=family,
                        ms=ms,
                        mse=float((d * d).mean()),
                        mae=float(abs(d).mean()),
                        **kw,
                    )
                )

            for mode in ("golden", "median", "robust", "nearest", "mean"):
                ref = reference(lookup, mode, hist)
                add("match", "match", dict(cfg, reference=mode), ref=mode, **distances(hist, ref))
            for grid in (2, 4, 8, 16):
                for clip in (0.5, 1.0, 1.5, 2.0, 3.0, 4.0):
                    add("clahe", "clahe", dict(cfg, grid=grid, clip=clip), grid=grid, clip=clip)
            if i < 4:
                for w in (3, 5, 7, 15, 31):
                    add("window", "local", dict(cfg, window=w), window=w)
    cfg["span"] = np.quantile(measures, [0.1, 0.5, 0.9]).tolist()
    table = pd.DataFrame(trials)
    write(STUDY / "search.csv", table)
    for family, keys in (("match", ["ref"]), ("clahe", ["grid", "clip"]), ("window", ["window"])):
        t = table[table.family == family].groupby(keys)[["mae", "mse"]].mean().reset_index()
        winner = t.loc[t[["mae", "mse"]].rank().mean(axis=1).idxmin()]
        for k in keys:
            cfg["reference" if k == "ref" else k] = (
                str(winner[k])
                if k == "ref"
                else float(winner[k]) if k == "clip" else int(winner[k])
            )
        print(family, winner.to_dict(), flush=True)
    # Mức biến dạng ở các thử nghiệm nhẹ, chặn thêm bằng ngân sách bảo toàn M2.
    checks = []
    for uid in selected.image_id:
        x, y, mask, b, _ = load(src.loc[uid])
        for method in ("match", "clahe"):
            out = render(x, method, cfg, mask, b, strength=cfg["strength"])
            checks.append(dict(image_id=uid, method=method, **compare(x, out, mask, b)))
    checks = pd.DataFrame(checks)
    write(STUDY / "guard_fit.csv", checks)
    upper = {
        "delta_ab": 2.73,
        "clip_gain": 0.005,
        "noise_ratio": 1.32,
        "mad_ratio": 1.32,
        "halo": 25.0,
    }
    cfg["max"] = {k: min(v, float(checks[k].quantile(0.95))) for k, v in upper.items()}
    cfg["min"] = {
        k: max(0.90, float(min(1, checks[k].quantile(0.05))))
        for k in ("edge_ratio", "candidate_edge")
    }
    cfg["calibration_ids"] = selected.image_id.tolist()
    cfg["methods"] = ["equal", "match", "clahe", "leaf_clahe"]
    doc = dict(parameters=cfg, sha256=digest(cfg))
    if CONFIG.exists() and json.loads(CONFIG.read_text()) != doc:
        raise RuntimeError("Cấu hình đã khóa khác lần tái lập")
    save(CONFIG, doc)
    save(OUT / "parameters.json", doc)
    print(doc["sha256"], cfg["bank_ids"][0], cfg["max"], cfg["min"], cfg["span"])


if __name__ == "__main__":
    calibrate()
