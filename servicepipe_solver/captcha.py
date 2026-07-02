"""Flow B — rotate-captcha solved with a LOCAL model (RotNetR).

Reproduces the winning capture's flow: each attempt re-arms from a fresh captcha page + fresh image,
predicts the upright angle, signs synthesized telemetry into ``oirutpspca``, and blesses. On rejection
it reloads for a fresh image and retries.

The angle predictor is validated (14/14 on live images). End-to-end is EXPERIMENTAL: the interstitial
signs with captcha.wasm; a live captcha is needed to confirm the signer version and the deg convention.
"""

from __future__ import annotations

from urllib.parse import parse_qs, urljoin, urlsplit

from . import challenge, pages
from .angle import get_predictor
from .challenge import ArmedStage
from .config import CAPTCHA_AR, CAPTCHA_SR
from .context import SolveContext
from .cookies import CookieJar
from .errors import CaptchaExtraNotInstalled
from .proto.nl import encode_nl
from .result import Flow, SolveResult
from .telemetry import TelemetrySynth
from .wasm.captcha import CaptchaRuntime
from .wire import Spid, Spsc, signed_payload_md5

_REDIRECT = (301, 302, 303, 307, 308)

# A fetched captcha image below this many bytes is a served error/placeholder, not a real challenge.
_MIN_CAPTCHA_IMG_BYTES = 500
# A bless response smaller than this is still an interstitial, not the real page behind the captcha.
_MIN_REAL_PAGE_BYTES = 5000


class CaptchaSolver:
    """Runs the flow-B rotate-captcha loop."""

    def __init__(self, ctx: SolveContext, *, telemetry: TelemetrySynth | None = None):
        self.ctx = ctx
        self.telemetry = telemetry or TelemetrySynth()

    async def solve(
        self,
        product_url: str,
        xurl: str,
        page_html: str,
        checkjs: str,
        state: ArmedStage | None,
        cookies: dict,
    ) -> SolveResult:
        ctx = self.ctx
        client = ctx.client
        version = ctx.profile.version
        max_attempts = ctx.settings.captcha_max_attempts
        spsc = state.spsc if state else ""
        spid_val = state.spid if state else ""
        spjs = state.spjs if state else ""

        try:
            predictor = get_predictor()
        except CaptchaExtraNotInstalled as e:
            return SolveResult(
                False, Flow.CAPTCHA_B, 0, 0, version, cookies=cookies, note=str(e), client=client
            )

        h = ctx.headers()
        back = parse_qs(urlsplit(xurl).query).get("back_location", [product_url])[0]
        base = xurl.split("?")[0]
        if not base.endswith("/"):
            base += "/"
        img_url = urljoin(base, "sp_rotated_captcha/get_image.php")
        signer = CaptchaRuntime.load(ctx.profile)
        jar = CookieJar(cookies)

        for attempt in range(max_attempts):
            pinline = challenge.INLINE_RE.search(page_html)
            if pinline is not None:
                try:
                    ch = challenge.parse_inline(pinline.group(1))
                    cname, spid_val = ch.spid_cookie.split("=", 1)
                    spsc = challenge.spsc(checkjs, ch.options)
                    spjs, _ = ctx.spjs.build(ctx.origin, spid_val, spsc)
                    cookies = jar.arm(spsc, spjs, cname, spid_val, ch.spsn_cookie)
                except Exception as e:  # noqa: BLE001
                    ctx.log.debug("[captcha] re-arm parse failed: %s", e)
            if not spsc:
                return SolveResult(
                    False,
                    Flow.CAPTCHA_B,
                    0,
                    0,
                    version,
                    cookies=jar.cookies,
                    note="no arming context for captcha",
                    client=client,
                )
            sc = Spsc.parse(spsc)
            uid = Spid.parse(spid_val).uid

            ri = await ctx.transport.get(
                f"{img_url}?_={attempt}",
                headers={"Accept": "image/avif,image/webp,image/*,*/*", "Referer": xurl},
                cookies=cookies,
            )
            img = await ri.bytes()
            if ri.status != 200 or len(img) < _MIN_CAPTCHA_IMG_BYTES:
                ctx.log.debug("[captcha] image fetch failed %d (%db)", ri.status, len(img))
                break
            deg = predictor.predict_rotation(img)
            angle = deg if attempt % 2 == 0 else (360.0 - deg) % 360.0
            ctx.log.debug("[captcha] attempt %d: model %.1f -> submit %.1f", attempt, deg, angle)

            wr = signer.make_ref(
                signer.init_client_state(ctx.origin), CAPTCHA_SR, CAPTCHA_AR, uid, sc.timestamp
            )
            raw = encode_nl(self.telemetry.build(angle, signer, seed=attempt * 7 + 1))
            jr = signer.sign(wr, raw, sc.timestamp)
            oirutpspca = f"{sc.timestamp}_{signed_payload_md5(jr)}_{sc.tail}"
            bless_cookies = jar.bless(
                spsc=spsc,
                spjs=spjs,
                oirutpspca=oirutpspca,
                spcajs=jr,
                spcajser=signer.sign(wr, b"[]", sc.timestamp),
            )
            bless = f"{back}?oirutpspca={oirutpspca}&oirutpspsc={spsc}&oirutpspid={spid_val}"
            rb = await ctx.transport.get(bless, headers={**h, "Referer": xurl}, cookies=bless_cookies)
            st = rb.status
            body = await rb.text()
            setck = rb.headers.get("set-cookie")
            is_cap, is_boot = pages.is_rotate_captcha_page(body), pages.is_bootstrap(body)
            ctx.log.debug(
                "[captcha] attempt %d bless -> %d (%db) captcha=%s bootstrap=%s set-cookie=%s loc=%s",
                attempt,
                st,
                len(body),
                is_cap,
                is_boot,
                "yes" if setck else "no",
                rb.headers.get("location"),
            )
            ctx.emit(
                f"bless{attempt}",
                f"STATUS {st}\nLOCATION {rb.headers.get('location')}\nSET-COOKIE {setck}\n\n{body[:2500]}",
            )
            if st == 200 and not is_cap and not is_boot and len(body) > _MIN_REAL_PAGE_BYTES:
                return SolveResult(
                    True,
                    Flow.CAPTCHA_B,
                    st,
                    len(body),
                    version,
                    cookies=bless_cookies,
                    note=f"captcha solved (angle {angle:.1f})",
                    client=client,
                )
            if st in _REDIRECT and rb.headers.get("location"):
                rv = await ctx.transport.get(
                    urljoin(bless, rb.headers["location"]),
                    headers={**h, "Referer": xurl},
                    cookies=bless_cookies,
                )
                vb = await rv.text()
                if rv.status == 200 and not pages.is_bootstrap(vb) and not pages.is_rotate_captcha_page(vb):
                    return SolveResult(
                        True,
                        Flow.CAPTCHA_B,
                        rv.status,
                        len(vb),
                        version,
                        cookies=bless_cookies,
                        note=f"captcha solved (angle {angle:.1f})",
                        client=client,
                    )
            rp = await ctx.transport.get(xurl, headers={**h, "Referer": xurl}, cookies=cookies)
            page_html = await rp.text()

        return SolveResult(
            False,
            Flow.CAPTCHA_B,
            0,
            0,
            version,
            cookies=jar.cookies,
            note=f"captcha unsolved after {max_attempts} attempts",
            client=client,
        )
