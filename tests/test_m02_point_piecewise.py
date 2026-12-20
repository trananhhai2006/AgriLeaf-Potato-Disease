"""Đối chứng M2 trên ảnh nhỏ và kiểm tra bất biến đầu vào."""

import hashlib
import json

import cv2
import numpy as np
import pandas as pd
import pytest
from PIL import Image

from modules import m01_quality as m
from experiments.m02 import baseline as ex
from modules import m02_point_piecewise as p

Y = np.array([[0, 51], [102, 255]], np.uint8)
LIMITS = dict(dark=.4, bright=.6, low_contrast=.01, low_entropy=6., blur=.05)


def test_hand():
    np.testing.assert_array_equal(p.negative(Y), [[255, 204], [153, 0]])
    np.testing.assert_array_equal(p.logarithm(Y), [[0, 182], [213, 255]])
    np.testing.assert_array_equal(p.gamma_correct(Y, 2), [[0, 10], [41, 255]])
    np.testing.assert_array_equal(p.stretch(Y, 51, 153), [[0, 0], [128, 255]])
    np.testing.assert_array_equal(p.slicing(Y, 51, 102), [[0, 255], [255, 0]])
    np.testing.assert_array_equal(p.slicing(Y, 51, 102, 2), [[0, 255], [255, 255]])
    assert p.endpoints(Y) == pytest.approx((3.06, 245.82))


@pytest.mark.parametrize("value", [0, 255, 90])
def test_constant(value):
    a = np.full((9, 15), value, np.uint8)
    np.testing.assert_array_equal(p.negative(p.negative(a)), a)
    np.testing.assert_array_equal(p.gamma_correct(a, 1), a)
    np.testing.assert_array_equal(p.stretch(a, *p.endpoints(a)), a)
    assert p.otsu(a) == 0
    assert not p.leaf_mask(np.repeat(a[:, :, None], 3, axis=2), "rgb").any()
    if value in (0, 255):
        np.testing.assert_array_equal(p.logarithm(a), a)
        for g in p.GAMMAS:
            np.testing.assert_array_equal(p.gamma_correct(a, g), a)


@pytest.mark.parametrize("g", [0, -1, np.inf, np.nan, True, "1", None])
def test_invalid_gamma(g):
    with pytest.raises(ValueError):
        p.gamma_correct(Y, g)


@pytest.mark.parametrize("lo,hi", [(-1, 1), (7, 6), (0, 256), (np.nan, 3)])
def test_bad_interval(lo, hi):
    for fn in (p.stretch, p.slicing, p.endpoints):
        with pytest.raises(ValueError):
            fn(Y, lo, hi)


@pytest.mark.parametrize("bad", [None, np.array([[-1, 256]]), Y.astype(float),
                                  np.empty((0, 1), np.uint8), Y[..., None]])
def test_invalid_image(bad):
    with pytest.raises((TypeError, ValueError)):
        p.negative(bad)


@pytest.mark.parametrize("fn,args", [
    (p.negative, ()), (p.logarithm, ()), (p.stretch, (12.7, 190.1)),
    (p.stretch, (100, 100)), (p.slicing, (30, 200, 1)), (p.slicing, (30, 200, 2)),
    *((p.gamma_correct, (g,)) for g in p.GAMMAS)])
def test_all_gray_levels(fn, args):
    a = np.arange(256, dtype=np.uint8).reshape(16, 16)
    original = a.copy()
    t = p.make_lut(fn, *args)
    assert t.shape == (256,) and t.dtype == np.uint8
    expected = fn(a, *args)
    np.testing.assert_array_equal(expected, cv2.LUT(a, t))
    np.testing.assert_array_equal(expected, p.apply_lut(a, t))
    np.testing.assert_array_equal(original, a)


def test_percentiles_and_otsu():
    a = np.random.default_rng(456).integers(0, 256, (64, 43), np.uint8)
    for lo, hi in [(0, 100), (2, 98), (25, 25), (19.3, 87.9)]:
        np.testing.assert_allclose(p.endpoints(a, lo, hi), np.percentile(a, [lo, hi]))
    assert p.otsu(a) == cv2.threshold(a, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[0]
    with pytest.raises(ValueError):
        p.slicing(a, 1, 2, 3)
    with pytest.raises(ValueError):
        p.apply_lut(a, np.arange(255, dtype=np.uint8))


def test_empty_leaf():
    empty = np.zeros_like(Y, dtype=bool)
    assert p.severity(empty, ~empty) is None
    assert ex.quality(Y, empty, LIMITS)["leaf_mean"] is None
    assert not p.candidate_mask(np.zeros((2, 2, 3), np.uint8), empty).any()
    with pytest.raises(ValueError):
        p.severity(empty, empty[:1])
    with pytest.raises(ValueError):
        p.clean(empty, 2)


def test_leaf_boundary_and_color():
    leaf = np.zeros((20, 20), bool)
    leaf[3:17, 3:17] = True
    rgb = np.full((20, 20, 3), [120, 75, 38], dtype=np.uint8)
    before = rgb.copy()
    c = p.candidate_mask(rgb, leaf)
    assert c.any() and not (c & ~leaf).any()
    assert 0 <= p.severity(leaf, c) <= 100
    assert p.severity(leaf, np.ones_like(leaf)) == 100
    assert p.severity(leaf, ~leaf) == 0
    assert p.overlay(rgb, leaf, c).shape == rgb.shape
    np.testing.assert_array_equal(p.rgb_gamma(rgb, 1), rgb)
    assert p.rgb_gamma(rgb, .7).mean() > rgb.mean()
    np.testing.assert_array_equal(rgb, before)
    with pytest.raises(ValueError):
        p.candidate_mask(rgb, leaf, hue=(50, 180))


def test_boundary_gradient_and_m1_equivalence():
    a = np.array([[0, 0, 255], [0, 0, 255]], np.uint8)
    result = ex.quality(a, a == 0, LIMITS)
    for k, v in m.measure(a).items():
        assert result[k] == pytest.approx(v, abs=1e-12)
    assert result["leaf_sharpness"] == 0
    assert result["sharpness"] > 0


def test_decision_and_split():
    row = dict.fromkeys(m.FLAGS, False)
    row.update(mean=.32, dark=True)
    params = dict(gamma=dict(dark=.7, bright=1.5), target=.5)
    after = dict(row, mean=.47, dark=False)
    assert ex.select_gamma(row, {.7: after}, params) == .7
    assert ex.select_gamma(row, {.7: dict(after, blur=True)}, params) == 1
    assert ex.select_gamma(row, {.7: dict(after, mean=.29)}, params) == 1
    with pytest.raises(ValueError):
        ex.calibrate(pd.DataFrame({"calibration": [True, False]}), LIMITS, None)


def test_writes_only_m02(tmp_path, monkeypatch):
    source, first, second, seg = [tmp_path / s for s in ("color", "m1", "m2", "seg")]
    name = "a/leaf.JPG"
    for root in (source, seg):
        (root / "a").mkdir(parents=True)
    a = np.random.default_rng(14).integers(0, 256, (32, 32, 3), np.uint8)
    Image.fromarray(a).save(source / name)
    Image.fromarray(a).save(seg / "a/leaf_final_masked.jpg")
    y = m.rgb_to_gray(m.read_rgb(source / name))
    (first / name).mkdir(parents=True)
    np.save(first / name / "01_gray.npy", y)
    row = dict(image=name, label="a", calibration=True, **m.measure(y))
    row.update(m.diagnose(row, LIMITS))
    ex.save_json(first / name / "qa_baseline.json", dict(row, thresholds=LIMITS))
    monkeypatch.setattr(m, "SOURCE", source)
    monkeypatch.setattr(m, "OUTPUT", first)
    monkeypatch.setattr(ex, "SEG", seg)
    monkeypatch.setattr(ex, "OUT", second)
    params = dict(thresholds=LIMITS, leaf_params=("rgb", 10), kernel=5, hue=(0, 25),
                  sat=35, value=30, candidate_kernel=3, bounds=[33, 78, 99, 115],
                  target=.5, gamma=dict(dark=.7, bright=1.5))

    def snapshot():
        return {f: (hashlib.sha256(f.read_bytes()).digest(), f.stat().st_mtime_ns)
                for root in (source, first, seg) for f in root.rglob("*") if f.is_file()}

    before = snapshot()
    rows, stats = ex._process((row, params, False))
    assert before == snapshot()
    assert len(rows) == 23 and len(list((second / name).iterdir())) == 6
    result = json.loads((second / name / "02_metrics.json").read_text(encoding="utf8"))
    assert result["candidate_pixels"] == stats["candidate_pixels"]
