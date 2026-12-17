#!/bin/sh
# Baut Insel.app auf diesem Mac und öffnet sie. Aufruf: sh mac/bauen.sh
set -e
HIER=$(cd "$(dirname "$0")" && pwd)
ORDNER=$(dirname "$HIER")
ZIEL="$HOME/Applications/Insel.app"

if ! xcrun --find swiftc >/dev/null 2>&1; then
  echo "Es fehlen die Entwicklerwerkzeuge von Apple. Installiere sie mit:"
  echo "  xcode-select --install"
  echo "und starte danach dieses Skript nochmals."
  exit 1
fi
PYTHON=$(python3 -c 'import sys; print(sys.executable)')
BAU=$(mktemp -d)
trap 'rm -rf "${BAU:?}"' EXIT
APP="$BAU/Insel.app"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"

echo "Die App wird gebaut, das dauert einen Moment ..."
xcrun swiftc -swift-version 5 -O "$HIER/main.swift" -o "$APP/Contents/MacOS/Insel"

mkdir "$BAU/Insel.iconset"
for g in 16 32 128 256 512; do
  sips -z $g $g "$ORDNER/web/icon.png" --out "$BAU/Insel.iconset/icon_${g}x${g}.png" >/dev/null
done
iconutil -c icns "$BAU/Insel.iconset" -o "$APP/Contents/Resources/Insel.icns" || echo "Hinweis: App-Symbol fehlt, sonst alles gut."

"$PYTHON" - "$APP/Contents/Info.plist" "$ORDNER" "$PYTHON" <<'PY'
import plistlib, sys
with open(sys.argv[1], "wb") as f:
    plistlib.dump({
        "CFBundleName": "Insel", "CFBundleDisplayName": "Insel", "CFBundleExecutable": "Insel",
        "CFBundleIdentifier": "lokal.insel", "CFBundlePackageType": "APPL", "CFBundleIconFile": "Insel",
        "CFBundleShortVersionString": "1.0", "CFBundleVersion": "1", "LSMinimumSystemVersion": "11.0",
        "LSUIElement": True, "NSHighResolutionCapable": True,
        "NSAppTransportSecurity": {"NSAllowsLocalNetworking": True},
        "InselOrdner": sys.argv[2], "InselPython": sys.argv[3]}, f)
PY
codesign --force --sign - "$APP"

if pgrep -x Insel >/dev/null; then
  osascript -e 'tell application id "lokal.insel" to quit' >/dev/null 2>&1 || true
  sleep 3
fi
mkdir -p "$HOME/Applications"
rm -rf "${HOME:?}/Applications/Insel.app"
mv "$APP" "$ZIEL"
open "$ZIEL"
echo "Fertig. Oben in der Menüleiste ist jetzt eine Pfote."
echo "Die App liegt in $ZIEL"
