"""Chọn nguồn trước suy giảm, đối chứng độc lập bằng mã M3 tại commit đã nghiệm thu."""

from __future__ import annotations
import io
import json
import subprocess
import sys
import tempfile
import zipfile
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import cv2
import pandas as pd

from .data import ROOT, STUDY, OUT, sources, load, write
from .synthetic import TYPES, degrade

V1 = "1da590ac2d1016d5fcd86ae11322bb12c20684a5"
SEED = 60317
WORK = STUDY / "optimization"
OLD = STUDY / "v1"


def baseline() -> Path:
    return OLD if (OLD / "run.json").exists() else OUT


def select() -> pd.DataFrame:
    """Mỗi tập kế thừa nhóm M2, loại nguồn cũ và các cặp gần trùng đã biết."""
    base = baseline()
    old = set(pd.read_csv(base / "synthetic_evaluation.csv").image_id)
    old.update(pd.read_csv(base / "reference_selection.csv").head(32).image_id)
    old.update(json.loads((base / "parameters.json").read_text())["parameters"]["calibration_ids"])
    pairs = pd.read_csv(ROOT / "outputs/research/m02/near_duplicates.csv")
    old.update(pairs.a)
    old.update(pairs.b)
    pool = sources()
    pool = (
        pool[~pool.image_id.isin(old) & ~pool.audit]
        .sort_values("image_id")
        .drop_duplicates("rgb_sha256")
    )
    rows = []
    for split, n in (("calibration", 50), ("validation", 25), ("held", 25)):
        groups = pool[pool.split == split].groupby("label")
        for label, t in groups:
            size = n // 5 if label.endswith("healthy") else 2 * n // 5
            rows.append(t.sample(size, random_state=SEED))
    d = pd.concat(rows, ignore_index=True)
    assert len(d) == d.image_id.nunique() == d.rgb_sha256.nunique() == 100
    d["prior_usage"] = "PlantVillage/M1/M2/M3"
    return d


def variants(x, uid):
    """Tạo từng biến thể theo hạt giống và mã nguồn trên cùng ba mức cũ."""
    for kind in TYPES:
        for level in range(3):
            yield kind, level + 1, degrade(x, f"{SEED}/{uid}", kind, level)


@lru_cache(maxsize=1)
def frozen():
    """Đọc lại V1 từ Git theo SHA cố định, tách gói khỏi luồng chính."""
    tmp = tempfile.TemporaryDirectory()
    path = Path(tmp.name)
    archive = subprocess.check_output(
        ["git", "archive", "--format=zip", V1, "modules", "configs"], cwd=ROOT
    )
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        z.extractall(path / "_agrileaf_history")
    sys.path.insert(0, str(path))
    try:
        from _agrileaf_history.modules.m03_histogram import process_histogram
    finally:
        sys.path.remove(str(path))
    return process_histogram, tmp


def clean_report(r):
    """Giữ hợp đồng và trạng thái rà soát, bỏ chẩn đoán của ảnh trước suy giảm."""
    return {
        k: r[k]
        for k in (
            "module",
            "version",
            "image_id",
            "config_sha256",
            "leaf_pixels",
            "lesion_pixels",
            "mask_reliability",
            "review_required",
            "audit",
        )
    }


def replay(item):
    cv2.setNumThreads(1)
    r = SimpleNamespace(**item)
    x, y, a, b, q = load(r)
    v1, _ = frozen()
    target = WORK / "baseline" / (r.image_id + ".jsonl")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.with_suffix(".tmp").open("w", encoding="utf8") as f:
        for kind, level, z in variants(x, r.image_id):
            res = v1(z, a, b, clean_report(q), mode="adaptive")
            kept = {
                k: res[k]
                for k in (
                    "method",
                    "decision",
                    "trials",
                    "m1_before",
                    "m1_after",
                    "preservation",
                    "issues",
                    "uncertainty",
                    "processing_time_ms",
                    "review_required",
                )
            }
            if res["method"] == "identity":
                kept["m1_after"] = None
            f.write(
                json.dumps(
                    dict(kind=kind, level=level, **kept), ensure_ascii=False, allow_nan=False
                )
                + "\n"
            )
    target.with_suffix(".tmp").replace(target)
    return r.image_id


def main(stage):
    d = select()
    path = WORK / "sources.csv"
    if not path.exists():
        write(path, d)
    assert pd.read_csv(path).image_id.tolist() == d.image_id.tolist()
    print(d.groupby(["split", "label"]).size(), flush=True)
    if stage == "held":
        check_lock()
    elif stage != "development":
        raise ValueError(stage)
    subset = d[(d.split == "held") == (stage == "held")]
    with ProcessPoolExecutor(2) as pool:
        for i, uid in enumerate(pool.map(replay, subset.to_dict("records")), 1):
            print(i, uid, flush=True)


def check_lock():
    from modules.m03_core.config import checked, PATH

    doc = json.loads(PATH.read_text())
    assert checked(doc)["version"] == "2.0"
    assert doc == json.loads((WORK / "locked.json").read_text())
    return doc["parameters"]


if __name__ == "__main__":
    main(sys.argv[1])
