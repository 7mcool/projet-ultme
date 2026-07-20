"""Trace des DÉCISIONS HUMAINES sur les signaux d'étude — pour que la mesure apprenne.

Quand tu prends, modifies ou ignores un signal depuis Telegram, le bot AJOUTE une ligne JSON
dans `<mt5_cmd_dir>/HUMAN_DECISIONS.jsonl` (tg_bridge = la SEULE zone où le bot a le droit
d'écrire). Le cerveau l'ingère à chaque cycle avec un curseur d'octets persisté et n'efface
JAMAIS le fichier : on écrit donc uniquement en APPEND, sans jamais réécrire ni tronquer.

Format EXACT d'une ligne (contrat partagé) :
  {"ts":1784530000,"uid":8641117832,"token":"ab12cd34ef","zone_id":"...","symbol":"ETHUSDm",
   "decision":"TAKEN|MODIFIED|IGNORED","plan":{"entry":..,"sl":..,"tp":..,"risk":..},
   "orig":{"entry":..,"sl":..,"tp":..},"result":"OK ..."}
  IGNORED → "plan" et "result" valent null.

Fail-safe ASSUMÉ : une trace perdue est un manque à la mesure, pas une panne. Aucune erreur
d'écriture ne remonte à l'utilisateur — on journalise et on continue.
"""
from __future__ import annotations

import json
import logging
import os
import time

from .config import settings

log = logging.getLogger("omni.human_log")

FILENAME = "HUMAN_DECISIONS.jsonl"
DECISIONS = ("TAKEN", "MODIFIED", "IGNORED")


def path() -> str:
    """Même répertoire inscriptible que le pont de commande (cf. mt5_bridge._cmd_path)."""
    return os.path.join(settings.mt5_cmd_dir, FILENAME)


def _num(value):
    """Prix/risque en float pour un JSON propre ; None si non numérique (jamais d'exception)."""
    if value is None:
        return None
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return None


def _plan(d) -> dict | None:
    if not isinstance(d, dict):
        return None
    return {k: _num(d.get(k)) for k in ("entry", "sl", "tp", "risk")}


def _orig(d) -> dict | None:
    if not isinstance(d, dict):
        return None
    return {k: _num(d.get(k)) for k in ("entry", "sl", "tp")}


def build_line(uid: int, token: str, zone_id: str, symbol: str, decision: str,
               plan=None, orig=None, result=None, ts: int | None = None) -> dict:
    """L'objet JSON exact du contrat (pur, testable sans écrire sur disque)."""
    decision = str(decision or "").upper()
    if decision not in DECISIONS:
        raise ValueError(f"décision inconnue: {decision}")
    row = {
        "ts": int(ts if ts is not None else time.time()),
        "uid": int(uid or 0),
        "token": str(token or ""),
        "zone_id": str(zone_id or ""),
        "symbol": str(symbol or ""),
        "decision": decision,
        # Un « ignoré » n'a ni plan ni verdict d'exécution : le contrat impose null.
        "plan": None if decision == "IGNORED" else _plan(plan),
        "orig": _orig(orig),
        "result": None if decision == "IGNORED" else (str(result) if result is not None else None),
    }
    return row


def record(uid: int, token: str, zone_id: str, symbol: str, decision: str,
           plan=None, orig=None, result=None) -> bool:
    """Ajoute la décision au journal. Rend True si la ligne est écrite, False sinon (jamais lève)."""
    try:
        row = build_line(uid, token, zone_id, symbol, decision, plan, orig, result)
        line = json.dumps(row, ensure_ascii=False, separators=(",", ":"))
        target = path()
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        with open(target, "a", encoding="utf-8", newline="\n") as f:
            f.write(line + "\n")
            f.flush()          # le cerveau lit à l'octet : la ligne doit être complète tout de suite
        return True
    except Exception as exc:    # noqa: BLE001 — une trace perdue ne casse JAMAIS l'interaction
        log.warning("décision humaine non tracée (%s): %s", type(exc).__name__, exc)
        return False
