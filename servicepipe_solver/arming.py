"""Flow A — computational arming, as an explicit multi-stage loop.

Detects the per-request flow and, when a bootstrap challenge is served, re-arms across the stages
ServicePipe may escalate through (bootstrap -> arm+reload -> recovery interstitial -> arm+bless ->
real page), computing ``spsc`` + ``spjs`` at each stage. A served rotate-captcha diverts to flow B.
"""

from __future__ import annotations

import asyncio
from urllib.parse import urljoin

from . import challenge, pages
from .captcha import CaptchaSolver
from .challenge import ArmedStage
from .context import SolveContext
from .cookies import CookieJar
from .result import Flow, SolveResult
from .wasm.detect import wasm_version

_MAX_STAGES = 8
WARMUP_DELAY_S = 1.5


class Arming:
    """Runs the flow-A arming loop for one origin over an injected transport."""

    def __init__(self, ctx: SolveContext):
        self.ctx = ctx

    async def run(self, product_url: str, *, allow_captcha: bool = False) -> SolveResult:
        ctx = self.ctx
        client = ctx.client
        h = ctx.headers()

        await ctx.transport.get(ctx.origin + "/", headers=h)
        await asyncio.sleep(WARMUP_DELAY_S)
        r = await ctx.transport.get(product_url, headers={**h, "Referer": ctx.origin + "/"})
        html = await r.text()
        status = r.status

        if pages.is_forbidden(html, status):
            return SolveResult(
                False, Flow.FORBIDDEN, status, len(html), note="IP hard-blocked — back off", client=client
            )
        if not pages.is_bootstrap(html):
            ok = status == 200
            return SolveResult(
                ok,
                Flow.OPEN if ok else Flow.FAILED,
                status,
                len(html),
                note="no challenge this request",
                client=client,
            )

        cj_match = challenge.CHECKJS_URL_RE.search(html)
        if cj_match is None:
            return SolveResult(
                False, Flow.FAILED, status, len(html), note="bootstrap without a checkjs URL", client=client
            )
        cj_url = cj_match.group(1)
        checkjs = await (
            await ctx.transport.get(cj_url, headers={"Accept": "*/*", "Referer": product_url})
        ).text()
        version = wasm_version(checkjs)
        if version != ctx.profile.version:
            return SolveResult(
                False,
                Flow.VERSION_MISMATCH,
                status,
                len(html),
                version,
                note=f"schema is for {ctx.profile.version}; extract schema for {version} first",
                client=client,
            )

        jar = CookieJar()
        cur_url = product_url
        last: ArmedStage | None = None
        for stage in range(_MAX_STAGES):
            ctx.emit(f"stage{stage}", html)

            if pages.is_forbidden(html, status):
                return SolveResult(
                    False,
                    Flow.FORBIDDEN,
                    status,
                    len(html),
                    version,
                    cookies=jar.cookies,
                    note="IP hard-blocked",
                    client=client,
                )
            if pages.is_rotate_captcha_page(html):
                if not allow_captcha:
                    return SolveResult(
                        False,
                        Flow.CAPTCHA_B,
                        status,
                        len(html),
                        version,
                        cookies=jar.cookies,
                        note="captcha required; pass allow_captcha=True to attempt flow B",
                        client=client,
                    )
                return await CaptchaSolver(ctx).solve(product_url, cur_url, html, checkjs, last, jar.cookies)
            if not pages.is_bootstrap(html):
                armed = status == 200
                ctx.log.debug("[stage %d] -> real page %d (%db) armed=%s", stage, status, len(html), armed)
                return SolveResult(
                    armed,
                    Flow.ARMED_A if armed else Flow.FAILED,
                    status,
                    len(html),
                    version,
                    cookies=jar.cookies,
                    note="" if armed else "armed cookies rejected",
                    client=client,
                )
            inline = challenge.INLINE_RE.search(html)
            if inline is None:
                return SolveResult(
                    False,
                    Flow.FAILED,
                    status,
                    len(html),
                    version,
                    cookies=jar.cookies,
                    note="bootstrap without parseable inline script",
                    client=client,
                )

            ch = challenge.parse_inline(inline.group(1))
            o = ch.options
            spid_name, spid_val = ch.spid_cookie.split("=", 1)
            spsc = challenge.spsc(checkjs, o)
            spjs, _fp = ctx.spjs.build(ctx.origin, spid_val, spsc)
            cookies = jar.arm(spsc, spjs, spid_name, spid_val, ch.spsn_cookie)
            last = ArmedStage(challenge=ch, spsc=spsc, spid=spid_val, spjs=spjs)
            ctx.log.debug(
                "[stage %d] is_captcha=%s sauoqhgdwa=%s loc=%s spsc=%s... cookies=%s",
                stage,
                o.get("is_captcha"),
                o.get("sauoqhgdwa"),
                str(ch.location)[:40],
                spsc[:30],
                list(cookies),
            )

            recovery = bool(o.get("sauoqhgdwa")) or (ch.location and "oirutpspid=" in ch.location)
            if recovery and ch.location:
                sep = "&" if "?" in ch.location else "?"
                reload_url = urljoin(
                    cur_url, f"{ch.location}{sep}oirutpspid={spid_val}&oirutpspsc={spsc}&oirutpspjs={spjs}"
                )
            else:
                reload_url = cur_url
            ctx.log.debug("[stage %d] recovery=%s reload=%s", stage, recovery, reload_url[:64])

            rb = await ctx.transport.get(reload_url, headers={**h, "Referer": cur_url}, cookies=cookies)
            html = await rb.text()
            status = rb.status
            cur_url = reload_url

        return SolveResult(
            False,
            Flow.FAILED,
            status,
            len(html),
            version,
            cookies=jar.cookies,
            note=f"still challenged after {_MAX_STAGES} stages",
            client=client,
        )
