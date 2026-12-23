#!/bin/sh
# Builds Oh!Key for macOS into dist/ : OhKey-vX.Y-mac.dmg (open it, drag Oh!Key to Applications).
cd "$(dirname "$0")/.." || exit 1
python3 -m pip install --upgrade pyinstaller pystray pillow pyobjc-framework-Quartz pyobjc-framework-Cocoa || exit 1
python3 build.py
