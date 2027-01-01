#!/usr/bin/env python3
"""Patch Ubuntu Touch libaalcamera.so for lavender video recording.

Change the hardcoded MediaRecorder audio sampling rate from 96000 Hz to
48000 Hz, which the Android audio HAL / AudioRecord path accepts.

Usage:
    python3 patch-libaalcamera.py INPUT OUTPUT

The input must match the unpatched build installed on the device.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ORIG_SHA256 = "2369e1826f59c982d452d55342ff3cb099834052f64b6cb9318f8d7fd513c69c"
PATCHED_SHA256 = "bb4a8f7d33b7df2f6d05ecf47f116228e5d197fc10fdbf03e9a0507880cde1e5"

# (offset, original bytes, patched bytes)
PATCHES = [
    # AalMediaRecorderControl::startRecording: mov w2, #30464 (0x7700)
    # -> mov w2, #48000 (0xbb80), plus remove the movk that made it 96000.
    (0x280BC, bytes.fromhex("02e08e52"), bytes.fromhex("02709752")),
    (0x280C8, bytes.fromhex("2200a072"), bytes.fromhex("1f2003d5")),
]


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
    for offset, old, new in PATCHES:
        if data[offset:offset + len(old)] != old:
            print(f"unexpected bytes at {offset:#x}: {data[offset:offset + len(old)].hex()}", file=sys.stderr)
            return 1
        data[offset:offset + len(new)] = new
    out = bytes(data)
    if sha256(out) != PATCHED_SHA256:
        print("patched output hash mismatch", file=sys.stderr)
        return 1
    dst.write_bytes(out)
    print(f"wrote {dst} sha256={PATCHED_SHA256}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
