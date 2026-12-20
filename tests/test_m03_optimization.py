"""Bảo toàn hành vi M3 và tính độc lập của bộ chọn."""

from copy import deepcopy
import cv2
import numpy as np
import pytest
from skimage.metrics import structural_similarity

from modules.m01_quality import rgb_to_gray
from modules.m02_point_piecewise import process_image
from modules.m03_histogram import process_histogram
from modules.m03_core.config import locked
from modules.m03_core.adaptive import (
    blend,
    regional,
    bank_matrix,
    soft_match,
    select_reference,
    haar,
)
from modules.m03_core.decision import settings, rebuild, probe, evaluate_safety
from experiments.m03.evaluate import structural
from experiments.m03.cohort import variants, clean_report
from experiments.m03.tune import PLANS


def scene():
    x = np.full((64, 64, 3), 150, np.uint8)
    x[5:59, 6:57] = [70, 105, 52]
    x[24:33, 20:30] = [38, 30, 12]
    return x


def test_blending_endpoints_and_gamut():
    rgb = scene()
    y = rgb_to_gray(rgb)
    want = y + 12
    assert np.array_equal(blend(rgb, y, want, 0), rgb)
    assert np.array_equal(blend(rgb, y, want, 1, False), rgb + 12)
    assert np.array_equal(blend(rgb, y, want, 0.25, False), rgb + 3)
    z = blend(rgb, y, np.full_like(y, 255), 1, False)
    assert np.all(z.max(axis=2) == 255)
    np.testing.assert_array_equal(np.diff(rgb.astype(int), axis=2), np.diff(z.astype(int), axis=2))


@pytest.mark.parametrize("alpha", [-0.02, 1.1, np.nan, np.inf, np.ones((4, 4))])
def test_alpha_domain(alpha):
    x = scene()
    t = rgb_to_gray(x)
    with pytest.raises(ValueError):
        blend(x, t, t, alpha)


def test_spatial_dark_protection():
    x = scene()
    t = rgb_to_gray(x)
    weight = np.tile(np.linspace(0, 1, 64), (64, 1))
    z = blend(x, t, t + 20, weight)
    assert np.array_equal(z[x.max(2) <= 50], x[x.max(2) <= 50])
    assert (z[:, 0] == x[:, 0]).all()
    assert np.abs(np.diff(z[0].astype(int), axis=0)).max() <= 1
    assert probe(x, z, t > 0, t < 50)["dark_change"] == 0


def test_reference_domain_and_scale():
    p = np.arange(256)
    with pytest.raises(ValueError):
        bank_matrix([])
    with pytest.raises(ValueError):
        bank_matrix([p, 2 * p])
    with pytest.raises(ValueError):
        bank_matrix([np.zeros(256)])
    for mode in ("mean", "nearest", "robust", "median", "weighted", "quantile", "golden"):
        target = select_reference(locked()["bank"], mode, p)
        assert np.isclose(target.sum(), 1) and target.min() >= 0
        ramp = np.arange(256, dtype=np.uint8).reshape(16, 16)
        z = soft_match(ramp, ramp >= 0, target)
        assert np.all(np.diff(z.ravel().astype(int)) >= 0)


def test_illumination_excludes_candidate_and_background():
    y = np.full((60, 60), 130, np.uint8)
    a = np.zeros_like(y, bool)
    a[10:50, 10:50] = True
    b = a.copy()
    b[:, 20:] = False
    y[~a] = 0
    y[b] = 12
    assert np.array_equal(regional(y, a, b), y)
    y[20:40, 20:40] = 80
    assert regional(y, a, b)[26, 26] > 80
    assert np.array_equal(regional(y, a, a), y)


def test_noise_and_safety():
    y = np.array([[0, 2], [2, 0]], np.uint8)
    assert haar(y, y > 2) is None
    assert np.isclose(haar(y, y >= 0), 2 / 0.6745)
    cfg = locked()
    assert set(
        evaluate_safety(dict(delta_ab=10, edge_ratio=0.02, dark_change=1, haar_ratio=3), cfg)
    ) == {"delta_ab", "edge_ratio", "dark_change", "haar_ratio"}
    assert not evaluate_safety(dict(delta_ab=0, edge_ratio=1, dark_change=0, haar_ratio=1), cfg)


def test_adaptive_parameters():
    d = dict(mean=46, rms=14, n=5000, light_span=125)
    q = dict(
        quality_metrics={"maps": {"illumination": [[None, 0.05], [0.5, 0.9]]}}, policy_flags={}
    )
    low = settings(d, q, locked())
    q["policy_flags"]["noise"] = True
    high = settings(d, q, locked())
    assert high["alpha"] < low["alpha"] and high["clip"] < low["clip"]
    assert high["span"] > 0
    assert locked()["adaptive"]["plan"] in PLANS


@pytest.mark.parametrize("mode", ["research", "adaptive"])
def test_handoff(mode):
    r = process_image(scene())
    original = deepcopy(r)
    out = process_histogram(r["rgb"], r["leaf_mask"], r["lesion_mask"], r, mode)
    cfg = locked()
    assert out["method"] == out["selected_method"]
    assert 0 <= out["blending_alpha"] <= 1
    assert out["version"] == "2.0"
    for k in ("rgb", "leaf_mask", "lesion_mask"):
        np.testing.assert_array_equal(original[k], r[k])
    assert out["m1_before"]["version"] == out["m1_after"]["version"] == "2.1"
    assert np.array_equal(out["gray"], rgb_to_gray(out["rgb"]))
    assert np.array_equal(
        out["rgb"],
        rebuild(
            r["rgb"],
            r["gray"],
            r["leaf_mask"],
            r["lesion_mask"],
            out["method"],
            cfg,
            out["parameters"],
        ),
    )
    r["audit"] = True
    r["review_required"] = True
    out = process_histogram(r["rgb"], r["leaf_mask"], r["lesion_mask"], r, mode)
    assert out["inherited_review"] and out["review_required"]
    assert out["blending_alpha"] == 0 and out["selected_reference"] is None
    assert np.array_equal(out["rgb"], r["rgb"])
    assert "rgb" not in clean_report(r) and "m1_after" not in clean_report(r)


def test_generated_sources_and_metrics():
    x = scene()
    left = list(variants(x, "abc"))
    right = list(variants(x, "abc"))
    assert len(left) == 33
    for (kind, n, a), (other, k, b) in zip(left, right, strict=True):
        assert (kind, n) == (other, k)
        assert np.array_equal(a, b)
    assert not np.array_equal(left[12][2], list(variants(x, "def"))[12][2])
    rng = np.random.default_rng(3)
    y = rng.integers(0, 256, (64, 64), dtype=np.uint8)
    z = cv2.add(y, 10)
    assert structural(y, z) == pytest.approx(structural_similarity(y, z, data_range=255), abs=1e-5)
