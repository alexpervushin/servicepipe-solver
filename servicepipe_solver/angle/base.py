"""The angle-predictor interface (so flow B does not hard-depend on torch)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class AnglePredictor(Protocol):
    """Predicts the clockwise correction angle (degrees, [0, 360)) that uprights a captcha image."""

    def predict_rotation(self, image) -> float: ...
