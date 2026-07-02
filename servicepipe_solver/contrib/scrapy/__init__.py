"""Scrapy integration (install the ``[scrapy]`` extra).

* :class:`ScrapyTransport`      — run the arming loop through the crawler's downloader
* :class:`ServicePipeMiddleware` — arm out-of-band and inject cookies on challenge (drop-in)
"""

from .middleware import ServicePipeMiddleware
from .transport import ScrapyResponse, ScrapyTransport

__all__ = ["ScrapyTransport", "ScrapyResponse", "ServicePipeMiddleware"]
