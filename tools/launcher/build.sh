#!/bin/bash
# Builds Solgrave.app in the project folder: a double-click launcher that starts tools/serve.py and opens the game.
# Run: bash tools/launcher/build.sh        (needs Node and Chrome for the icon; without them the app gets no icon)
set -e
HERE="$(cd "$(dirname "$0")/../.." && pwd)"
APP="$HERE/Solgrave.app"
TMP="$(mktemp -d)"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"

cat > "$APP/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Solgrave</string>
  <key>CFBundleDisplayName</key><string>Solgrave</string>
  <key>CFBundleIdentifier</key><string>local.solgrave.launcher</string>
  <key>CFBundleVersion</key><string>1</string>
  <key>CFBundleShortVersionString</key><string>1.0</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleExecutable</key><string>Solgrave</string>
  <key>CFBundleIconFile</key><string>Solgrave</string>
  <key>LSUIElement</key><true/>
  <key>LSMinimumSystemVersion</key><string>11.0</string>
</dict></plist>
PLIST

cat > "$APP/Contents/MacOS/Solgrave" <<'RUN'
#!/bin/bash
# Starts Solgrave's small local server (unless one is already running) and opens the game in the default browser.
# The server stops by itself a few minutes after the last game window is closed.
HERE="$(cd "$(dirname "$0")/../../.." && pwd)"
[ -f "$HERE/tools/serve.py" ] || HERE="$HOME/Projects/Solgrave"
if [ ! -f "$HERE/tools/serve.py" ]; then
  osascript -e 'display alert "Solgrave cannot find its game folder" message "Keep Solgrave.app inside the Solgrave folder (next to index.html)."'
  exit 1
fi
PY=""
for P in /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do [ -x "$P" ] && PY="$P" && break; done
if [ -z "$PY" ]; then
  osascript -e 'display alert "Solgrave needs Python 3" message "Install Python 3 from python.org, then open Solgrave again."'
  exit 1
fi
nohup "$PY" "$HERE/tools/serve.py" >/dev/null 2>&1 &
disown
exit 0
RUN
chmod +x "$APP/Contents/MacOS/Solgrave"

# the icon
if command -v node >/dev/null && node "$HERE/tools/drive.mjs" "$HERE/tools/launcher/icon-shot.mjs" "$TMP" >/dev/null 2>&1 && [ -f "$TMP/icon-1024.png" ]; then
  SET="$TMP/Solgrave.iconset"; mkdir -p "$SET"
  for S in 16 32 128 256 512; do
    sips -z $S $S "$TMP/icon-1024.png" --out "$SET/icon_${S}x${S}.png" >/dev/null
    D=$((S * 2)); sips -z $D $D "$TMP/icon-1024.png" --out "$SET/icon_${S}x${S}@2x.png" >/dev/null
  done
  iconutil -c icns "$SET" -o "$APP/Contents/Resources/Solgrave.icns"
  cp "$TMP/icon-1024.png" "$HERE/assets/icon-1024.png"
  echo "icon made"
else
  echo "no icon (Node or Chrome missing); the app still works"
fi
rm -rf "$TMP"
touch "$APP"
echo "built $APP"
