"""servicepipe-solver — pure-Python solver for the ServicePipe anti-bot.

Public API::

    from servicepipe_solver import solve
    res = await solve("https://example.com/product/...", allow_captcha=True)
    if res.ok:
        page = await res.client.get(url, cookies=res.cookies)

See :mod:`servicepipe_solver.engine` for the transport-free primitives (bring-your-own transport)
and :mod:`servicepipe_solver.contrib.scrapy` for the Scrapy integration.
"""

from __future__ import annotations

import logging

from .config import (
    DEFAULT_PERSONA,
    DEFAULT_PROFILE,
    DEFAULT_SETTINGS,
    CheckjsProfile,
    Persona,
    SolveSettings,
)
from .errors import (
    CaptchaExtraNotInstalled,
    ChallengeError,
    SolverError,
    TransportError,
    WasmError,
)
from .result import Flow, SolveResult
from .solver import SPSolver, dir_capture_sink, solve
from .transport import Response, Transport, WreqTransport

__version__ = "0.1.0"

logging.getLogger(__name__).addHandler(logging.NullHandler())

__all__ = [
    "__version__",
    "solve",
    "SPSolver",
    "dir_capture_sink",
    "Flow",
    "SolveResult",
    "Transport",
    "Response",
    "WreqTransport",
    "Persona",
    "CheckjsProfile",
    "SolveSettings",
    "DEFAULT_PERSONA",
    "DEFAULT_PROFILE",
    "DEFAULT_SETTINGS",
    "SolverError",
    "ChallengeError",
    "WasmError",
    "TransportError",
    "CaptchaExtraNotInstalled",
]
