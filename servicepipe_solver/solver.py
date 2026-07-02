"""The public facade: :class:`SPSolver` and the module-level :func:`solve`.

``solve(url)`` arms a reusable session for one origin. On success ``SolveResult.cookies`` +
``SolveResult.client`` serve subsequent requests to the same origin without re-solving until the
session expires. The library makes only the *arming* requests; the caller does its own scraping with
the returned cookies/client.
"""

from __future__ import annotations

import os
from urllib.parse import urlsplit

from .config import (
    DEFAULT_PERSONA,
    DEFAULT_PROFILE,
    DEFAULT_SETTINGS,
    CheckjsProfile,
    Persona,
    SolveSettings,
)
from .context import CaptureSink, SolveContext
from .result import Flow, SolveResult
from .transport import Transport, WreqTransport, reusable_client


def dir_capture_sink(directory: str, prefix: str = "") -> CaptureSink:
    """A capture sink that writes each stage's text to ``<directory>/<prefix><tag>.html``.

    The injectable replacement for the old ``SP_DUMP_DIR`` env var. Pass as ``capture=`` to a solver.
    """
    os.makedirs(directory, exist_ok=True)

    def sink(tag: str, text: str) -> None:
        name = f"{prefix}{tag}.html" if prefix else f"{tag}.html"
        with open(os.path.join(directory, name), "w", encoding="utf-8") as fh:
            fh.write(text)

    return sink


class SPSolver:
    """Arms one origin. Reuse the instance (and its transport's cookie store) across requests."""

    def __init__(
        self,
        origin: str,
        *,
        transport: Transport | None = None,
        persona: Persona = DEFAULT_PERSONA,
        profile: CheckjsProfile = DEFAULT_PROFILE,
        settings: SolveSettings = DEFAULT_SETTINGS,
        capture: CaptureSink | None = None,
    ):
        self.origin = origin.rstrip("/")
        self.persona = persona
        self.profile = profile
        self.settings = settings
        self.capture = capture
        self._transport = transport

    @property
    def transport(self) -> Transport:
        if self._transport is None:
            self._transport = WreqTransport(persona=self.persona)
        return self._transport

    async def solve(self, product_url: str, *, allow_captcha: bool = False) -> SolveResult:
        from .arming import Arming

        transport = self.transport
        ctx = SolveContext(
            origin=self.origin,
            transport=transport,
            persona=self.persona,
            profile=self.profile,
            settings=self.settings,
            capture=self.capture,
        )
        try:
            return await Arming(ctx).run(product_url, allow_captcha=allow_captcha)
        except Exception as e:  # noqa: BLE001
            return SolveResult(
                False, Flow.ERROR, note=f"{type(e).__name__}: {e}", client=reusable_client(transport)
            )


async def solve(
    url: str,
    *,
    origin: str | None = None,
    client=None,
    transport: Transport | None = None,
    allow_captcha: bool = False,
    persona: Persona = DEFAULT_PERSONA,
    profile: CheckjsProfile = DEFAULT_PROFILE,
    settings: SolveSettings = DEFAULT_SETTINGS,
    capture: CaptureSink | None = None,
) -> SolveResult:
    """Arm a session for ``url``. ``origin`` defaults to the URL's scheme+host.

    Pass ``transport`` to fully control HTTP (proxy, framework integration), or ``client`` to reuse a
    pre-built wreq client. Both are optional; by default a Chrome-emulating client is built.
    """
    if origin is None:
        p = urlsplit(url)
        origin = f"{p.scheme}://{p.netloc}"
    if transport is None and client is not None:
        transport = WreqTransport(persona=persona, client=client)
    return await SPSolver(
        origin, transport=transport, persona=persona, profile=profile, settings=settings, capture=capture
    ).solve(url, allow_captcha=allow_captcha)
