"""A downloader middleware that transparently arms a session when a challenge appears.

Drop-in "batteries included" path (Recipe B): arm out-of-band with the default Chrome-emulating
transport, then reissue the request with the armed cookies. Enable in ``settings.py``::

    DOWNLOADER_MIDDLEWARES = {
        "servicepipe_solver.contrib.scrapy.ServicePipeMiddleware": 585,
    }
    # requires the asyncio reactor + a Chrome-impersonating download handler for the scraping
    # requests too, e.g. scrapy-impersonate.

The middleware caches the armed cookies per origin and re-arms on a fresh challenge.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

from ... import pages
from ...solver import solve


class ServicePipeMiddleware:
    """Detects a ServicePipe challenge in a response and retries with an armed cookie set."""

    def __init__(self) -> None:
        self._cookies: dict[str, str] = {}
        self._armed: set[str] = set()

    @classmethod
    def from_crawler(cls, crawler: Any) -> ServicePipeMiddleware:
        return cls()

    @staticmethod
    def _origin(url: str) -> str:
        p = urlsplit(url)
        return f"{p.scheme}://{p.netloc}"

    def _is_challenge(self, response: Any) -> bool:
        if response.status == 403 and b"get_options" not in response.body:
            return True
        text = getattr(response, "text", "")
        return pages.is_bootstrap(text) or pages.is_rotate_captcha_page(text)

    def process_request(self, request: Any, spider: Any):
        origin = self._origin(request.url)
        if origin in self._armed:
            request.cookies.update(self._cookies)
        return None

    async def process_response(self, request: Any, response: Any, spider: Any):
        if not self._is_challenge(response):
            return response
        origin = self._origin(request.url)
        result = await solve(request.url, origin=origin, allow_captcha=True)
        if not result.ok:
            spider.logger.warning("servicepipe arming failed for %s: %s", origin, result)
            return response
        self._cookies = result.cookies
        self._armed.add(origin)
        return request.replace(cookies=result.cookies, dont_filter=True)
