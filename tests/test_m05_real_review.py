"""Review-queue output remains a human annotation aid, not an automatic verdict."""

from pathlib import Path

import numpy as np

from experiments.m05.real_review import _mask_overlay, _write_gallery


def test_review_overlay_marks_masks_without_mutating_input():
    image = np.full((16, 20, 3), 100, dtype=np.uint8)
    original = image.copy()
    leaf = np.zeros(image.shape[:2], dtype=bool)
    leaf[2:-2, 2:-2] = True
    lesion = np.zeros_like(leaf)
    lesion[7:10, 8:12] = True

    overlay = _mask_overlay(image, leaf, lesion)

    assert overlay.shape == image.shape
    assert not np.array_equal(overlay, image)
    np.testing.assert_array_equal(image, original)


def test_review_gallery_requires_explicit_human_decision(tmp_path: Path):
    row = {
        "image_id": "0123456789abcdef",
        "label": "Potato___healthy",
        "review_reasons": '["spectral_uncertainty"]',
        "peak_summary": "[]",
        "queue_group": "review_required,spectral_uncertainty",
        "selected_filter": "identity",
    }
    path = tmp_path / "review_gallery.html"

    _write_gallery(path, [row], {"review_required": 1, "spectral_uncertainty": 1})

    page = path.read_text(encoding="utf-8")
    assert "Not reviewed" in page
    assert "Needs expert review" in page
    assert "Download review CSV" in page
    assert 'data-label="Potato___healthy"' in page
    assert 'data-filter="identity"' in page
    assert "card.dataset.reasons" in page
    assert "0123456789abcdef" in page
