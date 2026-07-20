"""Overrides À CHAUD du bot et du cerveau — persistés, bornés, fail-safe.

Deux magasins :
- BOT   : /app/data/bot_overrides.json (voix, heures des briefs, brief IA, risque manuel
          par défaut) — lu par voice.py / scheduler.py À CHAQUE usage (jamais caché).
- BRAIN : <mt5_cmd_dir>/BRAIN_OVERRIDES.json (caps du cerveau) — écrit ici, relu par le
          runner à chaque cycle. Le bot n'écrit QUE dans sa zone tg_bridge (montage).

Toute valeur hors borne est refusée à l'écriture ET ignorée à la lecture (défaut config).
"""
from __future__ import annotations

import json
import os
import time

from .config import settings

_BOT_PATH = "data/bot_overrides.json"

# clé -> (min, max) pour les numériques ; None = booléen ; liste = énumération
BOT_BOUNDS: dict = {
    "voice_brief_enabled": None,
    "voice_ai_narrative": None,
    "voice_tts_enabled": None,
    "voice_brief_hours": "hours",          # format "HH:MM,HH:MM,…" validé à part
    # Rappel « tes trades + ton compte » : créneau INDÉPENDANT du brief vocal (défaut 07:00).
    "trades_report_enabled": None,
    "trades_report_hours": "hours",
    "voice_tts_voice": ["fr-FR-VivienneMultilingualNeural", "fr-FR-DeniseNeural", "fr-FR-HenriNeural"],
    "manual_risk_default": (0.1, 1.0),
}

BRAIN_BOUNDS: dict = {
    "strategy_cluster_max_positions": (1, 10),
    "strategy_max_aggregate_r": (1.0, 10.0),
}


def _valid_hours(raw: str) -> bool:
    parts = [p.strip() for p in str(raw).replace(";", ",").split(",") if p.strip()]
    if not parts or len(parts) > 6:
        return False
    for p in parts:
        h, _, m = p.partition(":")
        if not (h.isdigit() and m.isdigit() and 0 <= int(h) < 24 and 0 <= int(m) < 60):
            return False
    return True


def _check(bounds: dict, key: str, value):
    rule = bounds.get(key, "__absent__")
    if rule == "__absent__":
        raise ValueError(f"clé inconnue: {key}")
    if rule is None:
        if not isinstance(value, bool):
            raise ValueError("booléen attendu")
    elif rule == "hours":
        if not _valid_hours(value):
            raise ValueError("format heures invalide (HH:MM,HH:MM)")
    elif isinstance(rule, list):
        if value not in rule:
            raise ValueError("valeur hors énumération")
    else:
        lo, hi = rule
        v = float(value)
        if not (lo <= v <= hi):
            raise ValueError(f"hors borne [{lo}-{hi}]")


def _read(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(path: str, data: dict) -> None:
    tmp = path + ".tmp"
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


# ----- BOT ---------------------------------------------------------------------------------

def bot_get(key: str, default):
    """Valeur à chaud (fichier relu, jamais caché) ; défaut si absent/invalide."""
    val = _read(_BOT_PATH).get(key, "__absent__")
    if val == "__absent__":
        return default
    try:
        _check(BOT_BOUNDS, key, val)
        return val
    except ValueError:
        return default


def bot_set(key: str, value) -> None:
    _check(BOT_BOUNDS, key, value)          # ValueError si invalide → l'UI l'affiche
    data = _read(_BOT_PATH)
    data[key] = value
    data["_updated"] = int(time.time())
    _write(_BOT_PATH, data)


# ----- BRAIN -------------------------------------------------------------------------------

def _brain_path() -> str:
    return os.path.join(settings.mt5_cmd_dir, "BRAIN_OVERRIDES.json")


def brain_all() -> dict:
    return {k: v for k, v in _read(_brain_path()).items() if not k.startswith("_")}


def brain_set(key: str, value) -> None:
    _check(BRAIN_BOUNDS, key, value)
    data = _read(_brain_path())
    data[key] = value
    data["_updated"] = int(time.time())
    _write(_brain_path(), data)
