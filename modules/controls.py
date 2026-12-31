"""Parameters shared by the command line, experiments and interactive demos."""

from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

FAMILIES = ("gaussian", "butterworth", "ideal")


class Slider(NamedTuple):
    label: str
    minimum: float
    maximum: float
    step: int | float
    default: int | float


SLIDERS = {
    "gamma": Slider("Gamma", 0.2, 2.5, 0.05, 1.0),
    "low": Slider("A · ROI", 0, 254, 1, 33),
    "high": Slider("B · ROI", 1, 255, 1, 78),
    "kernel": Slider("Cạnh lọc", 3, 15, 2, 5),
    "sigma": Slider("Sigma · px", 0.2, 4, 0.1, 1),
    "d0": Slider("D0 · chu kỳ/px", 0.01, 0.50, 0.01, 0.18),
    "order": Slider("Bậc Butterworth", 1, 12, 1, 2),
    "amount": Slider("Làm nét", 0, 1, 0.05, 0.5),
    "canny-low": Slider("Canny thấp", 0, 500, 1, 50),
    "canny-high": Slider("Canny cao", 1, 800, 1, 150),
}


@dataclass(frozen=True)
class Options:
    """One pipeline run. The interactive sliders use narrower ranges than the CLI."""

    input: Path
    output: Path
    gamma: float | None = None  # M1 selects the exponent unless explicitly supplied.
    low: int = SLIDERS["low"].default
    high: int = SLIDERS["high"].default
    kernel: int = SLIDERS["kernel"].default
    d0: float = SLIDERS["d0"].default
    seed: int = 607
    sigma: float = float(SLIDERS["sigma"].default)
    order: int = SLIDERS["order"].default
    family: str = "gaussian"
    amount: float = SLIDERS["amount"].default
    canny_low: int = SLIDERS["canny-low"].default
    canny_high: int = SLIDERS["canny-high"].default

    def __post_init__(self):
        if not self.input.is_file():
            raise ValueError("input file not found")
        if self.gamma is not None and not 0 < self.gamma < float("inf"):
            raise ValueError("gamma must be positive and finite")
        if not 0 <= self.low < self.high <= 255 or not 0 <= self.canny_low < self.canny_high <= 2040:
            raise ValueError("require 0 <= low < high <= 255 and 0 <= Canny low < high <= 2040")
        if self.kernel not in range(3, 16, 2) or not 0.1 <= self.sigma <= 20 or self.seed < 0:
            raise ValueError("require odd kernel 3..15, sigma 0.1..20 and seed >= 0")
        if self.family not in FAMILIES or not 1e-6 <= self.d0 <= 0.5 or not 1 <= self.order <= 32:
            raise ValueError("check filter family, 1e-6 <= d0 <= 0.5 and order 1..32")
        if not 0 <= self.amount <= 1:
            raise ValueError("require amount 0..1")
