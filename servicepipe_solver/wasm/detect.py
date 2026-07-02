"""Locate and version-identify the WASM blob embedded in a checkjs script.

One place for what used to be two parallel regex/version schemes (the orchestrator's quoted-blob
matcher and the challenge parser's unquoted one). The base64 blob is quoted the same way in raw
(``x("AGFzbQ...")``) and decoded (``atob("AGFzbQ...")``) checkjs, so a single greedy pattern on the
text captures it either way (it stops at the closing quote).
"""

from __future__ import annotations

import base64
import hashlib
import re

from ..config import WASM_SIGNATURES
from ..errors import ChallengeError

_WASM_B64_RE = re.compile(r"(AGFzbQ[A-Za-z0-9+/]+=*)")


def extract_wasm_blob(checkjs: str) -> bytes:
    """Return the decoded WASM binary embedded in ``checkjs``."""
    m = _WASM_B64_RE.search(checkjs)
    if not m:
        raise ChallengeError("WASM blob not found in checkjs")
    return base64.b64decode(m.group(1))


def wasm_version(checkjs: str) -> str:
    """Identify the checkjs WASM version by a signature export; md5 fallback."""
    m = _WASM_B64_RE.search(checkjs)
    if not m:
        return "no-wasm"
    try:
        blob = base64.b64decode(m.group(1))
    except Exception:
        return "b64-fail"
    for ver, sig in WASM_SIGNATURES.items():
        if sig in blob:
            return ver
    return f"unknown({hashlib.md5(blob).hexdigest()[:8]},{len(blob)}b)"
