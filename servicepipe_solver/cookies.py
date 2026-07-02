"""Accumulates the ServicePipe cookies across arming stages, plus the flow-B bless cookies.

``spsc``/``spjs`` names are constant; ``spid``'s name rotates (``spid`` -> ``oirutpspid`` in
recovery) — both the real name and a ``spid`` alias are kept. Cookie names and value formats are
byte-identical to what the browser JS sets.
"""

from __future__ import annotations


class CookieJar:
    """Stateful accumulator for one origin's SP cookies."""

    def __init__(self, cookies: dict[str, str] | None = None):
        self._c: dict[str, str] = dict(cookies or {})

    @property
    def cookies(self) -> dict[str, str]:
        return dict(self._c)

    def arm(
        self, spsc: str, spjs: str, spid_name: str, spid_val: str, spsn_cookie: str | None
    ) -> dict[str, str]:
        """Fold one arming stage's cookies in; return the current cookie dict."""
        self._c["spsc"] = spsc
        self._c["spjs"] = spjs
        self._c[spid_name] = spid_val
        self._c.setdefault("spid", spid_val)
        if spsn_cookie and "=" in spsn_cookie:
            n, v = spsn_cookie.split("=", 1)
            self._c[n] = v
        return self.cookies

    def bless(self, *, spsc: str, spjs: str, oirutpspca: str, spcajs: str, spcajser: str) -> dict[str, str]:
        """Assemble the cookie dict sent with the captcha bless request."""
        return {
            **self._c,
            "spca": oirutpspca,
            "oirutpspca": oirutpspca,
            "oirutpspsc": spsc,
            "spcajs": spcajs,
            "spcajser": spcajser,
            "spjs": spjs,
        }
