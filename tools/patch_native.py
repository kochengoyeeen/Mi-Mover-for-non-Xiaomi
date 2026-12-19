#!/usr/bin/env python3
"""Neutralise the APK-signature self-check in Mi Mover's libmitransfer_lr.so (arm64).

Why: NativeHandler.generator() (SSID / password / seed generation for the hotspot)
first verifies that the APK is signed with Xiaomi's certificate (md5 compared with
SIGN_RELEASE / SIGN_DEBUG). A repacked/re-signed APK fails this check, generator()
returns "" and the app crashes with NumberFormatException in NetworkUtils.y()
(HostStateMachine, Starting2GHzState) when pressing "New".

Patch: make the two check functions return 1 (true):
    0x636dc  internal wrapper called by generator()
    0x631bc  checkSignature(JNIEnv*, jobject)
Both start with a stack-frame setup; we overwrite the first two instructions with
    mov w0, #1 ; ret

Only the exact libmitransfer_lr.so shipped with Mi Mover 4.6.2.4 (arm64) is supported;
the script verifies the original bytes and refuses to patch anything else.
"""
import pathlib
import sys

MOV_W0_1_RET = bytes.fromhex("20008052" "c0035fd6")  # mov w0,#1 ; ret

# (file offset, expected original first instruction, name)
PATCHES = [
    (0x636DC, bytes.fromhex("ffc300d1"), "signature wrapper"),   # sub sp, sp, #0x30
    (0x631BC, bytes.fromhex("ff8301d1"), "checkSignature"),      # sub sp, sp, #0x60
]

path = pathlib.Path(sys.argv[1])
data = bytearray(path.read_bytes())

done = 0
for off, orig, name in PATCHES:
    cur = bytes(data[off:off + 4])
    if bytes(data[off:off + 8]) == MOV_W0_1_RET:
        print(f"already patched: {name}")
        done += 1
        continue
    if cur != orig:
        sys.exit(f"ERROR: unexpected bytes at {hex(off)} ({name}): {cur.hex()} - unsupported libmitransfer_lr.so version")
    data[off:off + 8] = MOV_W0_1_RET
    print(f"patched {name} @ {hex(off)}")
    done += 1

path.write_bytes(bytes(data))
print(f"OK: {done} patch(es) applied to {path}")
