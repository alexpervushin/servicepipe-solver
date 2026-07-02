"""Rotate-captcha angle prediction.

``get_predictor()`` returns a cached :class:`~servicepipe_solver.angle.base.AnglePredictor`, raising
:class:`~servicepipe_solver.errors.CaptchaExtraNotInstalled` if the ``[captcha]`` extra is absent.
"""

from __future__ import annotations

import functools

from .base import AnglePredictor

__all__ = ["AnglePredictor", "get_predictor", "predict_rotation"]


@functools.lru_cache(maxsize=1)
def get_predictor() -> AnglePredictor:
    from .torch_ import TorchAnglePredictor

    return TorchAnglePredictor()


def predict_rotation(image) -> float:
    """Convenience: predict the upright-correction angle for a JPEG/PIL image."""
    return get_predictor().predict_rotation(image)
