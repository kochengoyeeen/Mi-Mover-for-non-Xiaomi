#!/usr/bin/env bash
# Build the KernelSU/Magisk/APatch module from YOUR OWN copy of Mi Mover.
# Usage: tools/build.sh /path/to/MiMover.apk
# Needs: java (17+), python3, unzip, zip, curl
set -euo pipefail

APK="${1:?usage: tools/build.sh /path/to/original/MiMover.apk}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$ROOT/build"
DIST="$ROOT/dist"
TOOLS="$WORK/tools"
APKTOOL_VER=2.10.0
SIGNER_VER=1.3.0

for c in java python3 unzip zip curl; do
  command -v "$c" >/dev/null || { echo "missing dependency: $c" >&2; exit 1; }
done
[ -f "$APK" ] || { echo "APK not found: $APK" >&2; exit 1; }
unzip -p "$APK" AndroidManifest.xml >/dev/null 2>&1 || { echo "not a valid APK: $APK" >&2; exit 1; }

mkdir -p "$TOOLS" "$DIST"
[ -f "$TOOLS/apktool.jar" ] || curl -fsSL -o "$TOOLS/apktool.jar" \
  "https://github.com/iBotPeaches/Apktool/releases/download/v${APKTOOL_VER}/apktool_${APKTOOL_VER}.jar"
[ -f "$TOOLS/uber-apk-signer.jar" ] || curl -fsSL -o "$TOOLS/uber-apk-signer.jar" \
  "https://github.com/patrickfav/uber-apk-signer/releases/download/v${SIGNER_VER}/uber-apk-signer-${SIGNER_VER}.jar"

rm -rf "$WORK/dec" "$WORK/signed" "$WORK/module" "$WORK/unsigned.apk"

echo "==> decode"
java -jar "$TOOLS/apktool.jar" d -f -o "$WORK/dec" "$APK" >/dev/null

echo "==> patch"
python3 "$ROOT/tools/patch_smali.py" "$WORK/dec"

echo "==> rebuild"
java -jar "$TOOLS/apktool.jar" b -f -o "$WORK/unsigned.apk" "$WORK/dec" >/dev/null

echo "==> zipalign + sign (debug key)"
java -jar "$TOOLS/uber-apk-signer.jar" -a "$WORK/unsigned.apk" --allowResign -o "$WORK/signed" >/dev/null

echo "==> assemble module"
cp -r "$ROOT/module" "$WORK/module"
rm -f "$WORK/module/system/priv-app/MiMover/.gitkeep"
APPDIR="$WORK/module/system/priv-app/MiMover"
cp "$WORK/signed/"*-aligned-debugSigned.apk "$APPDIR/MiMover.apk"
# System apps do not get native libs extracted at runtime -> ship them as plain files
mkdir -p "$APPDIR/lib/arm64"
unzip -q -j -o "$APK" 'lib/arm64-v8a/*.so' -d "$APPDIR/lib/arm64"
# The APK is re-signed, but libmitransfer_lr.so insists on Xiaomi's signature -> neutralise that check
echo "==> patch native signature check"
python3 "$ROOT/tools/patch_native.py" "$APPDIR/lib/arm64/libmitransfer_lr.so"
find "$WORK/module" -type d -exec chmod 0755 {} +
find "$WORK/module" -type f -exec chmod 0644 {} +

VERSION="$(sed -n 's/^version=//p' "$WORK/module/module.prop")"
OUT="$DIST/mi-mover-aosp-module-${VERSION}.zip"
rm -f "$OUT"
(cd "$WORK/module" && zip -q -r -X "$OUT" META-INF module.prop system.prop system)
echo "==> done: $OUT"
