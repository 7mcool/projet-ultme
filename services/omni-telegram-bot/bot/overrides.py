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

# clé -> (min, max) pour les numériques ; None = booléen ; liste = énumération ;
#        "hours" = créneaux "HH:MM,HH:MM…" (6 max) ; "hours:N" = idem avec N créneaux max.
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
    # --- Envoi des signaux d'étude (contrat cerveau ↔ bot, relu à chaud par le runner) ---
    # Les signaux ne partent plus en continu : rendez-vous fixes, les meilleurs d'abord.
    "strategy_signal_windows": "hours:12",     # heures UTC "HH:MM,…" (1 à 12 créneaux)
    "strategy_signal_max_per_window": (1, 20),
    "strategy_signal_min_score": (0, 100),
    "strategy_signal_quiet": (0, 1),           # 1 = aucun envoi, la mesure continue
    # --- ⚖️ Le juge de la mesure (contrat G3, relu à chaud par le runner) ---
    # heure UTC du passage quotidien (-1 = jamais tout seul, uniquement à la demande),
    # et nombre de trades résolus exigés avant qu'un panier reçoive un verdict.
    "strategy_gate_hour_utc": (-1, 23),
    "strategy_gate_min_n": (10, 200),
}

# Réglages entiers (le reste des numériques est flottant) — sert au transtypage des saisies.
INT_KEYS: frozenset = frozenset({
    "strategy_cluster_max_positions",
    "strategy_signal_max_per_window",
    "strategy_signal_min_score",
    "strategy_signal_quiet",
    "strategy_gate_hour_utc",
    "strategy_gate_min_n",
})

_HOURS_MAX_DEFAULT = 6


def is_hours_rule(rule) -> bool:
    return isinstance(rule, str) and rule.split(":", 1)[0] == "hours"


def hours_max(rule) -> int:
    """Nombre de créneaux acceptés par une règle « hours » / « hours:N »."""
    _, _, n = str(rule).partition(":")
    return int(n) if n.isdigit() and int(n) > 0 else _HOURS_MAX_DEFAULT


def normalize_hours(raw, max_slots: int = _HOURS_MAX_DEFAULT) -> str:
    """« 8:5 , 12:05 » → « 08:05,12:05 » (doublons retirés, ordre chronologique).

    Lève ValueError si un créneau est illisible, hors plage, ou s'il y en a trop / aucun :
    c'est la SEULE porte d'entrée des heures saisies à la main.
    """
    txt = str(raw).replace(";", ",").replace(" ", ",")
    parts = [p for p in (q.strip() for q in txt.split(",")) if p]
    if not parts:
        raise ValueError("aucun créneau : écris au moins une heure au format HH:MM")
    slots: list[str] = []
    for p in parts:
        h, sep, m = p.partition(":")
        if not (sep and h.isdigit() and m.isdigit() and len(h) <= 2 and len(m) <= 2
                and 0 <= int(h) < 24 and 0 <= int(m) < 60):
            raise ValueError(f"créneau illisible : « {p} » (attendu HH:MM entre 00:00 et 23:59)")
        slot = f"{int(h):02d}:{int(m):02d}"
        if slot not in slots:
            slots.append(slot)
    if len(slots) > max_slots:
        raise ValueError(f"{len(slots)} créneaux : {max_slots} au maximum")
    return ",".join(sorted(slots))


def _valid_hours(raw, max_slots: int = _HOURS_MAX_DEFAULT) -> bool:
    try:
        normalize_hours(raw, max_slots)
    except ValueError:
        return False
    return True


def _check(bounds: dict, key: str, value):
    rule = bounds.get(key, "__absent__")
    if rule == "__absent__":
        raise ValueError(f"clé inconnue: {key}")
    if rule is None:
        if not isinstance(value, bool):
            raise ValueError("booléen attendu")
    elif is_hours_rule(rule):
        if not _valid_hours(value, hours_max(rule)):
            raise ValueError(f"format heures invalide (HH:MM,HH:MM… — "
                             f"{hours_max(rule)} créneaux max)")
    elif isinstance(rule, list):
        if value not in rule:
            raise ValueError("valeur hors énumération")
    else:
        lo, hi = rule
        try:
            v = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"nombre attendu, entre {_num(lo)} et {_num(hi)}") from None
        if not (lo <= v <= hi):
            raise ValueError(f"hors borne : entre {_num(lo)} et {_num(hi)}")


def _num(x) -> str:
    """Borne lisible : 10 plutôt que 10.0, 0.1 reste 0.1."""
    f = float(x)
    return str(int(f)) if f == int(f) else str(f)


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
