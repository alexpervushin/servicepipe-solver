"""End-to-end pure-Python ``spjs`` builder for ServicePipe checkjs fe2ee688.

Chain (no browser, no JS engine — wasmtime only):

  1. assemble the VW fingerprint protobuf (:class:`FingerprintBuilder`), incl. self-consistent tmIl
  2. ``__spd``  = initClientState(origin)
  3. ``ref``    = initPayloadManager(spd, KEY, APP_VERSION, ID_Uid, SC_Timestamp)
  4. ``spjs``   = formPayload(ref, fingerprint_bytes, SC_ts)
                  -> ``<ts>_<jiHex>_<rndHex>_<md5tag>_<b64>``

``KEY = KEY_NONCE ^ floor(1234567890 * random())`` is a per-session nonce the WASM binds;
``ID_Uid = spid.split('_')[2]``, ``SC_Timestamp = spsc.split('_')[0]``.
"""

from __future__ import annotations

import random

from .config import DEFAULT_PROFILE, CheckjsProfile
from .fingerprint import FingerprintBuilder
from .wasm.checkjs import CheckjsRuntime
from .wire import Spid, Spsc


class SpjsBuilder:
    """Signs a VW fingerprint into the ``spjs`` cookie for one checkjs runtime."""

    def __init__(
        self,
        runtime: CheckjsRuntime,
        *,
        profile: CheckjsProfile = DEFAULT_PROFILE,
        fingerprint: FingerprintBuilder | None = None,
    ):
        self.runtime = runtime
        self.profile = profile
        self.fingerprint = fingerprint or FingerprintBuilder(profile=profile)

    def build(self, origin: str, spid: str, spsc: str, *, key: int | None = None) -> tuple[str, bytes]:
        """Return ``(spjs, fingerprint_bytes)``. ``origin`` e.g. ``https://www.onlinetrade.ru``."""
        sc_ts = Spsc.parse(spsc).timestamp
        id_uid = Spid.parse(spid).uid

        if key is None:
            key = self.profile.key_nonce ^ (int(random.random() * 1234567890) & 0x7FFFFFFF)

        fp_bytes = self.fingerprint.build(self.runtime, sc_ts)
        spd = self.runtime.init_client_state(origin)
        ref = self.runtime.init_payload_manager(spd, key, self.profile.app_version, id_uid, sc_ts)
        spjs = self.runtime.form_payload(ref, fp_bytes, sc_ts)
        return spjs, fp_bytes
