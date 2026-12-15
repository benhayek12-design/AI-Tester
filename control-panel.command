#!/bin/sh
# Double-click (macOS) or run (Linux) to open the AI-Tester control panel in your browser.
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then exec python3 _tools/control_panel.py; else exec python _tools/control_panel.py; fi
