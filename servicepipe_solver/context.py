"""Shared collaborators threaded through the arming + captcha flows.

Keeps the heavy runtime and the spjs builder lazy (built once per solve, on first use) and centralizes
the persona headers, logging, and the optional capture sink (the injectable replacement for the old
``SP_DUMP_DIR`` environment side-channel).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field

from .config import (
    DEFAULT_PERSONA,
    DEFAULT_PROFILE,
    DEFAULT_SETTINGS,
    CheckjsProfile,
    Persona,
    SolveSettings,
)
from .fingerprint import FingerprintBuilder
from .spjs import SpjsBuilder
from .transport import Transport, reusable_client
from .wasm.checkjs import CheckjsRuntime

logger = logging.getLogger("servicepipe_solver")

CaptureSink = Callable[[str, str], None]


@dataclass
class SolveContext:
    origin: str
    transport: Transport
    persona: Persona = DEFAULT_PERSONA
    profile: CheckjsProfile = DEFAULT_PROFILE
    settings: SolveSettings = DEFAULT_SETTINGS
    capture: CaptureSink | None = None
    log: logging.Logger = logger
    _runtime: CheckjsRuntime | None = field(default=None, init=False, repr=False)
    _spjs: SpjsBuilder | None = field(default=None, init=False, repr=False)

    def headers(self) -> dict[str, str]:
        return self.persona.headers()

    @property
    def client(self):
        """The reusable client to surface on a result (the transport's armed cookie store)."""
        return reusable_client(self.transport)

    @property
    def runtime(self) -> CheckjsRuntime:
        if self._runtime is None:
            self._runtime = CheckjsRuntime.load(self.profile)
        return self._runtime

    @property
    def spjs(self) -> SpjsBuilder:
        if self._spjs is None:
            self._spjs = SpjsBuilder(
                self.runtime, profile=self.profile, fingerprint=FingerprintBuilder(profile=self.profile)
            )
        return self._spjs

    def emit(self, tag: str, text: str) -> None:
        if self.capture is not None:
            self.capture(tag, text)
