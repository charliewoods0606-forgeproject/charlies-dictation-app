#!/bin/zsh
# Builds "Local Dictation.app" in ~/Applications and starts it at login.
# Safe to run again (e.g. after updating the code).
set -e
cd "$(dirname "$0")"
PROJECT="$PWD"
[[ -x .venv/bin/python ]] || { uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt; }
PYHOME="$(.venv/bin/python -c 'import sys; print(sys.base_prefix)')"
SITEPKG="$(.venv/bin/python -c 'import site; print(site.getsitepackages()[0])')"
APP="$HOME/Applications/Local Dictation.app"
BIN="$APP/Contents/MacOS/LocalDictation"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
# Rebuilding changes the signature and macOS would forget its permissions,
# so only build when there is no app or the launcher changed.
if [[ ! -x "$BIN" || packaging/launcher.c -nt "$BIN" ]]; then
clang -O2 -o "$BIN" packaging/launcher.c \
  -DPYHOME="\"$PYHOME\"" -DSITEPKG="\"$SITEPKG\"" -DPROJECT="\"$PROJECT\""
cat > "$APP/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Local Dictation</string>
  <key>CFBundleDisplayName</key><string>Local Dictation</string>
  <key>CFBundleIdentifier</key><string>local.charlie.dictation</string>
  <key>CFBundleExecutable</key><string>LocalDictation</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>1.0</string>
  <key>CFBundleVersion</key><string>1</string>
  <key>LSUIElement</key><true/>
  <key>NSMicrophoneUsageDescription</key><string>Local Dictation listens only while you hold Fn. Audio never leaves this Mac.</string>
</dict></plist>
PLIST
codesign --force --sign - --identifier local.charlie.dictation "$APP"
fi

[[ "$NO_START" == 1 ]] && { echo "Built (not started)."; exit 0; }
AGENT="$HOME/Library/LaunchAgents/local.charlie.dictation.plist"
cat > "$AGENT" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>local.charlie.dictation</string>
  <key>ProgramArguments</key><array><string>$BIN</string></array>
  <key>RunAtLoad</key><true/>
  <key>ProcessType</key><string>Interactive</string>
  <key>StandardErrorPath</key><string>$HOME/Library/Application Support/LocalDictation/stderr.log</string>
</dict></plist>
PLIST
mkdir -p "$HOME/Library/Application Support/LocalDictation"
launchctl bootout "gui/$(id -u)/local.charlie.dictation" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$AGENT"
echo "Installed. Look for 🎙 in the menu bar."
