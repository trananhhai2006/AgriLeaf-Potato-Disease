"""Numeric controls shared by the desktop and browser demos."""

from typing import NamedTuple


class Slider(NamedTuple):
    label: str
    minimum: float
    maximum: float
    step: int | float
    default: float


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
