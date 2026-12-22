"""Hồi quy Fourier, quyết định, nguồn và hợp đồng M6."""

import json
import numpy as np
import pytest
from numpy.testing import assert_allclose, assert_array_equal
from modules.m01_quality import rgb_to_gray
from modules.m02_point_piecewise import process_image
from modules.m03_histogram import process_histogram
from modules.m04_spatial_filter import process_spatial
from modules.m05_frequency import process_frequency
from modules.m05_core.config import PATH, checked, locked
from modules.m05_core.fourier import dft, dft2, radix2, forward, invert, shift, pad
from modules.m05_core.filters import grid, transfer, notch, band, six_steps
from modules.m05_core.spectrum import peaks, select, profiles, describe, display_spectrum
from modules.m05_core.policy import veto, cutoff, strength, reconstruct, measures, make_mask
from experiments.m05.scenes import scene
from experiments.m05.bench import ring


def sample(n=64):
    x = np.full((n, n + 2, 3), 120, "uint8")
    a = np.zeros(x.shape[:2], bool)
    a[4:-4, 4:-4] = True
    b = np.zeros_like(a)
    b[10:13, 11:19] = True
    q = dict(
        module="M4",
        image_id="fixture",
        version="2.0",
        config_sha256=locked()["m4"],
        review_required=False,
        mask_trusted=True,
        m5_decision="insufficient_evidence",
    )
    return x, a, b, q


def test_hand():
    for method in [dft, radix2]:
        assert_allclose(method([1, 2, 3, 4]), [10, -2 + 2j, -2, -2 - 2j], atol=1e-12)
    assert_allclose(dft([10, -2 + 2j, -2, -2 - 2j], True), [1, 2, 3, 4], atol=1e-12)
    assert_allclose(dft2([[1, 2], [3, 4]]), [[10, -2], [-4, 0]], atol=1e-12)
    with pytest.raises(ValueError):
        radix2([1, 2, 3])
    with pytest.raises(ValueError):
        forward([[np.nan]])
    with pytest.raises(ValueError):
        invert([[1j]])


@pytest.mark.parametrize("shape", [(2, 2), (4, 4), (8, 8), (5, 7), (6, 9), (7, 8)])
def test_fourier(shape):
    a = np.random.default_rng(42).normal(size=shape)
    ref = np.fft.fft2(a)
    for direct in (False, True):
        assert_allclose(dft2(a, direct=direct), ref, atol=1e-11)
        assert_allclose(dft2(ref, True, direct), a, atol=1e-11)
    f = forward(a)
    assert_allclose(f, shift(ref), atol=1e-11)
    assert_array_equal(shift(shift(ref), True), ref)
    assert_allclose(f, np.abs(f) * np.exp(1j * np.angle(f)), atol=1e-11)
    assert_allclose((abs(f) ** 2).sum() / a.size, (a * a).sum())
    assert_allclose(invert(f)[0], a, atol=1e-11)
    assert_allclose(f[shape[0] // 2, shape[1] // 2], a.sum(), atol=1e-11)
    assert_allclose(ref, np.roll(ref[::-1, ::-1], (1, 1), (0, 1)).conj(), atol=1e-11)
    if all(k % 2 == 0 for k in shape):
        assert_allclose(f, np.fft.fft2(a * (-1) ** np.indices(shape).sum(0)), atol=1e-11)
    assert_allclose([p.sum() for p in profiles(f)], 1)


@pytest.mark.parametrize("mode", ["none", "constant", "reflect", "symmetric", "edge", "fast"])
def test_padding(mode):
    y = np.arange(77).reshape(7, 11)
    z, crop = pad(y, mode)
    assert_array_equal(z[crop], y)
    a, f, h, g, v, t, err = six_steps(y, "gaussian", 0.2, padding=mode)
    assert_allclose(g, h * f)
    assert_array_equal(t, v[crop])
    assert t.shape == y.shape and err < 1e-9


@pytest.mark.parametrize("family", ["ideal", "butterworth", "gaussian"])
@pytest.mark.parametrize("shape", [(63, 80), (64, 64)])
def test_masks(family, shape):
    v, u, r = grid(shape)
    assert_allclose(r, np.hypot(v, u))
    assert_allclose(grid(shape, True)[1][0, -1], (shape[1] - 1) // 2)
    low = transfer(shape, family, 0.18, 10)
    high = transfer(shape, family, 0.18, 10, True)
    assert_allclose(low + high, 1)
    assert low[r == 0] == 1 and low.min() >= 0 and low.max() <= 1
    y = np.zeros(shape)
    y[4, 5] = 255
    t = invert(forward(y) * high)[0]
    assert t.min() < 0 and abs(t.sum()) < 1e-9
    centers = [(0.125, -0.25), (0.45, 0.10)]
    mask = notch(shape, centers, 1 / 64, family)
    assert mask[r == 0] == 1 and mask.min() < 0.5
    assert_allclose(mask, notch(shape, centers + [(-0.125, 0.25)], 1 / 64, family))
    assert invert(forward(y) * mask)[1] < 1e-8
    assert_allclose(band(shape, 0.1, 0.02) + band(shape, 0.1, 0.02, reject=False), 1)
    assert invert(forward(y) * band(shape, 0.1, 0.02, angle=0.71))[1] < 1e-8


@pytest.mark.parametrize(
    "d,n", [(np.inf, 1), (np.nan, 1), (-1.0, 1), (0.0, 1), (1.0, 1), (0.1, 0), (0.1, 3.4)]
)
def test_bounds(d, n):
    with pytest.raises(ValueError):
        transfer((10, 10), "butterworth", d, n)


def test_ringing_and_cutoff():
    y = np.tile(np.arange(256) >= 128, (128, 1)) * 255.0
    vals = [
        ring(six_steps(y, k, 0.12, padding="none")[5][0], y[0])
        for k in ["ideal", "gaussian", "butterworth"]
    ]
    assert vals[0]["amplitude"] > vals[2]["amplitude"] > vals[1]["amplitude"]
    assert vals[0]["width"] > 0
    stats = describe(forward(y))
    assert 0.08 <= cutoff(stats, 25) <= cutoff(stats, 0) <= 0.35
    with pytest.raises(ValueError):
        notch(y.shape, [(0.01, 0)], 0.02)


@pytest.mark.parametrize("case", [1, 2, 3, 4, 5, 6, 8])
def test_sinusoid(case):
    x = np.full((256, 256, 3), 123, "uint8")
    noisy, truth, seed = scene(x, "A", case)
    assert_array_equal(scene(x, "A", case)[0], noisy)
    assert scene(x, "B", case)[2] != seed
    items = select(peaks(rgb_to_gray(noisy)), locked()["detector"])
    assert len(items) >= len(truth)
    for y, u, _ in truth:
        assert (
            min(np.hypot(y - s * p["fy"], u - s * p["fx"]) for p in items for s in [-1, 1])
            < 0.2 / 256
        )
    for p in items:
        assert p["pair"] == [(-p["row"]) % 256, (-p["col"]) % 256]
        assert make_mask(x.shape[:2], items, locked()["notch"])[p["row"], p["col"]] < 0.03


@pytest.mark.parametrize("level", [0, 120, 255])
def test_constant(level):
    x, a, b, q = sample(65)
    x[:] = level
    out = process_frequency(x, a, b, q)
    assert not out["periodic_noise_detected"] and not out["spectral_peaks"]
    assert_array_equal(out["rgb"], x)
    assert out["rgb"] is not x and out["prior_periodic"] is None
    assert out["selected_filter"] == "identity" and out["color_preservation"]["delta_e"] == 0
    assert out["texture_preservation"]["texture"] == 1
    assert_array_equal(out["spectrum"], display_spectrum(forward(rgb_to_gray(x))))


def test_invalid_input():
    x, a, b, q = sample()
    for args in [
        (x, a[:5], b, q),
        (x, a, a.astype(int), q),
        (x, b, a, q),
        (x, a, b, {}),
        (x, a, b, dict(q, m5_decision="go")),
        (x, a, b, dict(q, gray=a)),
        (x, a, b, dict(q, mask_trusted=None)),
        (x.astype(float) * np.nan, a, b, q),
        (x[:, :, 0], a, b, q),
    ]:
        with pytest.raises((ValueError, TypeError)):
            process_frequency(*args)
    with pytest.raises(ValueError):
        process_frequency(x, a, b, q, "experimental")
    out = process_frequency(x, a & False, b & False, q)
    assert out["review_required"] and not out["mask_trusted"]


@pytest.mark.parametrize(
    "key",
    [
        "review_required",
        "prior_conflict",
        "inherited_review",
        "cross_module_conflict",
        "m5_decision",
    ],
)
def test_keep_review(key):
    x, a, b, q = sample(128)
    q[key] = "review" if key == "m5_decision" else True
    y = scene(x, "sample", 3)[0]
    out = process_frequency(y, a, b, q)
    assert out["review_required"] and out["inherited_review"] and not out["candidate_evaluations"]
    assert_array_equal(y, out["rgb"])


def test_safety():
    x, a, b, q = sample()
    y = rgb_to_gray(x)
    z = reconstruct(x, y, y.astype(float) + 500, strength(x, a, b))
    assert z.max() == 255
    m = measures(x, y, z, a, b)
    assert {"delta_e", "clip_gain", "off_target", "residual_peak"} <= set(
        veto(m, dict(attenuation=0.1, outside_error=0.2), locked()["limits"])
    )
    with pytest.raises(ValueError):
        reconstruct(x, y, y, 1.1)
    assert_array_equal(reconstruct(x, y, y, 0), x)
    cfg = json.loads(PATH.read_bytes())
    assert checked(cfg) == locked()
    cfg["parameters"]["notch"]["alpha"] = 0
    with pytest.raises(ValueError):
        process_frequency(x, a, b, q, config=cfg)


@pytest.mark.parametrize("mode", ["adaptive", "research"])
def test_chain(mode):
    x = np.random.default_rng(42).integers(0, 240, (64, 64, 3), dtype="uint8")
    two = process_image(x)
    a, b = two["leaf_mask"], two["lesion_mask"]
    three = process_histogram(two["rgb"], a, b, two)
    four = process_spatial(three["rgb"], a, b, three)
    z = four["rgb"]
    copies = [v.copy() for v in (z, a, b)]
    out = process_frequency(z, a, b, four, mode)
    assert out["quality_before"]["version"] == "2.1" and out["image_id"] == four["image_id"]
    assert out["gray"].dtype == out["spectrum"].dtype == np.uint8
    assert_array_equal(rgb_to_gray(out["rgb"]), out["gray"])
    for initial, now in zip(copies, (z, a, b)):
        assert_array_equal(initial, now)
    assert ("radial" in out["spectrum_statistics"]) == (mode == "research")


def test_release_when_present():
    import pandas as pd
    from experiments.m05.data import LAB, OUT, CONFLICT, sha

    if not (LAB / "sources.csv").exists():
        pytest.skip("Cần bộ thực nghiệm cục bộ")
    path = LAB / "sources.csv"
    assert sha(path.read_bytes()) == locked()["source_hash"]
    d = pd.read_csv(path)
    assert len(d) == d.image_id.nunique() == d.rgb_sha.nunique() == d.rgb_sha256.nunique() == 150
    assert d.groupby("split").size().to_dict() == dict(calibration=70, validation=40, held=40)
    if (OUT / "m06_handoff.csv").exists():
        h = pd.read_csv(OUT / "m06_handoff.csv")
        assert len(h) == h.image_id.nunique() == 2152
        assert CONFLICT <= set(h[h.review_required].image_id)
        assert h.inherited_review.sum() == 520 and h[h.inherited_review].review_required.all()
        assert not h[h.inherited_review].selected_filter.ne("identity").any()
        assert {
            "rgb_output",
            "gray_output",
            "spectrum_path",
            "m1_report",
            "m4_report",
            "recommendations",
            "template_coordinates",
        } <= set(h)


def test_benefit_and_new_flag_fallback(monkeypatch):
    import modules.m05_frequency as api

    clean = np.random.default_rng(42).integers(85, 160, (128, 128, 1), dtype="uint8").repeat(3, 2)
    noisy = scene(clean, "T", 3)[0]
    a = np.zeros(clean.shape[:2], bool)
    a[10:-10, 10:-10] = True
    b = np.zeros_like(a)
    q = sample()[3]
    result = process_frequency(noisy, a, b, q)
    assert result["status"] == "accepted" and result["selected_filter"] == "gaussian_notch"
    assert (
        result["notch_centers"]
        and result["quality_before"]["mode"] == result["quality_after"]["mode"] == "research"
    )
    assert np.mean((clean.astype(float) - result["rgb"]) ** 2) < np.mean(
        (clean.astype(float) - noisy) ** 2
    )
    assert result["candidate_evaluations"][-1]["spectral"]["attenuation"] >= 0.3
    original = api.assess_quality

    def instrument(x, *args, **kwargs):
        report = original(x, *args, **kwargs)
        if not np.array_equal(x, noisy):
            report["policy_flags"]["clipping"] = True
        return report

    monkeypatch.setattr(api, "assess_quality", instrument)
    out = process_frequency(noisy, a, b, q)
    assert "new_m1_flags" in out["rejection_reasons"] and out["review_required"]
    assert_array_equal(out["rgb"], noisy)
    assert out["quality_after"] == out["quality_before"]
