"""ServicePipe bootstrap-challenge parsing + the ``spsc`` proof-of-work.

The bootstrap page defines ``get_options()``, ``get_cookie_spid()``, ``get_cookie_spsn()``,
``get_location()`` inline and loads an obfuscated checkjs with an embedded WASM. This module parses
that page and computes the 8-hex ``spsc`` PoW segment via the embedded WASM (the PoW function name
rotates per challenge, so it is auto-detected by signature — version-agnostic).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from html import unescape
from typing import Any, Final

import wasmtime

from .errors import ChallengeError
from .wasm.detect import extract_wasm_blob
from .wasm.runtime import AssemblyScriptRuntime

INLINE_RE: Final = re.compile(r'<script type="text/javascript">\s*(.*?)</script>', re.DOTALL)
CHECKJS_URL_RE: Final = re.compile(r'src="(https://[^"]*checkjs[^"]*\.js)"')
_OPTIONS_RE: Final = re.compile(r"get_options\(\)\s*\{\s*return JSON\.parse\(\'(.*?)\'\)")
_SPID_RE: Final = re.compile(r'get_cookie_spid\(\)\s*\{\s*return\s*"([^"]+)"')
_SPSN_RE: Final = re.compile(r'get_cookie_spsn\(\)\s*\{\s*return\s*"([^"]+)"')
_LOCATION_RE: Final = re.compile(r'get_location\(\)\s*\{\s*return\s*"([^"]+)"')
_HEX8_RE: Final = re.compile(r"[0-9a-f]{8}")


@dataclass
class Challenge:
    """A parsed bootstrap challenge.

    ``spid_cookie``/``spsn_cookie`` are ``name=value`` strings with the REAL cookie name (``spid`` in
    a plain challenge, ``oirutpspid``/``spsn`` in the recovery interstitial). ``location`` is the
    ``get_location()`` bless URL the real JS navigates to after computing spsc.
    """

    options: dict[str, Any]
    spid_cookie: str
    spsn_cookie: str | None
    location: str | None


@dataclass
class ArmedStage:
    """One armed bootstrap stage: the parsed challenge plus the tokens computed for it.

    Flow A builds this per stage; if the site then serves a rotate-captcha, the most recent stage is
    handed to flow B as its starting arming context (rather than a positional tuple).
    """

    challenge: Challenge
    spsc: str
    spid: str
    spjs: str


def parse_inline(inline: str) -> Challenge:
    """Parse the inline bootstrap script into a :class:`Challenge`."""
    options_match = _OPTIONS_RE.search(inline)
    spid_match = _SPID_RE.search(inline)
    if not options_match or not spid_match:
        raise ChallengeError("could not parse get_options()/get_cookie_spid()")
    spsn_match = _SPSN_RE.search(inline)
    location_match = _LOCATION_RE.search(inline)
    return Challenge(
        options=json.loads(options_match.group(1)),
        spid_cookie=spid_match.group(1),
        spsn_cookie=spsn_match.group(1) if spsn_match else None,
        location=unescape(location_match.group(1)) if location_match else None,
    )


def compute_8hex(checkjs: str, options: dict[str, Any]) -> str:
    """Compute the 8-hex spsc PoW segment via the WASM embedded in checkjs (function auto-detected)."""
    rt = AssemblyScriptRuntime(extract_wasm_blob(checkjs))
    knc_seed = options["kncdipiytd"]
    iam_seed = options["iamehkqlib"]
    difficulty = int(options["woprmswjtq"])
    modulus = int(options["bmdxprfwqa"])
    i32_repr = str(wasmtime.ValType.i32())

    for export in rt.module.exports:
        sig = export.type
        if (
            not isinstance(sig, wasmtime.FuncType)
            or len(sig.params) != 6
            or len(sig.results) != 1
            or any(str(p) != i32_repr for p in sig.params)
        ):
            continue
        try:
            rt.set_args_len(4)
            candidate = rt.exports[export.name]
            out = rt.try_read_string(
                candidate(
                    rt.store, difficulty, modulus, rt.new_string(knc_seed), rt.new_string(iam_seed), 0, 0
                )
            )
        except Exception:  # noqa: BLE001,S112
            continue
        if out and _HEX8_RE.fullmatch(out):
            return out

    raise ChallengeError("spsc WASM function not found")


def spsc(checkjs: str, options: dict[str, Any]) -> str:
    """Assemble the full spsc cookie: ``<ts>_<knc_hash><8hex>_<ojqqomaznz>``."""
    ts, knc = options["kncdipiytd"].split("_", 1)
    return f"{ts}_{knc}{compute_8hex(checkjs, options)}_{options['ojqqomaznz'].lstrip('_')}"
