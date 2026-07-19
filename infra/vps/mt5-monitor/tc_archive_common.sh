#!/usr/bin/env bash
# Archive l'etat actuel des fichiers AI_TC_DETAIL_* lisibles par OMNI.
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
[ -f "$DIR/monitor.env" ] && . "$DIR/monitor.env"

python3 "$DIR/tc_archive_common.py"
