#!/usr/bin/env python3
"""Patch libmmcamera2_stats_modules.so to bypass the DMBR AEC crash.

The original dmbr_aec_calculate() dereferences a null DMBR context on this
Halium setup, crashing the camera provider when video recording starts.
Replace the function entry with `movs r0, #0; bx lr` (return 0 immediately).
The return value is ignored by aec_port_send_aec_update(); the DMBR feature
is sacrificed to keep video recording alive.

Install the result via the Halium overlay:
    /usr/share/halium-overlay/vendor/lib/libmmcamera2_stats_modules.so

Usage:
    python3 patch-libmmcamera2_stats.py INPUT OUTPUT
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ORIG_SHA256 = "6fa05096de339727ac4a6737fda90900779584202bc78c745e459acbabfcf88d"
PATCHED_SHA256 = "a158c6ee3b7780ee7a6c247cc548adb84ec30594ba73296c410fb9283982079f"

OFFSET = 0xDA50
ORIG_BYTES = bytes.fromhex("2de9f04f")  # push.w {r4-r11, lr} (dmbr_aec_calculate)
PATCHED_BYTES = bytes.fromhex("00207047")  # movs r0, #0; bx lr


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])
    data = bytearray(src.read_bytes())
    digest = sha256(data)
    if digest == PATCHED_SHA256:
        dst.write_bytes(data)
        print(f"already patched: {dst}")
        return 0
    if digest != ORIG_SHA256:
        print(f"unexpected input sha256: {digest}", file=sys.stderr)
        print(f"expected original: {ORIG_SHA256}", file=sys.stderr)
        return 1
    if data[OFFSET:OFFSET + len(ORIG_BYTES)] != ORIG_BYTES:
        print(f"unexpected bytes at {OFFSET:#x}: {data[OFFSET:OFFSET + len(ORIG_BYTES)].hex()}", file=sys.stderr)
        return 1
    data[OFFSET:OFFSET + len(PATCHED_BYTES)] = PATCHED_BYTES
    out = bytes(data)
    if sha256(out) != PATCHED_SHA256:
        print("patched output hash mismatch", file=sys.stderr)
        return 1
    dst.write_bytes(out)
    print(f"wrote {dst} sha256={PATCHED_SHA256}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
