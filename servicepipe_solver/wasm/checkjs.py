"""High-level checkjs (fe2ee688) exports used by the spjs fingerprint pipeline.

The exact export names and ABI (Uint8Array align 0, string[] align 2, …) were recovered from the
decoded checkjs glue. Byte-for-byte identical to the browser checkjs.

  export            wrapper                    ABI
  ----------------- -------------------------- ------------------------------------------------------
  OCpNUhQc(origin)  initClientState  -> __spd  R(str)->externref
  pmOWcGBo(...)     initPayloadManager -> ref  (spd, key, ver, uid, ts)
  SRWMoIOc(ref,u8,  formPayload -> spjs        n = __newArray(b,13,0,u8)  (Uint8Array, align 0)
    tsStr)
  WLYasvRE(arr,sep) getPayloadIntegrityChecksum arr = __newArray(...,10,2) (string[]); joins in-wasm
  TTYdqeOF(arr,seed) shuffle -> permuted array  arr = __newArray(W,7,2) (Int32Array, align 2)
  bPYuLzq(str)      hashMD5 -> hex string       R(str)->externref
"""

from __future__ import annotations

from ..config import DEFAULT_PROFILE, CheckjsProfile
from .runtime import AssemblyScriptRuntime


class CheckjsRuntime(AssemblyScriptRuntime):
    """The vendored checkjs WASM, exposing the fingerprint-signing exports."""

    def __init__(self, wasm_bytes: bytes, *, profile: CheckjsProfile = DEFAULT_PROFILE):
        super().__init__(wasm_bytes)
        self.profile = profile

    @classmethod
    def load(cls, profile: CheckjsProfile = DEFAULT_PROFILE) -> CheckjsRuntime:
        """Build from the bundled checkjs WASM named by ``profile``."""
        from ..resources import read_bytes

        return cls(read_bytes(profile.wasm_resource), profile=profile)

    def init_client_state(self, origin: str) -> int:
        """__spd = initClientState(origin)  (OCpNUhQc). Returns a pinned externref ptr."""
        origin_ptr = self.new_string(origin)
        return self.pin(int(self.exports["OCpNUhQc"](self.store, origin_ptr)))

    def init_payload_manager(self, spd_ptr: int, key: int, app_version: int, id_uid: str, sc_ts: str) -> int:
        """payloadManagerRef = pmOWcGBo(spd, key, app_version, id_uid, sc_ts)."""
        spd = self.pin(spd_ptr)
        uid_ptr = self.pin(self.new_string(id_uid))
        ts_ptr = self.new_string(sc_ts)
        try:
            return self.pin(int(self.exports["pmOWcGBo"](self.store, spd, key, app_version, uid_ptr, ts_ptr)))
        finally:
            self.unpin(spd)
            self.unpin(uid_ptr)

    def form_payload(self, ref_ptr: int, payload_bytes: bytes, ts: str) -> str:
        """spjs = formPayload(ref, u8, ts)  (SRWMoIOc). Returns '<ts>_<ji>_<rnd>_<md5>_<b64>'."""
        ref = self.pin(ref_ptr)
        payload_ptr = self.pin(self.new_u8_array(payload_bytes))
        ts_ptr = self.new_string(ts)
        try:
            return self.get_string(int(self.exports["SRWMoIOc"](self.store, ref, payload_ptr, ts_ptr)))
        finally:
            self.unpin(ref)
            self.unpin(payload_ptr)

    def checksum(self, strings: list[str], sep: str = "||") -> bytes:
        """tmIl = getPayloadIntegrityChecksum(H) = WLYasvRE(H, '||') -> 16-byte MD5 of sep.join(H)."""
        arr_ptr = self.pin(self.new_string_array(strings))
        sep_ptr = self.new_string(sep)
        try:
            self.set_args_len(2)
            return self.read_u8_result(int(self.exports["WLYasvRE"](self.store, arr_ptr, sep_ptr)))
        finally:
            self.unpin(arr_ptr)

    def shuffle(self, values: list[int], seed: int | None = None) -> list[int]:
        """WasmLib.shuffle(arr, seed) (TTYdqeOF) — seeded permutation of an Int32Array."""
        if seed is None:
            seed = self.profile.shuffle_seed
        arr_ptr = self.pin(self.new_i32_array(values))
        try:
            result_ptr = self.pin(int(self.exports["TTYdqeOF"](self.store, arr_ptr, seed)))
            result = self.read_i32_result(result_ptr)
            self.unpin(result_ptr)
            return result
        finally:
            try:
                self.unpin(arr_ptr)
            except Exception:
                pass

    def hash_md5(self, text: str) -> str:
        """hashMD5(str) (bPYuLzq) -> hex string."""
        text_ptr = self.new_string(text)
        return self.get_string(int(self.exports["bPYuLzq"](self.store, text_ptr)))

    def shuffle_timestamp(self, ts) -> int:
        """zNYD = shuffleTimestamp(ts): keep the first digit, permute the rest with the seeded shuffle."""
        digits = [int(c) for c in str(int(ts))]
        first, rest = digits[0], digits[1:]
        shuffled = self.shuffle(rest, self.profile.shuffle_seed) if rest else []
        return int(str(first) + "".join(str(b) for b in shuffled))
