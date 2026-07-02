"""Access to bundled package data (WASM binaries, VW schema, persona) via importlib.resources.

Keeps every asset load in one place with explicit encoding and no reliance on ``__file__`` /
current working directory, so the package works when installed as a wheel or zip-imported.
"""

from __future__ import annotations

import json
from importlib import resources
from typing import Any


def _data(name: str):
    return resources.files("servicepipe_solver").joinpath("data", name)


def read_bytes(name: str) -> bytes:
    """Return the raw bytes of a bundled data file (e.g. a ``.wasm`` binary)."""
    return _data(name).read_bytes()


def load_json(name: str) -> Any:
    """Load a bundled JSON asset (schema / persona)."""
    with _data(name).open("r", encoding="utf-8") as fh:
        return json.load(fh)
