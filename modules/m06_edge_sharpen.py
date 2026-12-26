"""M6 public API plus grayscale comparisons for the classroom CLI."""

import numpy as np

from .m01_core.basic_metrics import measure
from .m06_edges import DETECTORS, _edges, _sharpen, process_edges

__all__ = ["compare", "process_edges"]


def compare(
    y: np.ndarray,
    source: dict,
    location: dict,
    amount: float = 0.5,
    canny: tuple[int, int] = (50, 150),
) -> tuple:
    """Preserve the candidate separately and measure each detector on the applied plane."""
    leaf, lesion = source["leaf_mask"], source["lesion_mask"]
    rgb, metrics = _sharpen(
        np.repeat(y[:, :, None], 3, axis=2), leaf, lesion, "laplacian", amount, 1.0
    )
    trial = rgb[:, :, 0]
    allowed = (
        not source["review_required"]
        and metrics["protected_pixels_unchanged"]
        and metrics["newly_clipped_fraction"] <= 0.01
        and (metrics["edge_magnitude_ratio"] is None or metrics["edge_magnitude_ratio"] >= 0.9)
        and metrics["changed_pixels"] > 0
    )
    applied = trial if allowed else y
    maps = {k: _edges(applied, k, *canny)[0].astype("uint8") * 255 for k in DETECTORS}
    box = location["matches"][:1]
    local = {}
    if box:
        b = box[0]
        i, j = b["y"], b["x"]
        for k, a in maps.items():
            local[k] = int(np.count_nonzero(a[i : i + b["height"], j : j + b["width"]]))
    return (
        applied,
        maps,
        trial,
        {
            "G": {
                k: measure(a)["sharpness"]
                for k, a in zip(["before", "illustration", "applied"], [y, trial, applied])
            },
            "laplacian_applied": allowed,
            "decision": (
                "applied"
                if allowed
                else "disabled"
                if not amount
                else "upstream_review"
                if source["review_required"]
                else "no_change"
                if not metrics["changed_pixels"]
                else "safety_veto"
            ),
            "trial": metrics,
            "upstream_review": source["review_required"],
            "detector": "canny",
            "reason": f"Canny {canny[0]}/{canny[1]}: thin edges and hysteresis, no ground-truth ranking",
            "edge_pixels": {k: int(np.count_nonzero(a)) for k, a in maps.items()},
            "template_status": location["status"],
            "box": box,
            "box_edge_pixels": local,
        },
    )
