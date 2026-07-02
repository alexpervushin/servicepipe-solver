"""Download-on-demand for the RotNetR weights (they are NOT shipped in the package/repo).

On first captcha solve the ~70 MB ``best.pth`` is fetched into a user cache dir and verified by
SHA-256, then reused. Override points:

  * ``SERVICEPIPE_WEIGHTS``     — path to a local ``.pth`` to use as-is (skip download)
  * ``SERVICEPIPE_WEIGHTS_URL`` — where to fetch from (default: the project's release asset)
  * ``SERVICEPIPE_CACHE_DIR``   — where to cache the download
"""

from __future__ import annotations

import hashlib
import os
import tempfile
import urllib.request
from pathlib import Path

from ..errors import SolverError

WEIGHTS_SHA256 = "f3546e2c91d13f3747e3b916f291f40981426374ddee7c1a50d22dc62158613b"
WEIGHTS_SIZE = 72906944
WEIGHTS_FILENAME = "RotNetR-best.pth"
_DEFAULT_URL = "https://github.com/your-org/servicepipe-solver/releases/download/weights-v1/RotNetR-best.pth"


def _cache_dir() -> Path:
    base = os.environ.get("SERVICEPIPE_CACHE_DIR") or os.path.join(
        os.path.expanduser("~"), ".cache", "servicepipe-solver"
    )
    p = Path(base)
    p.mkdir(parents=True, exist_ok=True)
    return p


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_weights() -> Path:
    """Return a local path to verified RotNetR weights, downloading them on first use."""
    override = os.environ.get("SERVICEPIPE_WEIGHTS")
    if override:
        p = Path(override)
        if not p.exists():
            raise SolverError(f"SERVICEPIPE_WEIGHTS points to a missing file: {p}")
        return p

    dest = _cache_dir() / WEIGHTS_FILENAME
    if dest.exists() and _sha256(dest) == WEIGHTS_SHA256:
        return dest

    url = os.environ.get("SERVICEPIPE_WEIGHTS_URL", _DEFAULT_URL)
    tmp_fd, tmp_name = tempfile.mkstemp(dir=str(dest.parent), suffix=".part")
    os.close(tmp_fd)
    tmp = Path(tmp_name)
    try:
        urllib.request.urlretrieve(url, tmp)  # noqa: S310
        digest = _sha256(tmp)
        if digest != WEIGHTS_SHA256:
            raise SolverError(
                f"downloaded weights checksum mismatch (got {digest[:16]}…, expected "
                f"{WEIGHTS_SHA256[:16]}…) from {url}"
            )
        tmp.replace(dest)
    except SolverError:
        tmp.unlink(missing_ok=True)
        raise
    except Exception as e:  # noqa: BLE001
        tmp.unlink(missing_ok=True)
        raise SolverError(
            f"failed to download RotNetR weights from {url}: {e}. Set SERVICEPIPE_WEIGHTS to a "
            f"local best.pth, or SERVICEPIPE_WEIGHTS_URL to a reachable mirror."
        ) from e
    return dest
