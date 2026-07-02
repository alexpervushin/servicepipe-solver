"""The HTTP seam. The arming/captcha flows depend only on the :class:`Transport` protocol.

The default :class:`WreqTransport` emulates Chrome's TLS/HTTP2 fingerprint (this is not optional —
ServicePipe blocks a plain-Python TLS handshake regardless of correct cookies). Any custom Transport
a caller injects MUST likewise present a Chrome fingerprint. See ``contrib.scrapy`` for an adapter,
and :mod:`servicepipe_solver.engine` for the transport-free primitives.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Protocol, runtime_checkable

from .config import DEFAULT_PERSONA, Persona


@runtime_checkable
class Response(Protocol):
    """A normalized HTTP response — the subset the solver reads."""

    @property
    def status(self) -> int: ...

    @property
    def headers(self) -> Mapping[str, str]: ...

    async def text(self) -> str: ...

    async def bytes(self) -> bytes: ...


@runtime_checkable
class Transport(Protocol):
    """An async HTTP transport. Implementations MUST emulate a real Chrome TLS/HTTP2 fingerprint."""

    async def get(
        self, url: str, *, headers: Mapping[str, str] | None = None, cookies: Mapping[str, str] | None = None
    ) -> Response: ...


def reusable_client(transport: Transport) -> Any:
    """The client object to hand back on a :class:`SolveResult` for the caller to reuse.

    A :class:`WreqTransport` exposes its armed wreq client via ``.client``; a bare transport (or one
    without that attribute) is itself the reusable handle.
    """
    return getattr(transport, "client", None) or transport


class _WreqResponse:
    """Adapts a wreq response to the :class:`Response` protocol."""

    __slots__ = ("_raw",)

    def __init__(self, raw: Any):
        self._raw = raw

    @property
    def status(self) -> int:
        return self._raw.status.as_int()

    @property
    def headers(self) -> Mapping[str, str]:
        return self._raw.headers

    async def text(self) -> str:
        return await self._raw.text()

    async def bytes(self) -> bytes:
        return await self._raw.bytes()


class WreqTransport:
    """Default transport: a Chrome-emulating wreq client with a persistent cookie store.

    Pass a pre-built ``client`` (e.g. configured with a proxy) to reuse it, or ``client_kwargs`` to
    tweak the default construction. The wreq TLS emulation is derived from ``persona.chrome_major``
    (falling back to the newest Chrome emulation wreq offers if that exact version is unavailable).

    ``timeout_s`` is a convenience for wreq's ``timeout`` client option (applied from connect until the
    body finishes); pass seconds and it is wrapped into a ``timedelta``. An explicit ``timeout=`` in
    ``client_kwargs`` takes precedence. Network timeouts live here rather than on the solve settings
    because the transport is an injectable seam with no view of the solve context.
    """

    def __init__(
        self,
        *,
        persona: Persona = DEFAULT_PERSONA,
        client: Any = None,
        timeout_s: float | None = None,
        **client_kwargs: Any,
    ):
        self.persona = persona
        self._client = client
        self._timeout_s = timeout_s
        self._client_kwargs = client_kwargs

    @staticmethod
    def _resolve_emulation(emulation_enum, chrome_major: int):
        name = f"Chrome{chrome_major}"
        if hasattr(emulation_enum, name):
            return getattr(emulation_enum, name)
        chromes = sorted(
            (n for n in dir(emulation_enum) if n.startswith("Chrome") and n[len("Chrome") :].isdigit()),
            key=lambda n: int(n[len("Chrome") :]),
        )
        return getattr(emulation_enum, chromes[-1])

    def _build_client(self) -> Any:
        import datetime

        import wreq
        from wreq.emulation import Emulation

        kwargs: dict[str, Any] = {
            "emulation": self._resolve_emulation(Emulation, self.persona.chrome_major),
            "tls_verify": True,
            "cookie_store": True,
        }
        if self._timeout_s is not None:
            kwargs["timeout"] = datetime.timedelta(seconds=self._timeout_s)
        kwargs.update(self._client_kwargs)
        return wreq.Client(**kwargs)

    @property
    def client(self) -> Any:
        """The underlying wreq client (built lazily; its cookie store is the armed session)."""
        if self._client is None:
            self._client = self._build_client()
        return self._client

    async def get(
        self, url: str, *, headers: Mapping[str, str] | None = None, cookies: Mapping[str, str] | None = None
    ) -> Response:
        raw = await self.client.get(url, headers=dict(headers or {}), cookies=dict(cookies or {}))
        return _WreqResponse(raw)
