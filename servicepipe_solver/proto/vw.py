"""Schema-driven protobuf codec for the ServicePipe VW fingerprint tree.

The wire schema (field numbers, wire types, scalar types, nesting, repeated/packed flags) was
extracted deterministically from the protobufjs ``.encode`` functions in checkjs (see
``data/vw_schema.json``). Encodes/decodes a nested Python dict against that schema with
protobufjs-minimal semantics, byte-identical to the browser checkjs. Only keys present in the data
dict are written (mirrors protobufjs "encode non-null fields only").
"""

from __future__ import annotations

from typing import Any

from ..resources import load_json
from . import writer as w

_SCHEMA_RESOURCE = "vw_schema.json"


def load_schema() -> dict:
    return load_json(_SCHEMA_RESOURCE)


def encode(schema: dict, msg_name: str, data: dict | None) -> bytes:
    """Encode ``data`` (nested dict keyed by obfuscated field keys) as protobuf ``msg_name`` bytes."""
    if data is None:
        return b""
    msg = schema[msg_name]
    out = bytearray()
    for f in msg["fields"]:
        fkey = f["key"]
        if fkey not in data or data[fkey] is None:
            continue
        val = data[fkey]
        field, wire, ptype = f["field"], f["wire"], f["type"]
        if ptype == "message":
            sub = f["submsg"]
            items = val if f.get("repeated") else [val]
            for item in items:
                if item is None:
                    continue
                out += w.key(field, 2) + w.ldelim(encode(schema, sub, item))
        elif f.get("packed"):
            body = b"".join(w.encode_scalar(ptype, item) for item in val)
            out += w.key(field, 2) + w.ldelim(body)
        elif f.get("repeated"):
            for item in val:
                out += w.key(field, 2) + w.encode_scalar(ptype, item)
        else:
            out += w.key(field, wire) + w.encode_scalar(ptype, val)
    return bytes(out)


def decode(schema: dict, msg_name: str, buf: bytes) -> dict[str, Any]:
    msg = schema[msg_name]
    by_field = {f["field"]: f for f in msg["fields"]}
    out: dict[str, Any] = {}
    i = 0
    n = len(buf)
    while i < n:
        t, i = w.read_varint(buf, i)
        field, wire = t >> 3, t & 7
        f = by_field.get(field)
        if f is None:
            if wire == 0:
                _, i = w.read_varint(buf, i)
            elif wire == 5:
                i += 4
            elif wire == 1:
                i += 8
            elif wire == 2:
                ln, i = w.read_varint(buf, i)
                i += ln
            continue
        if f["type"] == "message":
            ln, i = w.read_varint(buf, i)
            sub = decode(schema, f["submsg"], buf[i : i + ln])
            i += ln
            if f.get("repeated"):
                out.setdefault(f["key"], []).append(sub)
            else:
                out[f["key"]] = sub
        elif f.get("packed") and wire == 2:
            ln, i = w.read_varint(buf, i)
            end = i + ln
            inner = (
                5
                if f["type"] in ("float", "fixed32", "sfixed32")
                else 1
                if f["type"] in ("double", "fixed64", "sfixed64")
                else 0
            )
            vals = []
            while i < end:
                v, i = w.decode_scalar(f["type"], inner, buf, i)
                vals.append(v)
            out[f["key"]] = vals
        else:
            val, i = w.decode_scalar(f["type"], wire, buf, i)
            if f.get("repeated"):
                out.setdefault(f["key"], []).append(val)
            else:
                out[f["key"]] = val
    return out
