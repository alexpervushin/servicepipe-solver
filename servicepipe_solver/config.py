"""Single source of truth for every wire constant, version lock, and browser persona.

All the magic numbers that used to be scattered across ``build_spjs`` / ``sp_wasm`` / ``challenge`` /
``orchestrator`` live here, byte-identical. A new checkjs version = a new :class:`CheckjsProfile`; a
new browser identity = a new :class:`Persona` (its ``chrome_major`` derives the UA + client-hint
headers + the wreq TLS emulation coherently, fixing the old header/TLS version drift).
"""

from __future__ import annotations

from dataclasses import dataclass

SUPPORTED_VERSION = "fe2ee688"

APP_VERSION = 20260609
KEY_NONCE = 19088161
SHUFFLE_SEED = 1234

CAPTCHA_AR = 20260409
CAPTCHA_SR = KEY_NONCE ^ 424242

WASM_SIGNATURES: dict[str, bytes] = {
    "fe2ee688": b"SRWMoIOc",
    "fbf39f38": b"rpxFlxu",
    "97a68e71": b"cyNNTb",
}

CID_ARRAYBUFFER = 1
CID_STRING = 2
CID_INT32ARRAY = 7
CID_STRINGARRAY = 10
CID_UINT8ARRAY = 13


@dataclass(frozen=True)
class CheckjsProfile:
    """A checkjs version bundled with this package: which assets and constants pin to it.

    Only ``fe2ee688`` is shipped today (see :data:`DEFAULT_PROFILE`). Supporting another version
    means re-extracting its schema/persona and adding a profile — no edits to the core code.
    """

    version: str = SUPPORTED_VERSION
    wasm_resource: str = "checkjs_fe2ee688.wasm"
    captcha_wasm_resource: str = "captcha.wasm"
    schema_resource: str = "vw_schema.json"
    persona_resource: str = "persona_macos.json"
    app_version: int = APP_VERSION
    key_nonce: int = KEY_NONCE
    shuffle_seed: int = SHUFFLE_SEED


DEFAULT_PROFILE = CheckjsProfile()


@dataclass(frozen=True)
class Persona:
    """A coherent browser identity.

    ``chrome_major`` is the single knob: the UA, the ``sec-ch-ua`` client hints, and the wreq TLS
    emulation are all derived from it, so they can never drift apart (the old code advertised
    Chrome 149 in headers while emulating Chrome 143 at the TLS layer — the documented failure mode).
    The default matches the shipped ``persona_macos.json`` fingerprint (macOS Chrome 149).
    """

    chrome_major: int = 149
    platform: str = "macOS"
    accept_language: str = "en-US,en;q=0.9"

    @property
    def user_agent(self) -> str:
        return (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
            f"(KHTML, like Gecko) Chrome/{self.chrome_major}.0.0.0 Safari/537.36"
        )

    @property
    def sec_ch_ua(self) -> str:
        v = self.chrome_major
        return f'"Chromium";v="{v}", "Google Chrome";v="{v}", "Not?A_Brand";v="24"'

    def headers(self) -> dict[str, str]:
        """The default request headers, coherent with this persona."""
        return {
            "User-Agent": self.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": self.accept_language,
            "Upgrade-Insecure-Requests": "1",
            "sec-ch-ua": self.sec_ch_ua,
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": f'"{self.platform}"',
        }


DEFAULT_PERSONA = Persona()


@dataclass(frozen=True)
class SolveSettings:
    """Per-solve behavioural knobs for the arming + captcha loops.

    These govern the *solve* control flow — how many escalation stages to re-arm through, how long to
    pause like a human before the first product hit, how many captcha attempts to make — not the wire
    protocol. Network-level knobs such as request timeouts live on the transport instead (see
    :class:`~servicepipe_solver.transport.WreqTransport`), because the transport is an injectable seam
    that never sees the solve context.
    """

    max_stages: int = 8
    warmup_delay_s: float = 1.5
    captcha_max_attempts: int = 4


DEFAULT_SETTINGS = SolveSettings()
