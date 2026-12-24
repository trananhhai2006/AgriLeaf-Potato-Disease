"""Kiểm thử API M6 dò biên/làm nét và M7 PNG không mất dữ liệu."""

import numpy as np
import pytest

from modules.m05_core.config import digest, locked
from modules.m06_edges import process_edges
from modules.m07_compression import compress_image, decode_png


def sample():
    image = np.full((48, 52, 3), 100, dtype=np.uint8)
    image[12:36, 14:38] = 150
    leaf = np.zeros(image.shape[:2], dtype=bool)
    leaf[4:-4, 4:-4] = True
    lesion = np.zeros_like(leaf)
    lesion[20:25, 20:25] = True
    report = {
        "module": "M5",
        "version": locked()["version"],
        "config_sha256": digest(locked()),
        "image_id": "fixture",
        "review_required": False,
        "mask_trusted": True,
        "review_reasons": [],
        "rgb": image,
    }
    return image, leaf, lesion, report


@pytest.mark.parametrize("detector", ["canny", "sobel", "prewitt", "laplacian"])
def test_edge_detectors_return_bounded_maps(detector):
    image, leaf, lesion, report = sample()
    result = process_edges(image, leaf, lesion, report, detector=detector)
    assert result["edge_map"].shape == image.shape[:2]
    assert result["leaf_edge_map"].shape == image.shape[:2]
    assert result["edge_magnitude"].dtype == np.uint8
    assert np.array_equal(result["leaf_edge_map"], result["edge_map"] & leaf)
    assert np.array_equal(result["rgb"], image)


@pytest.mark.parametrize("method", ["unsharp", "laplacian"])
def test_sharpen_requires_clear_upstream_and_protects_regions(method):
    image, leaf, lesion, report = sample()
    blurred = np.full_like(image, 100)
    blurred[:, 12:40] = 130
    original = blurred.copy()
    report["rgb"] = blurred
    result = process_edges(
        blurred, leaf, lesion, report, sharpen=True, sharpen_method=method
    )
    assert result["selected_sharpening"] == method
    assert result["sharpening_metrics"]["changed_pixels"] > 0
    assert np.array_equal(blurred[~(leaf & ~lesion)], original[~(leaf & ~lesion)])
    assert np.array_equal(result["rgb"][~(leaf & ~lesion)], blurred[~(leaf & ~lesion)])
    assert not result["review_required"]

    report["review_required"] = True
    blocked = process_edges(blurred, leaf, lesion, report, sharpen=True)
    assert blocked["inherited_review"] and blocked["review_required"]
    assert blocked["selected_sharpening"] == "identity"
    assert np.array_equal(blocked["rgb"], blurred)


def test_m6_reduces_sharpening_strength_to_avoid_clipping():
    image, leaf, lesion, report = sample()
    image[:] = 100
    image[12:36, 14:38] = 250
    report["rgb"] = image
    result = process_edges(image, leaf, lesion, report, sharpen=True, amount=0.5)
    metrics = result["sharpening_metrics"]
    assert result["selected_sharpening"] == "unsharp"
    assert metrics["amount"] < 0.5
    assert metrics["newly_clipped_fraction"] <= 0.01
    assert any(trial["reasons"] == ["excessive_clipping"] for trial in metrics["attempts"])


def test_m6_rejects_invalid_contract_and_parameters():
    image, leaf, lesion, report = sample()
    with pytest.raises(ValueError):
        process_edges(image, leaf, lesion, dict(report, version="wrong"))
    with pytest.raises(ValueError):
        process_edges(image, leaf, lesion, report, detector="unknown")
    with pytest.raises(ValueError):
        process_edges(image, leaf, lesion, report, canny_thresholds=(150, 50))
    with pytest.raises(ValueError):
        process_edges(image, leaf, lesion, report, amount=0)


def test_m6_blocks_upstream_risk_and_marks_ineffective_sharpening():
    image, leaf, lesion, report = sample()
    report["spectral_uncertainty"] = True
    blocked = process_edges(image, leaf, lesion, report, sharpen=True)
    assert blocked["review_required"]
    assert blocked["selected_sharpening"] == "identity"

    constant = np.full_like(image, 100)
    report["rgb"] = constant
    del report["spectral_uncertainty"]
    unchanged = process_edges(constant, leaf, lesion, report, sharpen=True)
    assert unchanged["selected_sharpening"] == "identity"
    assert "no_sharpening_effect" in unchanged["review_reasons"]


@pytest.mark.parametrize("level", [0, 6, 9])
def test_png_round_trip_is_pixel_exact_and_keeps_provenance(level):
    image, leaf, lesion, report = sample()
    m6 = process_edges(image, leaf, lesion, report)
    compressed = compress_image(m6["rgb"], m6, compression_level=level)
    assert compressed["round_trip_exact"]
    assert compressed["max_absolute_error"] == 0
    assert compressed["decoded_rgb"].dtype == np.uint8
    assert np.array_equal(compressed["decoded_rgb"], m6["rgb"])
    assert np.array_equal(decode_png(compressed["encoded"]), image)
    assert compressed["image_id"] == m6["image_id"]
    assert compressed["review_required"] == m6["review_required"]
    assert compressed["compressed_size_bytes"] > 0


def test_m7_rejects_invalid_data_contract_and_level():
    image, leaf, lesion, report = sample()
    m6 = process_edges(image, leaf, lesion, report)
    with pytest.raises(ValueError):
        compress_image(image, dict(m6, image_id=""))
    with pytest.raises(ValueError):
        compress_image(image, m6, compression_level=10)
    with pytest.raises(ValueError):
        compress_image(image[:, :, :2], m6)
    with pytest.raises(ValueError):
        decode_png(b"not a png")
