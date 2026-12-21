"""Đối chiếu cả tính toán số, trường hợp suy biến và hợp đồng liên mô-đun."""

from copy import deepcopy
import cv2
import numpy as np
import pytest
from scipy.signal import convolve2d, correlate2d
from skimage.metrics import structural_similarity
from modules.m04_core.convolution import correlate, kernel, separable, factor, integral_mean, byte
from modules.m04_core.filters import apply, bilateral, guided, adaptive_median, median
from modules.m04_core.noise_analysis import classify, analyze, mad
from modules.m04_core.policy import reject, blend, weights, choose
from modules.m04_core.template_matching import cosine, similarity, match, suppress, iou
from modules.m04_core.config import locked, checked, digest
from modules.m04_spatial_filter import process_spatial
from modules.m03_histogram import process_histogram
from modules.m02_point_piecewise import process_image
from modules.m01_quality import rgb_to_gray
from experiments.m04.noise import degrade
from experiments.m04.evaluate import structural


def image(n=32):
    return np.random.default_rng(45).integers(10, 241, (n, n), dtype="uint8")


@pytest.mark.parametrize("n", [3, 4, 5, 8])
def test_distinct_correlation(n):
    x = np.arange(1, n * n + 1, dtype="uint8").reshape(n, n)
    w = np.arange(9, dtype=float).reshape(3, 3)
    for eng in ("white", "numpy", "opencv"):
        np.testing.assert_allclose(correlate(x, w, "zero", eng), correlate2d(x, w, "same"))
        np.testing.assert_allclose(
            correlate(x, w, "valid", eng, convolve=True), convolve2d(x, w, "valid")
        )
        np.testing.assert_allclose(
            correlate(x, w[::-1, ::-1], engine=eng), correlate(x, w, engine=eng, convolve=True)
        )
    if n == 3:
        assert correlate(x, w)[1, 1] == 240 and correlate(x, w, convolve=True)[1, 1] == 120
        k = np.ones((3, 3))
        assert [correlate(x, k, b)[0, 0] for b in ("zero", "reflect", "replicate", "valid")] == [
            12,
            33,
            21,
            45,
        ]
    assert np.array_equal(byte(np.array([-9.0, 0.5, 256.0])), [0, 1, 255])


@pytest.mark.parametrize("kind", ["mean", "binomial", "gaussian"])
@pytest.mark.parametrize("border", ["valid", "zero", "reflect", "replicate"])
def test_separation(kind, border):
    y = image()
    for k in [3, 5, 7, 9, 15]:
        v = kernel(kind, k, 0.8)
        assert np.isclose(v.sum(), 1) and np.array_equal(v, v[::-1])
        w = np.outer(v, v)
        u, t = factor(w)
        assert np.allclose(np.outer(u, t), w)
        ans = correlate(y, w, border, "white")
        for engine in ("white", "numpy", "opencv"):
            np.testing.assert_allclose(ans, separable(y, u, t, border, engine), rtol=0, atol=1e-10)
        if kind == "mean":
            np.testing.assert_allclose(ans, integral_mean(y, k, border), atol=1e-10)
        if kind == "gaussian":
            np.testing.assert_allclose(v, cv2.getGaussianKernel(k, 0.8).ravel())
    assert np.array_equal(kernel("binomial", 5) * 16, [1, 4, 6, 4, 1])


def test_invalid_numbers():
    for value in (np.nan, np.inf, 0.0, -1):
        with pytest.raises(ValueError):
            kernel("gaussian", 3, value)
    for z in (np.eye(3), np.zeros((3, 3))):
        with pytest.raises(ValueError):
            factor(z)
    for val in (np.nan, np.inf):
        with pytest.raises(ValueError):
            correlate(np.full((3, 3), val), np.ones((1, 1)))
    with pytest.raises(ValueError):
        kernel("mean", 4)
    with pytest.raises(ValueError):
        correlate(image(3), np.eye(5), "valid")
    with pytest.raises(ValueError):
        correlate(image(), np.eye(3), "wrap")


@pytest.mark.parametrize("value", [0, 128, 255])
def test_constant(value):
    y = np.full((19, 17), value, np.uint8)
    for method in [
        "mean",
        "binomial",
        "gaussian",
        "median",
        "adaptive_median",
        "guided",
        "bilateral",
        "weighted",
        "wiener",
    ]:
        np.testing.assert_array_equal(apply(y, method), y)
    assert classify(analyze(y)[0], locked()["thresholds"]) == "uncertain"
    assert match(y, y)["status"] == "no_match"


def test_nonlinear():
    t = image()
    for k in [3, 5, 7, 9]:
        np.testing.assert_array_equal(median(t, k), cv2.medianBlur(t, k))
        w = bilateral(t, k, 29, 1.5)
        np.testing.assert_allclose(
            w, cv2.bilateralFilter(t.astype("float32"), k, 29, 1.5), atol=0.0002
        )
        assert np.abs(w - cv2.bilateralFilter(t, k, 29, 1.5)).max() < 1
    y = np.full((21, 21), 90, np.uint8)
    y[10, 10] = 255
    np.testing.assert_array_equal(adaptive_median(y, 7), 90)
    np.testing.assert_allclose(
        guided(t, 2, 30, np.zeros_like(t)),
        cv2.blur(cv2.blur(t.astype("float32"), (5, 5)), (5, 5)),
        atol=0.001,
    )
    example = np.array([[0, 0, 9], [0, 0, 9], [9, 9, 9]], np.uint8)
    assert median(example)[1, 1] == 9 and np.median(np.median(example, axis=0)) == 0


def test_noise_and_decisions():
    y = np.full((128, 128, 3), 128, np.uint8)
    cfg = locked()
    assert mad(np.array([1, 2, 3])) == pytest.approx(1 / 0.6745)
    for kind, s, p in [("gaussian", 15, 0), ("impulse", 0, 0.03), ("mixed", 15, 0.03)]:
        z = degrade(y, "a", kind, s, p)
        assert np.array_equal(z, degrade(y, "a", kind, s, p))
        assert not np.array_equal(z, degrade(y, "b", kind, s, p))
        d = analyze(rgb_to_gray(z))
        assert classify(d[0], cfg["thresholds"]) == kind
        if kind == "gaussian":
            assert abs(d[0]["sigma"] - 15) < 3
        a = np.ones(y.shape[:2], bool)
        out = choose(z, a, ~a, d, cfg, True)
        assert out[1]["name"] == "identity" and np.array_equal(out[0], z)
    assert set(reject(dict(edge_ratio=0.2, delta_ab=8, reduction=0, dark_change=1), cfg)) == {
        "edge_ratio",
        "delta_ab",
        "no_reduction",
        "dark_change",
    }


def test_blend_bounds_and_color():
    x = np.stack([image()] * 3, axis=2)
    y = 255 - x[..., 0]
    assert np.array_equal(blend(x, y, 0), x)
    assert np.array_equal(blend(x, y, 1)[..., 0], y)
    a = y > 30
    f = weights(x, a, ~a)
    assert f.min() >= 0 and f.max() <= 1
    assert np.all(f[x.max(2) <= 50] == 0)
    for bad in [-0.1, 1.1, np.nan, np.inf, np.zeros((4, 8))]:
        with pytest.raises(ValueError):
            blend(x, y, bad)
    assert structural(y, y) == pytest.approx(1, abs=1e-5)
    assert structural(y, x[..., 0]) == pytest.approx(
        structural_similarity(y, x[..., 0], data_range=255), abs=1e-5
    )


def test_matching():
    a = np.array([1, 2, 3])
    assert cosine(a, a) == pytest.approx(1)
    assert cosine(a, a * 2) == pytest.approx(1) and cosine(a, a + 2) < 1
    assert cosine(a, np.zeros_like(a)) == 0
    assert cosine(np.eye(2), np.fliplr(np.eye(2))) == 0
    y = image(40)
    t = y[10:23, 17:26]
    for method in ["ncc", "cosine", "zncc", "ssd", "sad"]:
        s = similarity(y, t, method, False)
        f = similarity(y, t, method, True)
        assert np.allclose(s, f, atol=1 if method == "ssd" else 3e-6)
        idx = s.argmin() if method in ("ssd", "sad") else s.argmax()
        assert np.unravel_index(idx, s.shape) == (10, 17)
    assert match(y, t, np.zeros_like(y, bool))["status"] == "no_match"
    for sample in [image(41), image(0)]:
        with pytest.raises(ValueError):
            similarity(y, sample)
    assert not similarity(y, np.zeros((4, 4), np.uint8)).any()


def test_scale_and_nms():
    t = image(16)
    y = np.zeros((64, 64), np.uint8)
    y[9:33, 14:38] = cv2.resize(t, (24, 24))
    box = match(y, t, threshold=0.9)["matches"][0]
    assert (box["x"], box["y"], box["scale"]) == (14, 9, 1.5)
    assert iou(box, box) == 1
    assert len(suppress([box, dict(box, x=15), dict(box, x=45)])) == 2


def test_lock():
    cfg = deepcopy(locked())
    doc = dict(parameters=cfg, sha256=digest(cfg))
    assert checked(doc) == cfg
    cfg["alpha"] = 0.001
    with pytest.raises(ValueError):
        checked(doc)


@pytest.mark.parametrize("mode", ["adaptive", "research"])
def test_pipeline(mode):
    rgb = np.stack((image(64) // 2, image(64), image(64) // 3), axis=-1)
    two = process_image(rgb)
    three = process_histogram(two["rgb"], two["leaf_mask"], two["lesion_mask"], two)
    x, a, b = [three[k] for k in ("rgb", "leaf_mask", "lesion_mask")]
    original = [z.copy() for z in (x, a, b)]
    out = process_spatial(x, a, b, three, mode)
    assert np.array_equal(rgb_to_gray(out["rgb"]), out["gray"])
    assert out["quality_before"]["version"] == "2.1"
    assert out["image_id"] == three["image_id"] and out["periodic_noise"] is None
    assert all(np.array_equal(left, right) for left, right in zip(original, [x, a, b]))
    rec = process_spatial(x, a, b, dict(three, review_required=True))
    assert (
        rec["selected_filter"] == "identity" and rec["review_required"] and rec["inherited_review"]
    )
    with pytest.raises(ValueError):
        process_spatial(x, a[:-1], b, three)
    with pytest.raises(ValueError):
        process_spatial(x, a, ~a, three)
    with pytest.raises(ValueError):
        process_spatial(x[..., 0], a, b, three)
    with pytest.raises(TypeError):
        process_spatial(x.astype(float), a, b, three)
    with pytest.raises(ValueError):
        process_spatial(x, a, b, dict(three, config_sha256="wrong"))
    clean = {
        k: v for k, v in three.items() if k not in ("leaf_mask", "lesion_mask", "leaf_after", "rgb")
    }
    zero = np.zeros_like(a)
    out = process_spatial(x, zero, zero, clean)
    assert out["review_required"] and out["template_status"] == "no_match"


def test_locked_sampling_and_m5_contract():
    from experiments.m04.data import ST, OUT, read, CONFIG, cohort, records, SEED
    import pandas as pd

    if not (ST / "sources.csv").is_file():
        pytest.skip("Cần dữ liệu kiểm chứng cục bộ")
    df = cohort(records())
    assert df.groupby("split").size().to_dict() == dict(calibration=50, validation=25, held=25)
    assert df.image_id.nunique() == df.rgb_sha256.nunique() == 100 and (df.review == False).all()
    assert df.image_id.tolist() == pd.read_csv(ST / "sources.csv").image_id.tolist()
    assert read(CONFIG) == read(ST / "locked.json") and SEED == locked()["seed"]
    by_id = df.set_index("image_id").split
    for file, split in [
        ("validation", "validation"),
        ("grid", "calibration"),
        ("color_trials", "calibration"),
    ]:
        assert set(pd.read_csv(ST / (file + ".csv")).image_id.map(by_id)) == {split}
    if (OUT / "run.json").exists():
        hand = pd.read_csv(OUT / "m05_handoff.csv")
        assert hand.image_id.nunique() == len(hand) == 2152
        assert hand.inherited_review.sum() == 518
        assert hand.loc[hand.inherited_review, "review_required"].all()
        assert hand.loc[hand.inherited_review, "filter"].eq("identity").all()
        assert hand.periodic_noise.isna().all()
        assert {
            "m3_report",
            "m1_report",
            "leaf_mask",
            "lesion_mask",
            "edge_ratio",
            "noise_type",
            "residual_noise",
        } <= set(hand)


def test_contract_anomaly():
    x = np.full((40, 40, 3), 100, np.uint8)
    a = np.ones((40, 40), bool)
    b = ~a
    r = dict(
        module="M3",
        version="2.0",
        config_sha256=locked()["m3_hash"],
        image_id="test",
        mask_trusted=False,
        review_required=False,
    )
    out = process_spatial(x, a, b, r)
    assert out["m4_review"] and not out["inherited_review"]
    assert out["selected_filter"] == "identity" and out["template_uncertainty"]
    with pytest.raises(ValueError):
        process_spatial(x, a, b, r, "fast")
    with pytest.raises(ValueError):
        process_spatial(x, a, b, r, config={})
