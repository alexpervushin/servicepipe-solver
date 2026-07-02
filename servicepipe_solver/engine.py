"""Transport-free primitives — the bring-your-own-transport / low-level API.

For callers who already have a Chrome-fingerprinted transport (or a browser) and want to drive the
protocol themselves. These do no networking; you fetch the pages and attach cookies yourself.

    from servicepipe_solver.engine import parse_inline, spsc, SpjsBuilder, CheckjsRuntime

    ch = parse_inline(inline_script)
    rt = CheckjsRuntime.load()
    sc = spsc(checkjs_text, ch.options)
    spjs, _ = SpjsBuilder(rt).build(origin, ch.spid_cookie, sc)
"""

from __future__ import annotations

from . import pages
from .challenge import Challenge, compute_8hex, parse_inline, spsc
from .cookies import CookieJar
from .fingerprint import FingerprintBuilder, checksum_inputs
from .proto import nl, vw
from .spjs import SpjsBuilder
from .telemetry import TelemetrySynth
from .wasm.captcha import CaptchaRuntime
from .wasm.checkjs import CheckjsRuntime
from .wasm.detect import extract_wasm_blob, wasm_version
from .wire import Spid, Spsc


def predict_angle(image) -> float:
    """Predict the upright-correction angle for a captcha image (needs the ``[captcha]`` extra)."""
    from .angle import predict_rotation

    return predict_rotation(image)


__all__ = [
    "Challenge",
    "parse_inline",
    "compute_8hex",
    "spsc",
    "Spid",
    "Spsc",
    "SpjsBuilder",
    "FingerprintBuilder",
    "checksum_inputs",
    "CheckjsRuntime",
    "CaptchaRuntime",
    "extract_wasm_blob",
    "wasm_version",
    "vw",
    "nl",
    "pages",
    "CookieJar",
    "TelemetrySynth",
    "predict_angle",
]
