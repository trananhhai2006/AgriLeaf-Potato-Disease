"""Đọc lại báo cáo và tái tính chỉ số kiểm chứng từ bảng đặc trưng đã khóa."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules import m01_quality as m
from modules.m01_core import config
from modules.m01_core.mask_quality import image_id
from experiments.m01.calibration import binary, read_locked
from experiments.m01.variants import TYPES, truth
from experiments.m01.run import OUT

ARCHIVE = m.ROOT / "outputs/research/m01/v21"


def synthetic(p: dict) -> int:
    """Đối chiếu dự đoán, nhãn can thiệp, ma trận nhầm lẫn và hai diện tích."""
    def read(name: str) -> pd.DataFrame:
        return pd.read_csv(ARCHIVE / (name + ".csv"))

    keys = ["image_id", "kind", "level"]
    a = pd.concat([read(k + "_hold").assign(cohort=k) for k in ("new", "legacy")],
                  ignore_index=True).merge(read("spatial_hold"), on=keys, validate="one_to_one")
    design = p["design"]
    assert not set(design["fit"] + design["previous_fit"]) & set(a.image_id)
    assert set(a.image_id) == set(design["hold"] + design["previous_hold"])
    pred = read("predictions").set_index(keys).loc[pd.MultiIndex.from_frame(a[keys])].reset_index()
    assert len(pred) == len(a) == 5616
    for issue in TYPES:
        assert (pred[issue] == a.kind.map(lambda k: issue in truth(k))).all()
    mixed = a.kind.map(lambda k: len(truth(k)) > 1)
    legacy = a.cohort == "legacy"
    scopes = dict(legacy_single=legacy & ~mixed, legacy_all=legacy, new_single=~legacy & ~mixed,
                  new_mixed=~legacy & mixed, new_all=~legacy)
    checks = 0
    gate = p["gate"]
    branch = ((a.dct_zero < gate["dct_zero"]) & (a.dct_noise > gate["dct_noise"]) &
              (a.impulse_joint < gate["impulse_joint"]))
    for row in read("synthetic_validation").itertuples():
        if row.mode not in ("adaptive", "research") or row.issue not in config.ISSUES:
            continue
        def risk(method: str) -> np.ndarray:
            model = p["models"][row.issue][method]
            cols = model["keys"]
            return config.predict(config.transform(a[cols].to_numpy(float), cols), model) - model["cut"]
        score = risk(p["chosen"][row.issue][row.mode])
        if row.mode == "adaptive" and row.issue == "noise":
            score[branch] = risk("band")[branch]
        use = scopes[row.scope]
        guess = pred[row.mode + "_" + row.issue]
        assert (guess == (score > 0)).all()
        actual = binary(pred[row.issue][use], guess[use], score[use])
        assert row.n == use.sum()
        for key, value in actual.items():
            expected = getattr(row, key)
            if value is None:
                assert pd.isna(expected)
            else:
                assert abs(value - expected) <= 1e-12, (row.scope, row.mode, row.issue, key)
        checks += 1
    assert checks >= 48
    return checks


def verify() -> dict:
    """So sánh từng trường báo cáo, loại duy nhất thời gian phụ thuộc máy."""
    p = read_locked(ARCHIVE)
    cfg = config.portable()
    assert cfg["study_lock"] == sha256((ARCHIVE / "parameters.json").read_bytes()).hexdigest()
    # Gói triển khai chỉ chứa mô hình đã chọn và các mốc đang dùng.
    def check_subset(subset: object, full: object) -> None:
        if isinstance(subset, dict):
            assert isinstance(full, dict) and subset.keys() <= full.keys()
            for key in subset:
                check_subset(subset[key], full[key])
        else:
            assert subset == full
    check_subset({k: v for k, v in cfg.items() if k != "study_lock"}, p)
    frames = pd.read_csv(OUT / "quality_metrics.csv").set_index("image_id")
    assert frames.index.is_unique
    old = pd.read_csv(m.OUTPUT / "quality.csv", converters={k: float for k in m.METRICS})
    names = {f.relative_to(m.SOURCE).as_posix() for f in m.image_paths()}
    assert len(frames) == len(names) == len(old) == 2152 and set(frames.image) == names == set(old.image)
    old = old.set_index("image")
    seen, disagreement, plans = set(), 0, []
    with (ARCHIVE / "reports.jsonl").open(encoding="utf8") as f:
        before = {r["image_id"]: r for r in map(json.loads, f)}
    with (OUT / "reports.jsonl").open(encoding="utf8") as f:
        for report in map(json.loads, f):
            json.dumps(report, allow_nan=False)
            uid = report["image_id"]
            name = frames.at[uid, "image"]
            assert uid not in seen and uid == image_id(name)
            seen.add(uid)
            ref = before.pop(uid)
            assert report.pop("processing_time_ms") > 0
            ref.pop("processing_time_ms")
            assert report == ref, uid
            for key in m.METRICS:
                assert abs(report["quality_metrics"][key] - old.at[name, key]) <= 1e-12
            for key, value in report["quality_flags"].items():
                assert frames.at[uid, "flag_" + key] == value
            assert report["recommendations"] and report["review_required"] == frames.at[uid, "review"]
            for step in report["recommendations"]:
                assert step["executed"] is False
                plans.append(dict(image_id=uid, **step))
            if report["quality_flags"]["blur"] != (report["degradation_scores"]["blur_v2"] > p["previous"]["cuts"]["E"]):
                assert report["review_required"] and report["uncertainty"]["status"] == "Uncertain"
                disagreement += 1
    assert not before and len(seen) == len(frames)
    pd.testing.assert_frame_equal(pd.DataFrame(plans), pd.read_csv(OUT / "recommendations.csv"))
    for file, key in [("review_queue", "review"), ("m02_handoff", "flag_mask")]:
        assert set(pd.read_csv(OUT / (file + ".csv")).image_id) == set(frames.index[frames[key]])
    return dict(identical_reports=len(seen), blur_disagreements=disagreement,
                synthetic_comparisons=synthetic(p), study_lock=cfg["study_lock"],
                jpeg=int(frames.flag_jpeg.sum()), review_jpeg=int(frames.policy_jpeg.sum()),
                mask=int(frames.flag_mask.sum()), review=int(frames.review.sum()), keep=int(frames.keep.sum()))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Cần bật kiểm tra assert")
    result = verify()
    (OUT / "verification.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    print(result)
