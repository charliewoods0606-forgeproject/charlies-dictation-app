#!/bin/zsh
# Stops Local Dictation and stops it starting at login. Keeps your recordings
# (~/Library/Application Support/LocalDictation) and the app itself.
launchctl bootout "gui/$(id -u)/local.charlie.dictation" 2>/dev/null
rm -f "$HOME/Library/LaunchAgents/local.charlie.dictation.plist"
pkill -f "Local Dictation.app/Contents/MacOS/LocalDictation" 2>/dev/null
echo "Stopped, and it won't start at login."
