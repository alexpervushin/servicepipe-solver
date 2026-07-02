"""A :class:`~servicepipe_solver.transport.Transport` that runs arming requests through Scrapy.

The arming loop then inherits the crawler's downloader stack — proxy/retry/throttle middlewares and
settings. Requires the asyncio reactor and a Chrome-impersonating download handler (e.g.
``scrapy-impersonate``); a plain Scrapy downloader presents a Python TLS fingerprint and ServicePipe
will block it regardless of correct cookies.

This adapter touches Scrapy internals (``crawler.engine.download``, ``deferred_to_future``), which can
shift between Scrapy versions — treat it as best-effort and pin ``scrapy>=2.11``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class ScrapyResponse:
    """Adapts a ``scrapy.http.Response`` to the solver's :class:`Response` protocol."""

    __slots__ = ("_r",)

    def __init__(self, response: Any):
        self._r = response

    @property
    def status(self) -> int:
        return self._r.status

    @property
    def headers(self) -> Mapping[str, str]:
        return {k.decode(): b", ".join(v).decode() for k, v in self._r.headers.items()}

    async def text(self) -> str:
        return self._r.text

    async def bytes(self) -> bytes:
        return self._r.body


class ScrapyTransport:
    """Routes GET requests through the running crawler's downloader."""

    def __init__(self, crawler: Any):
        self.crawler = crawler

    async def get(
        self, url: str, *, headers: Mapping[str, str] | None = None, cookies: Mapping[str, str] | None = None
    ) -> ScrapyResponse:
        from scrapy import Request
        from scrapy.utils.defer import deferred_to_future

        req = Request(url, headers=dict(headers or {}), cookies=dict(cookies or {}), dont_filter=True)
        response = await deferred_to_future(self.crawler.engine.download(req))
        return ScrapyResponse(response)
