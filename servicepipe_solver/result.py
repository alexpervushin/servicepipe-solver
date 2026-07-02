"""The public result type returned by :func:`servicepipe_solver.solve`."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class Flow(StrEnum):
    """Which path the solve took (or why it stopped)."""

    OPEN = "open"
    ARMED_A = "armed_a"
    CAPTCHA_B = "captcha_b"
    FORBIDDEN = "forbidden"
    VERSION_MISMATCH = "version_mismatch"
    FAILED = "failed"
    ERROR = "error"


@dataclass
class SolveResult:
    """Outcome of a solve. On success, ``cookies`` + ``client`` are a reusable armed session.

    Attach ``cookies`` to every subsequent request to the same origin (ServicePipe cookies are set by
    JS, not ``Set-Cookie``), or reuse ``client`` (its cookie store is already armed).
    """

    ok: bool
    flow: Flow
    status: int = 0
    body_len: int = 0
    version: str = "?"
    cookies: dict[str, str] = field(default_factory=dict)
    note: str = ""
    client: Any = None

    def __str__(self) -> str:
        tag = "ok" if self.ok else "fail"
        return (
            f"[{tag}] {self.flow.value} status={self.status} len={self.body_len} "
            f"ver={self.version} cookies={list(self.cookies)} {self.note}".strip()
        )
