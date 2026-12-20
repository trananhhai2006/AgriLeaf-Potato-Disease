"""Hợp đồng M2 chỉ đọc, kiểm kê một lần trước khi hiệu chuẩn."""

from hashlib import sha256
import json
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from modules import m01_quality as m

ROOT = m.ROOT
M2 = ROOT / "outputs/m02"
OUT = ROOT / "outputs/m03"
STUDY = ROOT / "outputs/research/m03"
GOLD = ROOT / "data/golden_ref.png"
CONFIG = ROOT / "configs/m03_histogram.json"
LOCK = json.loads((ROOT / "configs/m02_processing.json").read_text())["sha256"]


def legacy_limits() -> dict:
    """Chỉ đọc số liệu cũ khi thực sự chạy kiểm kê hoặc hiệu chuẩn."""
    return json.loads((m.OUTPUT / "run.json").read_text())["thresholds"]


def save(file: Path, obj: dict) -> None:
    """Xuất UTF-8, cấm NaN. Dùng null cho số đo thiếu."""
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(
        json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf8"
    )


def write(file: Path, rows) -> None:
    """Lưu bảng theo đường dẫn chỉ định."""
    file.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(file, index=False, encoding="utf-8-sig", na_rep="NA")


def sources() -> pd.DataFrame:
    """Một dòng cho cả ba bản của từng ảnh. Kế thừa nhóm gần trùng M2."""
    hand = pd.read_csv(M2 / "m03_handoff.csv")
    audit = pd.read_csv(M2 / "m03_audit.csv")
    origin = pd.read_csv(ROOT / "outputs/research/m02/sources.csv")
    assert (
        len(hand) == hand.image_id.nunique() == 2152
        and len(audit) == audit.image_id.nunique() == 483
    )
    assert set(hand.image_id) >= set(audit.image_id)
    assert set(hand.image) == {p.relative_to(m.SOURCE).as_posix() for p in m.image_paths()}
    assert (hand.image.map(m.image_id) == hand.image_id).all()
    assert set(origin.image_id) == set(hand.image_id)
    src = hand.merge(origin[["image_id", "image", "split", "rgb_sha256"]], validate="1:1")
    assert len(src) == 2152 and src.groupby("rgb_sha256").split.nunique().max() == 1
    split = src.set_index("image_id").split
    for r in pd.read_csv(ROOT / "outputs/research/m02/near_duplicates.csv").itertuples():
        assert split[r.a] == split[r.b]
    src["audit"] = src.image_id.isin(audit.image_id)
    for key in ("dispute", "lost_all"):
        src[key] = src.image_id.isin(audit.loc[audit[key], "image_id"])
    return src


def load(r, *, inspect: bool = False) -> tuple:
    """Đối chiếu RGB, mã ảnh và mặt nạ. Ảnh chồng lớp chỉ kiểm tra định dạng."""
    path = M2 / r.folder
    if path != M2 / "processing" / r.label / r.image_id:
        raise ValueError(r.folder)
    report = json.loads((path / "02_metrics.json").read_text(encoding="utf8"))
    if (
        report["image_id"] != r.image_id
        or report["image"] != r.image
        or report["config_sha256"] != LOCK
        or report["review_required"] != r.review
        or report["mask_reliability"]["status"] != r.mask_status
        or report["gamma"] != r.gamma
    ):
        raise ValueError(r.image_id)

    def png(key):
        a = cv2.imread(str(path / f"02_{key}.png"), cv2.IMREAD_UNCHANGED)
        if a is None or a.dtype != np.uint8 or a.shape[:2] != (256, 256):
            raise ValueError(key)
        if key.endswith("mask"):
            if a.ndim != 2 or not ((a == 0) | (a == 255)).all():
                raise ValueError(key)
            return a == 255
        if a.shape != (256, 256, 3):
            raise ValueError(key)
        return cv2.cvtColor(a, cv2.COLOR_BGR2RGB)

    rgb = png("rgb")
    y = np.load(path / "02_photo.npy", allow_pickle=False)
    a, b = png("leaf_mask"), png("disease_candidate_mask")
    assert y.dtype == np.uint8 and np.array_equal(y, m.rgb_to_gray(rgb)) and not (b & ~a).any()
    assert (a.sum(), b.sum()) == (report["leaf_pixels"], report["lesion_pixels"])
    if inspect:
        png("overlay")
        roi = png("roi_mask")
        assert np.array_equal(roi, (y >= 33) & (y <= 78)) and roi.sum() == report["roi_pixels"]
        source = m.read_rgb(m.SOURCE / r.image)
        assert sha256(source.tobytes()).hexdigest() == r.rgb_sha256
        if r.gamma == 1:
            assert np.array_equal(rgb, source)
        else:
            t = cv2.cvtColor(source, cv2.COLOR_RGB2YCrCb)
            t[..., 0] = np.floor(255 * (t[..., 0] / 255.0) ** r.gamma + 0.5).astype("uint8")
            assert np.array_equal(rgb, cv2.cvtColor(t, cv2.COLOR_YCrCb2RGB))
    report["audit"] = bool(r.audit)
    return rgb, y, a, b, report


def audit() -> None:
    """Kiểm kê lô, chỉ trích đặc trưng tham chiếu trên hiệu chuẩn."""
    cv2.setNumThreads(1)
    rows = sources()
    assert json.loads((M2 / "parameters.json").read_text()) == json.loads(
        (ROOT / "configs/m02_processing.json").read_text()
    )
    assert json.loads((M2 / "verification.json").read_text())["config"] == LOCK
    quality = pd.read_csv(M2 / "quality_comparison.csv")
    stats = pd.read_csv(M2 / "lesion_candidate_statistics.csv")
    ok = stats.label.str.endswith("healthy")
    assert (stats[ok].lesion_pixels > 0).sum() == 9 and (stats[~ok].lesion_pixels > 0).sum() == 1948
    assert np.isclose(stats[ok].severity_pct.mean(), 0.009647630576848582)
    assert (rows.mask_status != "provisional").sum() == 95 and rows.gamma.ne(1).sum() == 83
    assert rows[~rows.label.str.endswith("healthy")].lost_all.sum() == 39
    assert pd.read_csv(ROOT / "outputs/research/m02/paired.csv").comparable.sum() == 99
    assert quality.after_legacy_flag.sum() == 307
    records = []
    for i, r in enumerate(rows.itertuples(), 1):
        x, y, a, b, z = load(r, inspect=True)
        f = z["m1_after"]["policy_flags"]
        d = z["m1_after"]["quality_metrics"]
        item = dict(
            image_id=r.image_id,
            split=r.split,
            audit=r.audit,
            mask=r.mask_status,
            dispute=r.dispute,
            lost_all=r.lost_all,
            api_review=r.review,
            rgb_hash=sha256(x.tobytes()).hexdigest(),
            **{"flag_" + k: v for k, v in f.items()},
        )
        if r.split == "calibration" and not r.audit and a.any():
            roi = y[a]
            inner = cv2.erode(a.astype("uint8"), np.ones((3, 3), np.uint8)).astype(bool)
            h = np.bincount(roi, minlength=256) / roi.size
            v = np.bincount(y[inner], minlength=256) / max(1, inner.sum())
            hsv = cv2.cvtColor(x, cv2.COLOR_RGB2HSV)
            item.update(
                mean=roi.mean(),
                std=roi.std(),
                noise=d["dct_noise"],
                saturation=float(np.median(hsv[..., 1][a])),
                stable=np.abs((h - v).cumsum()).sum(),
                clip=float(((x[a] == 0) | (x[a] == 255)).mean()),
                clear=not any(f.values()),
            )
        records.append(item)
        if i % 500 == 0:
            print(i, flush=True)
    write(STUDY / "optimization/input.csv", records)
    print(rows.groupby("split").audit.agg(["size", "sum"]))


if __name__ == "__main__":
    audit()
