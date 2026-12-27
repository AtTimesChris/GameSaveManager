#!/bin/bash
# Double-click launcher for the Steam Deck (choose "Execute in Terminal"), and the file to add to Steam.
# Needs to be marked executable once:  chmod +x GameSaveManager.sh
cd "$(dirname "$(readlink -f "$0")")" || exit 1
python3 savemanager.py
code=$?
# 16.2: only in a window with a keyboard. Started by Steam there is none: this waited for ever, and Steam showed a blank screen until "Abort game"
if [ -t 0 ] && [ -t 1 ] && [ -z "$SteamGamepadUI" ]; then
    echo
    read -r -p "Press Enter to close..."
fi
exit $code
