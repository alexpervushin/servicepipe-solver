"""protobuf.js-minimal wire primitives, shared by both codecs (VW fingerprint + captcha nl).

These were duplicated across the two encoders; there is now one definition. Semantics match
``protobuf.js`` ``Writer`` exactly so the produced bytes are byte-identical to the browser checkjs:

  * uint32/uint64/bool -> LEB128 varint
  * int32              -> varint; NEGATIVE values sign-extended to 64 bits (10 bytes)
  * float              -> 4-byte IEEE-754 little-endian (wire type 5)
  * string/bytes       -> UTF-8 / raw, length-delimited (wire type 2)
"""

from __future__ import annotations

import struct

_VARINT_TYPES = frozenset({"uint32", "uint64", "int32", "int64", "bool"})


def varint(value: int) -> bytes:
    """LEB128 varint. protobuf.js sign-extends negative int32 to 64 bits (10 bytes)."""
    if value < 0:
        value &= 0xFFFFFFFFFFFFFFFF
    out = bytearray()
    while True:
        b = value & 0x7F
        value >>= 7
        if value:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def tag(byte: int) -> bytes:
    """A precomputed single-byte wire tag (all captcha-schema tags are < 128)."""
    return bytes([byte])


def key(field: int, wire: int) -> bytes:
    """The ``(field << 3) | wire`` tag as a varint."""
    return varint((field << 3) | wire)


def ldelim(payload: bytes) -> bytes:
    """Length-delimited: varint(len) + payload."""
    return varint(len(payload)) + payload


def f32(x: float) -> bytes:
    return struct.pack("<f", float(x))


def encode_scalar(ptype: str, value) -> bytes:
    if ptype in _VARINT_TYPES:
        return varint(int(value))
    if ptype == "float":
        return struct.pack("<f", float(value))
    if ptype == "double":
        return struct.pack("<d", float(value))
    if ptype in ("fixed32", "sfixed32"):
        return struct.pack("<I", int(value) & 0xFFFFFFFF)
    if ptype in ("fixed64", "sfixed64"):
        return struct.pack("<Q", int(value) & 0xFFFFFFFFFFFFFFFF)
    if ptype == "string":
        return ldelim(str(value).encode("utf-8"))
    if ptype == "bytes":
        return ldelim(bytes(value))
    if ptype in ("sint32", "sint64"):
        v = int(value)
        z = (v << 1) ^ (v >> 63) if ptype == "sint64" else (v << 1) ^ (v >> 31)
        return varint(z & (0xFFFFFFFFFFFFFFFF if ptype == "sint64" else 0xFFFFFFFF))
    raise ValueError(f"unsupported scalar type {ptype}")


def read_varint(buf: bytes, i: int) -> tuple[int, int]:
    r = 0
    s = 0
    while True:
        b = buf[i]
        i += 1
        r |= (b & 0x7F) << s
        if not (b & 0x80):
            return r, i
        s += 7


def decode_scalar(ptype: str, wire: int, buf: bytes, i: int):
    if wire == 0:
        v, i = read_varint(buf, i)
        if ptype == "int32":
            v &= 0xFFFFFFFF
            if v >= 0x80000000:
                v -= 0x100000000
        elif ptype == "int64":
            if v >= 0x8000000000000000:
                v -= 0x10000000000000000
        elif ptype == "bool":
            v = bool(v)
        elif ptype in ("sint32", "sint64"):
            v = (v >> 1) ^ -(v & 1)
        return v, i
    if wire == 5:
        v = struct.unpack_from("<f" if ptype == "float" else "<I", buf, i)[0]
        return v, i + 4
    if wire == 1:
        v = struct.unpack_from("<d" if ptype == "double" else "<Q", buf, i)[0]
        return v, i + 8
    if wire == 2:
        ln, i = read_varint(buf, i)
        raw = buf[i : i + ln]
        i += ln
        return (raw.decode("utf-8", "replace") if ptype == "string" else bytes(raw)), i
    raise ValueError(f"bad wire {wire}")
