# servicepipe-solver

Pure-Python **library** for the **ServicePipe** anti-bot (`servicepipe.ru`) used by onlinetrade.ru,
vseinstrumenti.ru, samokat.ru, stockmann.ru and others. Given a URL it arms a session (cookies) the
site accepts, solving both challenge paths — no browser, no JS engine in the request path.

- **Flow A — computational arming** (the common path): compute the `spsc` proof-of-work + the signed
  browser-fingerprint cookie `spjs`, reload → real page. `wasmtime` runs the extracted challenge WASM.
- **Flow B — rotate-captcha** (*«Разверните картинку горизонтально»*): a local **RotNetR** model
  predicts the upright angle, the drag telemetry is synthesized, signed, and blessed.

It's a library for embedding in your own crawler — there is no CLI. The library makes only the
*arming* requests and hands you a reusable armed session; you do your own scraping with it.

## Install (uv)

```bash
uv add servicepipe-solver                 # core: flow A (wreq + wasmtime)
uv add "servicepipe-solver[captcha]"      # + flow B (torch RotNetR; model downloaded on first use)
uv add "servicepipe-solver[scrapy]"       # + the Scrapy integration (contrib.scrapy)
```

Python ≥3.11. The base install is light; `torch`/`torchvision` come only with `[captcha]`.

## Use

```python
import asyncio
from servicepipe_solver import solve

res = asyncio.run(solve("https://www.vseinstrumenti.ru/", allow_captcha=True))
# res.ok, res.flow (armed_a / captcha_b / open / forbidden / version_mismatch / failed)
# res.cookies -> {spsc, spid, spjs, ...}  attach to every request to that origin
# res.client  -> the armed wreq client (its cookie store) for reuse

if res.ok:
    page = await res.client.get(product_url, cookies=res.cookies)
```

The armed session = the cookie dict. **Attach `res.cookies` to every subsequent request** to that
origin (ServicePipe cookies are set by JS, not `Set-Cookie`); the session persists (one arm → many
real pages).

### Bring your own transport / proxy

The solver depends only on the `Transport` protocol; the default `WreqTransport` emulates Chrome's
TLS/HTTP2 fingerprint. Inject a pre-built client (e.g. with a proxy) or your own transport:

```python
import wreq
from servicepipe_solver import solve

client = wreq.Client(emulation=..., proxy="http://user:pass@host", cookie_store=True)
res = await solve(url, client=client)     # arming goes through YOUR client; reuse it for the crawl
```

> **Any transport you inject MUST present a real Chrome TLS/HTTP2 fingerprint.** ServicePipe blocks a
> plain-Python TLS handshake regardless of correct cookies — this is why the default uses `wreq`.

### Low-level engine (transport-free primitives)

If you already have a Chrome-fingerprinted transport (or a browser) and want to drive the protocol
yourself, `servicepipe_solver.engine` exposes the pure, no-networking primitives:

```python
from servicepipe_solver.engine import parse_inline, spsc, SpjsBuilder, CheckjsRuntime

ch = parse_inline(inline_script)          # you fetched the page yourself
sc = spsc(checkjs_text, ch.options)
spjs, _ = SpjsBuilder(CheckjsRuntime.load()).build(origin, ch.spid_cookie, sc)
```

### Scrapy

`servicepipe_solver.contrib.scrapy` (extra `[scrapy]`) ships two integration paths:

- `ServicePipeMiddleware` — a drop-in downloader middleware: arms out-of-band on a challenge and
  reissues the request with the armed cookies.
- `ScrapyTransport` — runs the arming loop *through* the crawler's downloader (inherits its
  middlewares/proxy/throttle).

```python
# settings.py
DOWNLOADER_MIDDLEWARES = {"servicepipe_solver.contrib.scrapy.ServicePipeMiddleware": 585}
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
# also use a Chrome-impersonating download handler (e.g. scrapy-impersonate) for your scraping requests
```

## The rotate-captcha model

The RotNetR weights (~70 MB) are **not** in the package/repo. On the first captcha solve they are
downloaded into a user cache dir and verified by SHA-256. Configure via env:

- `SERVICEPIPE_WEIGHTS` — path to a local `best.pth` to use as-is
- `SERVICEPIPE_WEIGHTS_URL` — where to fetch from (default: the project's release asset)
- `SERVICEPIPE_CACHE_DIR` — where to cache the download

## Layout

```
servicepipe_solver/
  solver.py        solve(url) / SPSolver — the facade
  arming.py        flow A: the multi-stage arming loop
  captcha.py       flow B: rotate-captcha solve
  challenge.py     bootstrap parsing + spsc PoW
  pages.py         page classification predicates
  fingerprint.py   VW fingerprint assembly       spjs.py   spjs signing
  cookies.py       cookie accumulation + bless    telemetry.py  drag synthesis
  transport.py     Transport protocol + WreqTransport
  config.py        constants + Persona + CheckjsProfile (one source of truth)
  result.py        SolveResult, Flow             errors.py  exception taxonomy
  engine.py        transport-free primitives (public)
  wasm/            AssemblyScriptRuntime base + CheckjsRuntime/CaptchaRuntime + detect
  proto/           shared ProtobufWriter + VW / nl codecs
  angle/           AnglePredictor + RotNetR (torch) + weights download
  contrib/scrapy/  Scrapy transport + middleware
  data/            checkjs.wasm, captcha.wasm, vw_schema.json, persona_macos.json
```

## Notes / limits

- **Version coupling**: `spjs` is schema-locked to checkjs `fe2ee688`; the solver detects other
  versions and returns `version_mismatch` rather than sending a bad fingerprint. `spsc` is
  version-agnostic. A new checkjs version needs its schema re-extracted (add a `CheckjsProfile`).
- **One IP bans fast.** Space requests; for real crawling, rotate proxies.
- **Flow B** is validated on the angle model (14/14 on live images); end-to-end confirmation of the
  captcha signer version + deg convention needs a live captcha reachable by the client.

## Develop

Dependencies are pinned in `uv.lock`; `--locked` reproduces the exact resolved set.

```bash
uv sync --locked --extra dev
uv run ruff check servicepipe_solver
uv run ruff format servicepipe_solver
uv run mypy servicepipe_solver
uv run pre-commit run -a  # lint + format + type-check, all via the pinned tools
```
