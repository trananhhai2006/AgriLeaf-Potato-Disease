"""Mốc cố định trích trực tiếp từ mã e4ec202 trên ảnh tái tạo được."""
import json

import numpy as np
import pytest

from modules import m01_quality as m
from modules.m01_core import config, sharpness
from modules.m01_core.quality_policy import recommend
from experiments.m01.integrity import relocated


@pytest.mark.parametrize("mode,blur,noise,targets", [
    ("fast", -10.471971946462425, .5075622567347402, ["Review", "M4"]),
    ("adaptive", -6.391932261589376, .5075622567347402, ["Review", "Review", "M4"]),
    ("research", -6.391932261589376, 18.59645744121658, ["Review", "M4"]),
])
def test_frozen_report(mode, blur, noise, targets):
    rgb = np.random.default_rng(456).integers(0, 256, (64, 64, 3), dtype=np.uint8)
    mask = np.indices((64, 64))[0] > 16
    before = rgb.copy(), mask.copy()
    r = m.assess_quality(rgb, mask, mode)
    assert (r["module"], r["version"], r["mode"]) == ("M1", "2.1", mode)
    assert r["mask_status"] == "provisional"
    expected = dict(mean=.49740923713235297, variance=.037002964214103456,
                    entropy=7.584544554862017, sharpness=.3430982818743208,
                    lap=.7719408671785346, ten=.8390056483684158)
    for k, v in expected.items():
        assert r["quality_metrics"][k] == pytest.approx(v, abs=1e-12, rel=0)
    # Độ rộng biên phụ thuộc phép cộng dồn dấu phẩy động 32 bit của OpenCV.
    np.testing.assert_allclose([r["degradation_scores"][k] for k in ("blur", "noise")],
                               [blur, noise], atol=2e-5, rtol=0)
    assert [k for k, flag in r["quality_flags"].items() if flag] == ["noise"]
    assert [s["target"] for s in r["recommendations"]] == targets
    assert r["review_required"]
    assert (r["quality_metrics"]["maps"] is not None) == (mode == "research")
    assert (r["quality_flags"]["jpeg"] is None) == (mode == "fast")
    assert np.array_equal(rgb, before[0]) and np.array_equal(mask, before[1])
    other = m.assess_quality(rgb, mask, mode, config.portable())
    for report in (r, other):
        assert report.pop("processing_time_ms") > 0
        json.dumps(report, allow_nan=False)
    assert r == other


def test_reference_boundary_and_disagreement():
    p = config.portable()["previous"]
    cut = p["cuts"]["E"]
    assert not sharpness.detect_blur_reference(cut, p)
    assert sharpness.detect_blur_reference(np.nextafter(cut, np.inf), p)
    for primary in (True, False):
        assert sharpness.evaluate_blur_disagreement(primary, primary) is None
        note = sharpness.evaluate_blur_disagreement(primary, not primary)
        action = recommend({"blur": primary}, [note])
        assert action["review_required"] and action["uncertainty"]["status"] == "Uncertain"
        assert action["recommendations"][0]["target"] == "Review"


def test_adapter_and_archives():
    assert m.__all__ == ["assess_quality"]
    assert m.OUTPUT == m.ROOT / "outputs/m01"
    assert relocated("outputs/m01_v21/parameters.json") == m.ROOT / "outputs/research/m01/v21/parameters.json"
    assert relocated("outputs/m01_v2/a") == m.ROOT / "outputs/research/m01/v2/a"
    for path in ("outputs/m01/quality.csv", "outputs/m02/run.json", "data/raw/color/a"):
        assert relocated(path) == m.ROOT / path
    with pytest.raises(ValueError):
        relocated("outputs/../secrets")


def test_api_rejects_incomplete_config_and_invalid_context():
    x = np.zeros((16, 16, 3), np.uint8)
    with pytest.raises(ValueError):
        m.assess_quality(x, config={"version": "2.1"})
    with pytest.raises(TypeError):
        m.assess_quality(x, image_id=23)
    with pytest.raises(TypeError):
        m.assess_quality(x, mask_trusted="False")
    assert m.assess_quality(x)["mode"] == "adaptive"
