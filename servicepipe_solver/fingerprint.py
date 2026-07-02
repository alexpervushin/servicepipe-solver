"""Assemble the ServicePipe VW fingerprint from a real captured template (``persona_macos.json``).

The persona is a genuine fingerprint captured offline and decoded — real navigator/screen/GPU/canvas/
audio/font values and real hashes for macOS Chrome (the only edit: ``dh.UxAWTp`` forced False, since a
real human tab has no CDP client attached). Per session we recompute only the values that depend on
the server's ``SC_Timestamp``:

  * ``zNYD`` = shuffleTimestamp(SC_Timestamp)                                    (VW field 10)
  * ``tmIl`` = WLYasvRE(getChecksumInputs(persona) + [str(zNYD)], "||")          (VW field 14)

Everything else is the real, self-consistent fingerprint, so ``tmIl`` stays valid.
"""

from __future__ import annotations

import copy

from .config import DEFAULT_PROFILE, CheckjsProfile
from .proto import vw
from .resources import load_json
from .wasm.checkjs import CheckjsRuntime


def _s(o, *path) -> str:
    for k in path:
        o = o.get(k) if isinstance(o, dict) else None
        if o is None:
            return ""
    return o if isinstance(o, str) else str(o)


def checksum_inputs(persona: dict, z_nyd: int) -> list[str]:
    """getChecksumInputs replica: the H list fed to the tmIl checksum."""
    return [
        _s(persona, "gkj", "jUYkca", "IFBPdI"),
        _s(persona, "qouUxR", "UOczz", "GCcH"),
        _s(persona, "pRT", "ji"),
        _s(persona, "VycHE", "KaUfJ"),
        _s(persona, "VycHE", "tI", "_my_"),
        _s(persona, "OrHxf", "lh", "MczRS"),
        _s(persona, "db_", "PbNb"),
        str(z_nyd),
    ]


class FingerprintBuilder:
    """Builds VW fingerprint bytes from a captured persona, per-session ``SC_Timestamp``-dependent."""

    def __init__(self, *, profile: CheckjsProfile = DEFAULT_PROFILE, persona: dict | None = None):
        self.profile = profile
        self._persona = persona if persona is not None else load_json(profile.persona_resource)
        self._schema = vw.load_schema()

    def build(
        self,
        runtime: CheckjsRuntime,
        sc_timestamp: str,
        *,
        riE: float | None = None,
        hp: int | None = None,
        zNsP: str | None = None,
        LpY: str | None = None,
    ) -> bytes:
        """Encode the VW fingerprint bytes for ``formPayload``. ``runtime`` = a CheckjsRuntime."""
        p = copy.deepcopy(self._persona)
        z = runtime.shuffle_timestamp(sc_timestamp)
        p["zNYD"] = z
        if riE is not None:
            p["riE"] = float(riE)
        if hp is not None:
            p["hp"] = int(hp)
        if zNsP is not None:
            p["zNsP"] = zNsP
        if LpY is not None:
            p["LpY"] = LpY
        p["tmIl"] = runtime.checksum(checksum_inputs(p, z), "||")
        return vw.encode(self._schema, "VW", p)
