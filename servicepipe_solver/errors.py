"""Exception taxonomy for the solver.

Callers can catch :class:`SolverError` to trap everything this library raises, or narrow to a
specific subclass. Recoverable *outcomes* of a solve attempt (forbidden, version mismatch, captcha
required, …) are reported on :class:`~servicepipe_solver.result.SolveResult`; these exceptions are for
genuine errors (parse failures, WASM traps, a missing optional dependency).
"""

from __future__ import annotations


class SolverError(Exception):
    """Base class for every error raised by servicepipe-solver."""


class ChallengeError(SolverError):
    """Failed to parse a ServicePipe bootstrap challenge or compute its proof-of-work."""


class WasmError(SolverError):
    """A WASM export trapped or a required export/function could not be located."""


class TransportError(SolverError):
    """The HTTP transport failed in a way the solver cannot recover from."""


class CaptchaExtraNotInstalled(SolverError, ImportError):
    """Flow B was requested but the ``[captcha]`` extra (torch/torchvision) is not installed."""

    def __init__(self, detail: str = "") -> None:
        msg = (
            "the rotate-captcha model needs the optional dependencies; install them with:\n"
            "    pip install 'servicepipe-solver[captcha]'"
        )
        if detail:
            msg = f"{msg}\n({detail})"
        super().__init__(msg)
