"""Shared wasmtime harness implementing the @assemblyscript/loader ABI.

This is the one place the AssemblyScript-loader ABI lives — it used to be hand-copied four times
(the checkjs harness, the captcha signer, the inline block in the spsc PoW, and a research fork).
Subclasses (:class:`~servicepipe_solver.wasm.checkjs.CheckjsRuntime`,
:class:`~servicepipe_solver.wasm.captcha.CaptchaRuntime`) add the high-level exports for their binary.

Runtime class ids (from the glue): string=2 (UTF-16LE), ArrayBuffer=1, Uint8Array=13 (align 0),
Int32Array=7 (align 2), string[]=10 (align 2, pointer elems).
"""

from __future__ import annotations

import struct

import wasmtime

from ..config import CID_ARRAYBUFFER, CID_INT32ARRAY, CID_STRING, CID_STRINGARRAY, CID_UINT8ARRAY
from ..errors import WasmError

__all__ = [
    "AssemblyScriptRuntime",
    "CID_ARRAYBUFFER",
    "CID_STRING",
    "CID_INT32ARRAY",
    "CID_STRINGARRAY",
    "CID_UINT8ARRAY",
]


class AssemblyScriptRuntime:
    """Loads a WASM binary and marshals strings / typed arrays across the AS-loader ABI."""

    def __init__(self, wasm_bytes: bytes):
        self.store = wasmtime.Store()
        self.module = wasmtime.Module(self.store.engine, wasm_bytes)
        linker = wasmtime.Linker(self.store.engine)
        linker.define_func("env", "abort", wasmtime.FuncType([wasmtime.ValType.i32()] * 4, []), self._abort)
        linker.define_func("env", "seed", wasmtime.FuncType([], [wasmtime.ValType.f64()]), lambda: 0.0)
        self.inst = linker.instantiate(self.store, self.module)
        self.exports = self.inst.exports(self.store)
        self.mem = self.exports["memory"]
        self._new = self.exports["__new"]
        self._pin = self.exports["__pin"]
        self._unpin = self.exports["__unpin"]
        self._setargs = self.exports["__setArgumentsLength"]
        self._pins: dict[int, int] = {}

    @classmethod
    def from_resource(cls, name: str):
        """Build from a bundled ``data/`` WASM binary."""
        from ..resources import read_bytes

        return cls(read_bytes(name))

    def _abort(self, msg_ptr, file_ptr, line, col):
        raise WasmError(
            f"wasm abort: {self._safe_str(msg_ptr)!r} @ {self._safe_str(file_ptr)!r}:{line}:{col}"
        )

    def _safe_str(self, ptr):
        try:
            return self.get_string(ptr)
        except Exception:
            return "?"

    def read_u32(self, ptr):
        return struct.unpack_from("<I", self.mem.read(self.store, ptr, ptr + 4))[0]

    def write_u32(self, ptr, val):
        self.mem.write(self.store, struct.pack("<I", val & 0xFFFFFFFF), ptr)

    def write_u8(self, ptr, val):
        self.mem.write(self.store, bytes([val & 0xFF]), ptr)

    def new(self, size, cid):
        return int(self._new(self.store, size, cid))

    def pin(self, ptr):
        if ptr:
            c = self._pins.get(ptr)
            if c:
                self._pins[ptr] = c + 1
            else:
                self._pin(self.store, ptr)
                self._pins[ptr] = 1
        return ptr

    def unpin(self, ptr):
        if ptr:
            c = self._pins.get(ptr)
            if c == 1:
                self._unpin(self.store, ptr)
                del self._pins[ptr]
            elif c:
                self._pins[ptr] = c - 1

    def new_string(self, s: str):
        data = s.encode("utf-16-le")
        ptr = self.new(len(data), CID_STRING)
        self.mem.write(self.store, data, ptr)
        return ptr

    def get_string(self, ptr):
        if not ptr:
            return None
        byte_len = self.read_u32(ptr - 4)
        raw = self.mem.read(self.store, ptr, ptr + byte_len)
        return raw.decode("utf-16-le", "replace")

    def try_read_string(self, ptr) -> str | None:
        """Read an AS string, returning None if the length header is implausible (candidate scans)."""
        byte_len = self.read_u32(ptr - 4)
        if byte_len == 0 or byte_len > 2000 or byte_len & 1:
            return None
        return self.mem.read(self.store, ptr, ptr + byte_len).decode("utf-16-le", "replace")

    def _new_typed_array(self, values, cid, align, writer):
        n = len(values)
        data = self.pin(self.new(n << align, CID_ARRAYBUFFER))
        hdr = self.pin(self.new(16, cid))
        self.write_u32(hdr + 0, data)
        self.write_u32(hdr + 4, data)
        self.write_u32(hdr + 8, n << align)
        self.write_u32(hdr + 12, n)
        for i, v in enumerate(values):
            writer(data + (i << align), v)
        self.unpin(data)
        self.unpin(hdr)
        return hdr

    def new_u8_array(self, values):
        return self._new_typed_array(list(values), CID_UINT8ARRAY, 0, self.write_u8)

    def new_i32_array(self, values):
        return self._new_typed_array(list(values), CID_INT32ARRAY, 2, self.write_u32)

    def new_string_array(self, values):
        return self._new_typed_array(
            list(values), CID_STRINGARRAY, 2, lambda addr, v: self.write_u32(addr, self.new_string(v))
        )

    def read_u8_result(self, hdr):
        """Read a returned Uint8Array {dataStart@+4, byteLength@+8} as raw bytes."""
        if not hdr:
            return None
        data = self.read_u32(hdr + 4)
        blen = self.read_u32(hdr + 8)
        return bytes(self.mem.read(self.store, data, data + blen))

    def read_i32_result(self, hdr):
        if not hdr:
            return None
        data = self.read_u32(hdr + 4)
        length = self.read_u32(hdr + 12)
        return [self.read_u32(data + (i << 2)) for i in range(length)]

    def set_args_len(self, n: int):
        self._setargs(self.store, n)
