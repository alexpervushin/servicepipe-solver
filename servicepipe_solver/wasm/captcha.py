"""High-level captcha signer exports (captcha.wasm), on the shared AssemblyScript runtime.

Mirrors the loader ABI recovered from the deobfuscated bundle. Method names spell out intent
(the original harness used ``spd``/``fr``/``vr``/``rt``):

  export                                wrapper                    method
  ------------------------------------- -------------------------- ------------------
  NUIvJXGo(origin) -> __spd             initClientState            init_client_state
  YQERlbVk(__spd, sr, ar, Xt, Pt) -> wr make work ref              make_ref
  rpxFlxu(wr, payload, ts) -> signature sign                       sign
  pvRt([str], sep) -> bytes             integrity checksum         checksum
"""

from __future__ import annotations

from ..config import DEFAULT_PROFILE, CheckjsProfile
from .runtime import AssemblyScriptRuntime


class CaptchaRuntime(AssemblyScriptRuntime):
    """The rotate-captcha signer WASM."""

    @classmethod
    def load(cls, profile: CheckjsProfile = DEFAULT_PROFILE) -> CaptchaRuntime:
        from ..resources import read_bytes

        return cls(read_bytes(profile.captcha_wasm_resource))

    def init_client_state(self, origin: str) -> int:
        """__spd = initClientState(origin)  (NUIvJXGo). Returns a pinned externref ptr."""
        origin_ptr = self.new_string(origin)
        return self.pin(int(self.exports["NUIvJXGo"](self.store, origin_ptr)))

    def make_ref(self, spd_ptr: int, sr: int, ar: int, xt: str, pt: str) -> int:
        """wr = YQERlbVk(__spd, sr, ar, Xt, Pt). Returns a pinned ptr."""
        spd = self.pin(spd_ptr)
        xt_ptr = self.pin(self.new_string(xt))
        pt_ptr = self.new_string(pt)
        try:
            return self.pin(int(self.exports["YQERlbVk"](self.store, spd, sr, ar, xt_ptr, pt_ptr)))
        finally:
            self.unpin(spd)
            self.unpin(xt_ptr)

    def sign(self, wr_ptr: int, payload_bytes: bytes, ts: str) -> str:
        """signature = rpxFlxu(wr, payload, ts)."""
        wr = self.pin(wr_ptr)
        payload_ptr = self.pin(self.new_u8_array(payload_bytes))
        ts_ptr = self.new_string(ts)
        try:
            return self.get_string(int(self.exports["rpxFlxu"](self.store, wr, payload_ptr, ts_ptr)))
        finally:
            self.unpin(wr)
            self.unpin(payload_ptr)

    def checksum(self, arr: list[str], sep: str = "||") -> bytes:
        """pvRt([str], sep) -> 16-byte integrity checksum."""
        arr_ptr = self.pin(self.new_string_array(arr))
        sep_ptr = self.new_string(sep)
        try:
            self.set_args_len(2)
            return self.read_u8_result(int(self.exports["pvRt"](self.store, arr_ptr, sep_ptr)))
        finally:
            self.unpin(arr_ptr)
