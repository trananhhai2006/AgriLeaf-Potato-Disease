"""Kiểm chứng độc lập các phép đo và cấu trúc bàn giao của M1."""

import json

import cv2
import numpy as np
import pandas as pd
import pytest
from PIL import Image
from scipy.stats import entropy

from modules import m01_quality as m

I4 = np.array([[255, 102, 51, 0], [51, 153, 204, 153],
               [153, 0, 153, 255], [102, 51, 0, 102]], dtype=np.uint8)


@pytest.mark.parametrize("repeat, expected", [(1, .48639395207037367), (2, .5431282614147284)])
def test_cse456(repeat, expected):
    a = np.tile(I4, (repeat, repeat))
    assert m.measure(a) == pytest.approx(dict(
        mean=.4375, variance=.10109375, entropy=2.48345859334435, sharpness=expected
    ), abs=1e-12)
    np.testing.assert_array_equal(m.histogram(a)[::51], np.array([3, 3, 3, 4, 1, 2])*repeat**2)


@pytest.mark.parametrize("value", [0, 255, 123])
def test_constant(value):
    a = np.full((9, 7), value, np.uint8)
    assert m.measure(a) == pytest.approx(
        dict(mean=value/255, variance=0, entropy=0, sharpness=0), abs=1e-14)


def test_high_contrast_and_boundaries():
    a = np.array([[0, 255], [255, 0]], dtype=np.uint8)
    gx, gy = m.gradients(a)
    np.testing.assert_array_equal(gx, [[255, -255], [0, 0]])
    np.testing.assert_array_equal(gy, [[255, 0], [-255, 0]])
    assert m.measure(a) == pytest.approx(
        dict(mean=.5, variance=.25, entropy=1, sharpness=(np.sqrt(2)+2)/4))


def test_rgb_order_rounding_and_opencv():
    a = np.array([[[255, 0, 0], [0, 255, 0], [0, 0, 255], [0, 0, 250]]], np.uint8)
    np.testing.assert_array_equal(m.rgb_to_gray(a), [[76, 150, 29, 29]])
    rgb = np.random.default_rng(42).integers(0, 256, (128, 128, 3), np.uint8)
    gray = m.rgb_to_gray(rgb)
    assert gray.dtype == np.uint8
    ref = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    assert np.abs(gray.astype(int) - ref).max() <= 1


@pytest.mark.parametrize("shape", [(1, 1), (1, 9), (3, 1), (63, 57)])
def test_reference(shape):
    u = np.random.default_rng(17).integers(0, 256, shape, np.uint8)
    i = u / 255
    dx = cv2.filter2D(i, -1, np.array([[-1., 1.]]), anchor=(0, 0),
                      borderType=cv2.BORDER_REPLICATE)
    dy = cv2.filter2D(i, -1, np.array([[-1.], [1.]]), anchor=(0, 0),
                      borderType=cv2.BORDER_REPLICATE)
    hist = cv2.calcHist([u], [0], None, [256], [0, 256]).ravel()
    np.testing.assert_array_equal(m.histogram(u), hist)
    assert m.measure(u) == pytest.approx(dict(
        mean=i.mean(), variance=i.var(), entropy=entropy(hist.astype(float), base=2),
        sharpness=cv2.magnitude(dx, dy).mean()), abs=1e-12)


@pytest.mark.parametrize("bad", [np.array([]), np.zeros((2, 2)), I4[:, :, None]])
def test_invalid_input(bad):
    with pytest.raises(ValueError):
        m.measure(bad)
    with pytest.raises(ValueError):
        m.rgb_to_gray(bad)


def test_flags_and_strict_thresholds():
    metrics = dict(mean=.2, variance=.1, entropy=5., sharpness=.01)
    limits = dict(dark=.2, bright=.8, low_contrast=.1, low_entropy=5., blur=.01)
    assert not any(m.diagnose(metrics, limits).values())
    assert not any(m.diagnose(dict(metrics, mean=.8), limits).values())
    for v in [0, 255]:
        flags = m.diagnose(m.measure(np.full((4, 4), v, np.uint8)), limits)
        assert flags == dict(dark=v == 0, bright=v == 255, low_contrast=True,
                             low_entropy=True, blur=True)


def test_calibration_independent_of_row_order():
    frame = pd.DataFrame({"image": [str(i) for i in range(20)], "label": ["a", "b"]*10})
    for key in m.METRICS:
        frame[key] = np.arange(20)
    mask = m.split_calibration(frame)
    assert frame[mask].groupby("label").size().tolist() == [8, 8]
    assert mask.equals(m.split_calibration(frame.iloc[::-1]).sort_index())
    assert m.thresholds(frame)["bright"] == pytest.approx(18.05)
    assert m.thresholds(frame)["blur"] == pytest.approx(.95)
    with pytest.raises(ValueError):
        m.thresholds(frame.iloc[:0])


def test_same_name_in_two_labels(tmp_path):
    source, out = tmp_path / "in", tmp_path / "out"
    for label, value in (("a", 0), ("b", 255)):
        (source / label).mkdir(parents=True)
        for name in ["same.JPG", "second.jpg"]:
            Image.new("RGB", (8, 5), (value,)*3).save(source / label / name)
    from experiments.m01.baseline import run
    assert run(source, out)["images"] == 4
    assert len(pd.read_csv(out / "quality.csv")) == 4
    for label, value in (("a", 0), ("b", 255)):
        folder = out / label / "same.JPG"
        gray = np.load(folder / "01_gray.npy")
        assert gray.shape == (5, 8) and gray.dtype == np.uint8
        assert np.all(gray == value)
        record = json.loads((folder / "qa_baseline.json").read_text(encoding="utf-8"))
        assert record["image"] == f"{label}/same.JPG"
        assert record["mean"] == value/255
        with Image.open(folder / "histogram.png") as plot:
            plot.verify()
