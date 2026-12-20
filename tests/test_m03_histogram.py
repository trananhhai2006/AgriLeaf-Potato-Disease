"""M3 · Đối chiếu tính tay, thử sai miền và kiểm tra hợp đồng M1 → M2 → M3."""

from copy import deepcopy
import json
import cv2
import numpy as np
import pandas as pd
import pytest
from skimage.exposure import equalize_hist, match_histograms

from modules import m01_quality as m
from modules.m02_point_piecewise import process_image
from modules.m03_histogram import process_histogram
from modules.m03_core.config import PATH, checked, locked
from modules.m03_core.histogram import distribution, equal_lut, match_lut, distances, summary
from modules.m03_core.local import sliding, redistribute, tiled, interpolate
from modules.m03_core.transforms import reference, render
from modules.m03_core.evaluation import compare, restoration, zones
from modules.m03_core.policy import problems
from experiments.m03.calibrate import rank
from experiments.m03.synthetic import degrade, TYPES

SMALL = np.array([[7, 3, 1, 0], [1, 4, 6, 4], [4, 0, 4, 7], [3, 1, 0, 3]], np.uint8)
Y = np.random.default_rng(456).integers(0, 256, (32, 32), np.uint8)


@pytest.mark.parametrize("repeat", [1, 2])
def test_hand(repeat):
    y = np.tile(SMALL, (repeat, repeat))
    h, p, f = distribution(y, levels=8)
    np.testing.assert_array_equal(h, np.array([3, 3, 0, 3, 4, 0, 1, 2]) * repeat**2)
    np.testing.assert_array_equal(f, np.array([3, 6, 6, 9, 13, 13, 14, 16]) / 16)
    assert h.sum() == y.size and p.sum() == 1.0
    for convention, lut, after in [
        ("min", [0, 2, 2, 3, 5, 5, 6, 7], [3, 0, 3, 3, 0, 4, 1, 2]),
        ("direct", [1, 3, 3, 4, 6, 6, 6, 7], [0, 3, 0, 3, 3, 0, 5, 2]),
    ]:
        t = equal_lut(h, convention)
        np.testing.assert_array_equal(t, lut)
        np.testing.assert_array_equal(distribution(t[y], levels=8)[0], np.array(after) * repeat**2)


def test_course_four_levels():
    x = np.array(
        [[255, 102, 51, 0], [51, 153, 204, 153], [153, 0, 153, 255], [102, 51, 0, 102]], np.uint8
    )
    for y in (x, np.tile(x, (2, 2))):
        t = equal_lut(distribution(y)[0], "min", 4)
        np.testing.assert_array_equal(t[::51], [0, 1, 1, 2, 3, 3])


@pytest.mark.parametrize("level", [0, 17, 255])
def test_constant(level):
    y = np.full_like(Y, level)
    h, p, f = distribution(y)
    assert (equal_lut(h)[y] == level).all() and (equal_lut(h, "direct")[y] == 255).all()
    assert f[level] == 1 and p[level] == 1
    assert (match_lut(h, h)[y] == y).all()


def test_scope_histogram():
    for mask in (Y > 120, Y >= 0, Y > 255):
        h, p, f = distribution(Y, mask)
        assert len(h) == 256 and h.sum() == mask.sum()
        if mask.any():
            np.testing.assert_array_equal(
                h, cv2.calcHist([Y], [0], mask.astype("uint8"), [256], [0, 256]).ravel()
            )
            assert np.isclose(p.sum(), 1.0) and f[-1] == 1.0 and (np.diff(f) >= 0).all()
        else:
            assert p is f is None and summary(Y, mask)["mean"] is None
    for bad in (Y, Y[:2] > 0):
        with pytest.raises(ValueError):
            distribution(Y, bad)


@pytest.mark.parametrize(
    "bad", [Y.astype(float), np.array([[np.nan]]), np.array([[np.inf]]), np.zeros((0, 3), np.uint8)]
)
def test_type(bad):
    with pytest.raises((ValueError, TypeError)):
        distribution(bad)


def test_equal_library_and_low_contrast():
    y = (Y % 4 + 118).astype("uint8")
    h = distribution(y)[0]
    np.testing.assert_allclose(equal_lut(h)[y], cv2.equalizeHist(y), atol=1)
    np.testing.assert_allclose(equal_lut(h, "direct")[y], equalize_hist(y) * 255, atol=0.5)
    assert np.ptp(equal_lut(h)[y]) > np.ptp(y)


def test_matching_and_distances():
    z = np.array([[3, 3, 3, 11], [14, 18, 22, 39]], np.uint8)
    q = distribution(z)[0]
    p = distribution(Y)[0]
    lut = match_lut(p, q)
    assert (np.diff(lut.astype(int)) >= 0).all()
    assert set(lut) <= set(z.ravel())
    assert np.array_equal(cv2.LUT(Y, lut), lut[Y])
    np.testing.assert_allclose(match_lut(p, q, True)[Y], match_histograms(Y, z), atol=1)
    assert distances(p, p)["wasserstein"] == 0.0
    d = distances(np.eye(256)[0], np.eye(256)[-1])
    assert d["js"] == 1 and d["wasserstein"] == 255 and d["hellinger"] == 1
    for invalid in [np.zeros(256), np.ones(255), np.full(256, np.nan)]:
        with pytest.raises(ValueError):
            match_lut(p, invalid)


def test_reflection_and_local_mask():
    padded = np.pad(SMALL, 1, mode="reflect")
    expected = np.zeros_like(SMALL)
    for i, j in np.ndindex(SMALL.shape):
        expected[i, j] = int(255 * (padded[i : i + 3, j : j + 3] <= SMALL[i, j]).mean() + 0.5)
    assert np.array_equal(sliding(SMALL, 3), expected)
    assert np.array_equal(sliding(Y, 5, Y > 255), Y)
    with pytest.raises(ValueError):
        sliding(Y, 4)


def test_clipping_and_interpolation():
    a = redistribute(np.array([9, 0, 2, 1]), 3)
    # Dư 6, cộng đều 1 cho mỗi mức rồi rải 2 điểm còn lại tại 0 và 2.
    np.testing.assert_array_equal(a, [5, 1, 4, 2])
    assert a.sum() == 12
    for clip in (1, 2, 3, 80):
        h = distribution(Y)[0]
        assert redistribute(h, clip).sum() == h.sum()
    t = np.broadcast_to(np.array([[0, 40], [80, 120]])[:, :, None], (2, 2, 256))
    w = interpolate(np.zeros((4, 4), np.uint8), t, (2, 2))
    assert w[0, 0] == 0 and w[2, 2] == 60 and w[-1, -1] == 120
    with pytest.raises(ValueError):
        redistribute(a, 0)


@pytest.mark.parametrize("grid,clip", [(2, None), (4, 0.5), (8, 2.0), (16, 4.0)])
def test_tiled_against_opencv(grid, clip):
    for a in (Y, Y[:-1, :-3]):
        actual = tiled(a, grid, clip)
        np.testing.assert_allclose(
            actual, cv2.createCLAHE(clip or 0.0, (grid, grid)).apply(a), atol=1
        )
    mask = Y > 60
    assert np.array_equal(tiled(Y, grid, clip, mask)[~mask], Y[~mask])
    assert np.array_equal(tiled(Y, grid, clip, Y > 255), Y)


def test_lock_and_reference():
    doc = json.loads(PATH.read_text())
    cfg = checked(doc)
    assert cfg == locked()
    cfg["clip"] += 1
    with pytest.raises(ValueError):
        checked(doc)
    for mode in ["golden", "median", "robust", "nearest", "mean"]:
        assert np.isclose(reference(cfg["bank"], mode, distribution(Y)[0]).sum(), 1)
    row = dict(
        clear=True, mask="provisional", mean=100, std=30, saturation=75, stable=1, clip=0, noise=1
    )
    df = pd.DataFrame(
        [
            dict(row, split=s, audit=a, image_id=str(i))
            for i, (s, a) in enumerate(
                [
                    ("held", False),
                    ("calibration", True),
                    ("calibration", False),
                    ("validation", False),
                ]
            )
        ]
    )
    assert rank(df).image_id.tolist() == ["2"]


def sample():
    x = np.full((64, 64, 3), 145, np.uint8)
    x[8:-8, 8:-8] = [60, 110, 45]
    x[15:30, 15:33] = [130, 77, 20]
    return x


def test_color_structure_and_noise():
    x = sample()
    a = x[:, :, 1] < 140
    b = x[:, :, 1] == 77
    d = compare(x, x, a, b)
    assert d["delta_e"] == d["delta_ab"] == 0 and d["noise_ratio"] == 1
    assert compare(x, degrade(x, "A", "uneven_gaussian", 2), a, b)["noise_ratio"] > 1
    z = render(x, "equal", locked(), a, b, scope="soft")
    assert np.array_equal(x[~a], z[~a])
    assert np.array_equal(np.diff(x.astype(int), axis=2), np.diff(z.astype(int), axis=2))
    assert zones(m.rgb_to_gray(x), a, ~np.ones_like(b))["cnr"] is None
    assert restoration(Y, Y)["psnr"] == np.inf
    assert restoration(Y, Y)["ssim"] == 1


@pytest.mark.parametrize("kind", TYPES)
def test_degradation(kind):
    x = sample()
    assert np.array_equal(degrade(x, "A", kind, 1), degrade(x, "A", kind, 1))
    assert np.array_equal(x, sample())


def test_handoff_audit_and_no_mutation():
    r = process_image(sample(), image_id=locked()["audit_ids"][0])
    original = deepcopy(r)
    out = process_histogram(r["rgb"], r["leaf_mask"], r["lesion_mask"], r, mode="research")
    assert out["method"] == "identity" and out["review_required"] and out["audit"]
    assert out["m1_before"]["mode"] == out["m1_after"]["mode"] == "research"
    for k in ("rgb", "leaf_mask", "lesion_mask"):
        assert np.array_equal(out[k], original[k]) and np.array_equal(r[k], original[k])
        assert not np.shares_memory(out[k], r[k])
    assert np.array_equal(out["gray"], r["gray"])
    with pytest.raises(ValueError):
        process_histogram(r["rgb"], r["leaf_mask"], ~r["leaf_mask"], r)
    with pytest.raises(ValueError):
        process_histogram(r["rgb"], r["leaf_mask"], r["lesion_mask"], dict(r, config_sha256="x"))


def test_empty_and_policy():
    r = process_image(np.zeros((32, 32, 3), np.uint8))
    out = process_histogram(r["rgb"], r["leaf_mask"], r["lesion_mask"], r)
    assert out["method"] == "identity" and out["review_required"] and not out["mask_trusted"]
    assert not problems(dict(n=0), {}, locked())
    flags = dict(dark=False, bright=False, low_contrast=False, uneven=False)
    assert problems(dict(n=12, mean=100, rms=10, light_span=0), flags, locked()) == ["contrast"]


def test_chromatic_bands_do_not_double_count():
    from experiments.m03.colors import bands

    x = np.array([[[0, 0, 0], [105, 62, 20], [225, 211, 17], [18, 185, 27]]], np.uint8)
    masks = bands(x)
    assert [v.sum() for v in masks.values()] == [1, 1, 1]
    np.testing.assert_array_equal(sum(v.astype(int) for v in masks.values()), [[1, 1, 1, 0]])


def test_matching_guard_and_exact_audit_replay(monkeypatch):
    from hashlib import sha256
    import modules.m03_histogram as api

    r = process_image(sample(), image_id="new-name")
    cfg = deepcopy(locked())
    cfg["audit_pixels"] = [sha256(r["rgb"].tobytes()).hexdigest()]
    monkeypatch.setattr(api, "locked", lambda: cfg)
    out = api.process_histogram(r["rgb"], r["leaf_mask"], r["lesion_mask"], r)
    assert out["audit"] and out["review_required"] and not out["trials"]
    with pytest.raises(ValueError):
        api.process_histogram(r["rgb"], r["leaf_mask"], r["lesion_mask"], dict(r, leaf_pixels=-1))


def test_competing_hazards_and_calibration_separation():
    from modules.m03_core.policy import suggest

    flags = dict(noise=True, impulse=True, jpeg=True, clipping=True)
    advice = suggest(flags, True)
    assert len(advice) == 5 and "Rà soát" in advice[0]
    cfg = locked()
    assert not set(cfg["bank_ids"]) & set(cfg["calibration_ids"])
    assert not set(cfg["audit_ids"]) & set(cfg["bank_ids"] + cfg["calibration_ids"])
    assert len(set(cfg["bank_ids"])) == len(cfg["bank"]) == 11
