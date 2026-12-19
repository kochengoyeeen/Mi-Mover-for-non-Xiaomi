#!/usr/bin/env python3
"""Patch a decoded (apktool) Mi Mover tree so it runs on non-Xiaomi ROMs.

1. Replace every call to IBackupManager.hasBackupPassword() with "false".
   Newer Android removed that method -> NoSuchMethodError when tapping Old/New.
2. Drop two private framework attributes from styles.xml so that apktool can
   rebuild the resources (aapt2 rejects them as private).
"""
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])

call = re.compile(
    r"invoke-interface \{(\w+)\}, Landroid/app/backup/IBackupManager;->"
    r"hasBackupPassword\(\)Z\s*(?:\.line \d+\s*)*move-result (\w+)"
)

patched = 0
for f in root.glob("smali*/**/*.smali"):
    text = f.read_text(encoding="utf-8")
    if "hasBackupPassword" not in text:
        continue
    new, n = call.subn(lambda m: f"const/4 {m.group(2)}, 0x0", text)
    if n:
        f.write_text(new, encoding="utf-8")
        patched += n
        print(f"patched {n} call(s) in {f.relative_to(root)}")

if patched == 0:
    sys.exit("ERROR: no hasBackupPassword() call found - APK version not supported?")

styles = root / "res/values/styles.xml"
if styles.exists():
    lines = styles.read_text(encoding="utf-8").splitlines(keepends=True)
    kept = [l for l in lines if "android:pointerIconCopy" not in l and "android:regularColor" not in l]
    if len(kept) != len(lines):
        styles.write_text("".join(kept), encoding="utf-8")
        print(f"removed {len(lines) - len(kept)} private style attribute(s)")

print(f"OK: {patched} call(s) patched")
