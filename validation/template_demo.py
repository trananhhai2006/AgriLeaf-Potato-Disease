"""Run from the package root with python -m validation.template_demo."""

import json
from pathlib import Path

import numpy as np

from modules.demo import locate

if __name__ == "__main__":
    r = locate(np.load(Path(__file__).with_name("historical.npy")))
    print(json.dumps(r, indent=2))
    b = r["matches"][0]
    assert (b["x"], b["y"], b["width"], b["height"]) == (150, 192, 24, 24)
