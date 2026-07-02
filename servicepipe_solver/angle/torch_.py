"""RotNetR-based angle predictor (the ``[captcha]`` extra).

Model: RotNetR (RegNet_Y_3.2GF backbone, 128-class ~2.8 deg resolution) from
lumina37/rotate-captcha-crack (Unlicense), vendored under ``_vendor``. Pure local CPU inference via
torch; weights are fetched on first use (see :mod:`.weights`). torch is imported lazily so the base
package installs without it.
"""

from __future__ import annotations

import io

from ..errors import CaptchaExtraNotInstalled
from .weights import ensure_weights


class TorchAnglePredictor:
    """Lazy-loads torch + the vendored model; predicts the upright angle for a captcha image."""

    def __init__(self) -> None:
        try:
            import torch
            from PIL import Image

            from .._vendor.rotate_captcha_crack.model import RotNetR
            from .._vendor.rotate_captcha_crack.utils import get_state_dict, process_captcha
        except ImportError as e:
            raise CaptchaExtraNotInstalled(str(e)) from e

        self._torch = torch
        self._Image = Image
        self._process = process_captcha
        self._dev = torch.device("cpu")
        model = RotNetR(cls_num=128, train=False)
        model.load_state_dict(get_state_dict(ensure_weights()))
        self._model = model.to(self._dev).eval()

    def predict_rotation(self, image) -> float:
        """Return the clockwise correction angle (degrees, [0, 360)) to upright the image."""
        Image = self._Image
        img = image if isinstance(image, Image.Image) else Image.open(io.BytesIO(image))
        img = img.convert("RGB")
        with self._torch.no_grad():
            ts = self._process(img, target_size=224).to(self._dev)
            return float(self._model.predict(ts)) * 360.0
