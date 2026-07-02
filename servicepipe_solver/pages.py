"""Pure page-classifier predicates for ServicePipe responses (no I/O, trivially testable)."""

from __future__ import annotations


def is_forbidden(html: str, status: int) -> bool:
    """A hard IP block (403 with no challenge markup)."""
    return status == 403 and "get_options" not in html


def is_bootstrap(html: str) -> bool:
    """A ServicePipe bootstrap challenge.

    It always DEFINES ``get_cookie_spid()`` inline. A real page that merely mentions ``get_options``
    (an SPA bundle, a help article) must not be mistaken for a challenge.
    """
    return "get_cookie_spid" in html and "get_options" in html


def is_rotate_captcha_page(html: str) -> bool:
    """A *served* rotate-captcha page — the image endpoint / canvas is actually present.

    A recovery interstitial is NOT a captcha: it merely carries an empty ``id_captcha_frame_div`` and
    the option key ``"is_captcha":false``. Matching the bare substring ``is_captcha`` there was a
    false positive that mis-routed the multi-stage recovery into flow B.
    """
    return "get_image.php" in html or "sp_rotated_captcha" in html
