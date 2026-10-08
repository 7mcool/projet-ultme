#!/bin/sh
set -eu

export WINEPREFIX="${WINEPREFIX:-/config/.wine}"
exec /opt/wine-stable/bin/wine \
  "/config/.wine/drive_c/Program Files (x86)/Python39-32/python.exe" \
  'Z:\tmp\mt5_symbol_probe.py' "$@"
