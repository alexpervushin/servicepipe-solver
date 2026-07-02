"""Parsed views over the ServicePipe cookie wire format.

The ``spsc`` / ``spid`` / signed-payload cookies are underscore-joined records whose segments the
protocol reads positionally. This module gives those positions names once, so the rest of the code
reads ``spsc.timestamp`` instead of ``spsc.split("_")[0]`` and never re-derives the layout inline.

Each value object keeps the exact segment split the browser JS uses — byte-identical round-trips are
preserved (``str(Spsc.parse(x)) == x`` for a well-formed ``x``); a leading ``name=`` cookie prefix
(``spid=…``, ``oirutpspid=…``) is stripped on parse.
"""

from __future__ import annotations

from dataclasses import dataclass


def _strip_name(value: str, *names: str) -> str:
    """Drop a leading ``name=`` cookie prefix (the value may arrive bare or as ``name=value``)."""
    for name in names:
        prefix = name + "="
        if value.startswith(prefix):
            return value[len(prefix) :]
    return value


@dataclass(frozen=True)
class Spsc:
    """The ``spsc`` proof-of-work cookie, ``<timestamp>_<proof>_<tail>``.

    ``timestamp`` is the server ``SC_Timestamp`` echoed into every downstream signature; ``proof`` is
    the ``knc`` hash concatenated with the 8-hex WASM PoW; ``tail`` is the ``ojqqomaznz`` suffix.
    """

    timestamp: str
    proof: str
    tail: str

    @classmethod
    def parse(cls, value: str) -> Spsc:
        parts = _strip_name(value, "spsc", "oirutpspsc").split("_")
        return cls(
            timestamp=parts[0] if parts else "",
            proof=parts[1] if len(parts) > 1 else "",
            tail=parts[2] if len(parts) > 2 else "",
        )

    def __str__(self) -> str:
        return f"{self.timestamp}_{self.proof}_{self.tail}"


@dataclass(frozen=True)
class Spid:
    """The ``spid`` identity cookie. ``uid`` is the third segment the fingerprint pipeline binds."""

    parts: tuple[str, ...]

    @classmethod
    def parse(cls, value: str) -> Spid:
        return cls(tuple(_strip_name(value, "spid", "oirutpspid").split("_")))

    @property
    def uid(self) -> str:
        if len(self.parts) >= 3:
            return self.parts[2]
        return self.parts[-1] if self.parts else ""

    def __str__(self) -> str:
        return "_".join(self.parts)


def signed_payload_md5(payload: str) -> str:
    """The MD5-tag segment of a signed payload (``spjs`` / ``spcajs``): ``<ts>_<ji>_<rnd>_<md5>_<b64>``.

    Falls back to the second-to-last segment for the short signer variant with fewer separators.
    """
    parts = payload.split("_")
    return parts[3] if len(parts) >= 5 else parts[-2]
