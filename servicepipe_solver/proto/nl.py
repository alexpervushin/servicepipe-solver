"""protobuf encoder for the captcha telemetry payload (root message ``nl``, Rotated mode).

Schema lifted from the deobfuscated bundle (exact field#/wire-type). Hand-tagged (all tags are
single-byte) on top of the shared :mod:`.writer` primitives. Rotated mode (x=3): no ``Nv``, full
geometry ``GDvfT_`` with the angle.
"""

from __future__ import annotations

from .writer import f32, ldelim, tag, varint


def _boH(p: dict) -> bytes:
    return tag(8) + varint(int(p["eJ"])) + tag(16) + varint(int(p["UE"])) + tag(29) + f32(p["uOc"])


def _AQAbDCh(m: dict) -> bytes:
    out = bytearray(tag(8) + varint(int(m["rNQyGJW"])))
    for e in m["SIE"]:
        out += tag(18) + ldelim(_boH(e))
    for e in m["QDlj"]:
        out += tag(26) + ldelim(_boH(e))
    return bytes(out)


def _SLGrr(p: dict) -> bytes:
    return (
        tag(8)
        + varint(int(p["AwWtf"]))
        + tag(21)
        + f32(p["uOc"])
        + tag(24)
        + varint(int(p["eJ"]))
        + tag(32)
        + varint(int(p["UE"]))
    )


def _ME(m: dict) -> bytes:
    out = bytearray()
    for e in m["SIE"]:
        out += tag(10) + ldelim(_SLGrr(e))
    return bytes(out)


def _TZpFA(m: dict) -> bytes:
    return tag(13) + f32(m["uOc"]) + tag(16) + varint(int(m["eJ"])) + tag(24) + varint(int(m["UE"]))


def _oFf(p: dict) -> bytes:
    return (
        tag(8)
        + varint(int(p["eJ"]))
        + tag(16)
        + varint(int(p["UE"]))
        + tag(29)
        + f32(p["uOc"])
        + tag(37)
        + f32(p["DNfXZ"])
        + tag(45)
        + f32(p["wW"])
        + tag(53)
        + f32(p["DsDkIy"])
        + tag(61)
        + f32(p["xjNHYAE"])
    )


def _LG(m: dict) -> bytes:
    out = bytearray(tag(8) + varint(int(m["rNQyGJW"])))
    for e in m["SIE"]:
        out += tag(18) + ldelim(_oFf(e))
    return bytes(out)


def _GDvfT_(g: dict) -> bytes:
    return (
        tag(8)
        + varint(int(g["eJ"]))
        + tag(16)
        + varint(int(g["UE"]))
        + tag(24)
        + varint(int(g["oyNpg"]))
        + tag(32)
        + varint(int(g["FtM"]))
        + tag(40)
        + varint(int(g["acQWlw"]))
        + tag(48)
        + varint(int(g["fAx"]))
        + tag(56)
        + varint(int(g["yr"]))
        + tag(64)
        + varint(int(g["_euEul"]))
        + tag(77)
        + f32(g["QfJLvd"])
        + tag(80)
        + varint(int(g["gM"]))
        + tag(88)
        + varint(int(g["cVQ_PR"]))
    )


def encode_nl(payload: dict) -> bytes:
    """Encode the root ``nl`` message (Rotated mode: no ``Nv``)."""
    out = bytearray()
    out += tag(13) + f32(payload["JjsHJQY"])
    out += tag(26) + ldelim(_AQAbDCh(payload["Qw"]))
    out += tag(34) + ldelim(_ME(payload["Jxjfly"]))
    out += tag(42) + ldelim(_TZpFA(payload["fBn"]))
    out += tag(48) + varint(int(payload["YAFFsmV"]))
    out += tag(58) + ldelim(_LG(payload["Tj"]))
    out += tag(66) + ldelim(_GDvfT_(payload["zIBEOnD"]))
    out += tag(74) + ldelim(payload["vRpHc"])
    return bytes(out)
