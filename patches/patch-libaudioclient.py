#!/usr/bin/env python3
"""Patch libaudioclient.so to avoid the AudioSystem lock deadlock.

Halium does not publish the Android `media.audio_flinger` service. When an
AudioRecord is released, AudioRecord::~AudioRecord() calls
AudioSystem::releaseAudioSessionId(), which calls get_audio_flinger() while
holding AudioSystem's global lock and loops forever waiting for the missing
service. That permanently blocks later AudioRecord creation
(get_camera_record_service()) and makes video recording hang.

Replace AudioSystem::releaseAudioSessionId() with an immediate `ret`.
There is no Android AudioFlinger to release a session on, so skipping it is
safe for the camera recording path.

Install the result via the Halium overlay:
    /usr/share/halium-overlay/system/lib64/libaudioclient.so

Usage:
    python3 patch-libaudioclient.py INPUT OUTPUT
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ORIG_SHA256 = "4379c60284ca9f92a1b7a5fe1b00bfcb0830dcc25ae6dd055e9b71961958f6d7"
PATCHED_SHA256 = "663080ff12b208b1e1c556505a3400a1a7d555628c25463c7b620801c2d289a7"

OFFSET = 0x67344
ORIG_BYTES = bytes.fromhex("ff0301d1")  # sub sp, sp, #64
PATCHED_BYTES = bytes.fromhex("c0035fd6")  # ret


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
