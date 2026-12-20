"""Nghiệm thu trên dữ liệu cục bộ sau khi chạy M2. Chạy từ thư mục gốc."""

import hashlib
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules import m01_quality as m
from experiments.m02 import baseline as ex
from modules import m02_point_piecewise as p


def digest(paths: list[Path]) -> str:
    """Băm lần lượt các mã SHA-256 nhị phân theo thứ tự đường dẫn."""
    h = hashlib.sha256()
    for f in sorted(paths):
        h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def verify() -> None:
    """Kiểm tra mọi bộ đầu ra, các bảng tổng hợp và định danh đầu vào."""
    start = perf_counter()
    df, limits = ex.inputs()
    run = json.loads((ex.OUT / "run.json").read_text(encoding="utf8"))
    config = run["params"]
    assert limits == config["thresholds"] and len(df) == run["images"] == 2152
    quality = pd.read_csv(ex.OUT / "quality_comparison.csv")
    roi = pd.read_csv(ex.OUT / "roi_statistics.csv").set_index("image")
    gamma = pd.read_csv(ex.OUT / "gamma_experiments.csv")
    assert set(roi.index) == set(quality.image) == set(gamma.image) == set(df.image)
    assert roi.index.is_unique and not quality.duplicated(["image", "method"]).any()
    assert (quality.groupby("image").size() == 23).all()
    assert (gamma.groupby("image").gamma.nunique() == 10).all()
    assert set(gamma.gamma) == set(p.GAMMAS)
    assert len(pd.read_csv(ex.OUT / "lut_benchmark.csv")) == 6
    selected = quality[quality.method == "selected"].set_index("image")
    errors = np.zeros(4)
    for name in df.image:
        directory = ex.OUT / name
        saved = json.loads((directory / "02_metrics.json").read_text(encoding="utf8"))
        assert saved["image"] == name and saved["thresholds"] == limits
        rgb, y = ex.read_pair(name)
        photo = np.load(directory / "02_photo.npy", allow_pickle=False)
        assert photo.shape == y.shape and photo.dtype == np.uint8
        assert np.array_equal(photo, p.gamma_correct(y, saved["gamma"]))
        assert np.array_equal(y, p.negative(p.negative(y)))
        masks = []
        for kind in ("roi_mask", "leaf_mask", "disease_candidate_mask"):
            with Image.open(directory / f"02_{kind}.png") as f:
                arr = np.array(f)
                assert f.format == "PNG" and f.mode == "L" and arr.shape == y.shape
                assert ((arr == 0) | (arr == 255)).all()
                masks.append(arr > 0)
        area, leaf, candidate = masks
        assert not (candidate & ~leaf).any()
        assert np.array_equal(area, p.slicing(photo, *config["bounds"][:2]) > 0)
        assert np.array_equal(leaf, p.leaf_mask(rgb, *config["leaf_params"], size=config["kernel"]))
        assert np.array_equal(candidate, p.candidate_mask(
            rgb, leaf, tuple(config["hue"]), config["sat"], config["value"],
            config["candidate_kernel"]))
        with Image.open(directory / "02_overlay.png") as f:
            assert f.format == "PNG" and np.array_equal(np.array(f), p.overlay(rgb, leaf, candidate))
        for key, arr in zip(("roi_pixels", "leaf_pixels", "candidate_pixels"), masks):
            assert arr.sum() == saved[key] == roi.at[name, key]
        assert np.isclose(area.mean()*100, roi.at[name, "roi_pct"])
        ratio = p.severity(leaf, candidate)
        assert ratio == saved["severity_pct"]
        if ratio is None:
            assert pd.isna(roi.at[name, "severity_pct"])
        else:
            assert 0 <= ratio <= 100 and np.isclose(ratio, roi.at[name, "severity_pct"])
        values = m.measure(photo)
        errors = np.maximum(errors, [abs(values[k]-saved["after"][k]) for k in m.METRICS])
        assert all(abs(values[k]-selected.at[name, k]) < 1e-12 for k in m.METRICS)
        assert all(saved["after"][k] == v for k, v in m.diagnose(values, limits).items())
    assert errors.max() < 1e-12
    files = [f for f in m.OUTPUT.rglob("*") if f.is_file() and not f.is_relative_to(m.OUTPUT / "assessment")]
    report = dict(color=digest(m.image_paths()), raw=digest(list(m.SOURCE.parent.rglob("*.jpg"))),
                  m01=digest(files), n=len(files))
    before = m.ROOT / "outputs/m02_inputs.json"
    if before.exists():
        assert json.loads(before.read_text()) == report
    report.update(verified=len(df), max_errors=errors.tolist(), seconds=perf_counter()-start)
    # Chỉ đọc hồ sơ M2 đã nghiệm thu.
    target = m.ROOT / "outputs/research/m02"
    target.mkdir(parents=True, exist_ok=True)
    ex.save_json(target / "verification_m02.json", report)
    print(report)


if __name__ == "__main__":
    verify()
