"""Pont de commande Telegram → EA (MANUEL uniquement, démo).

Le moteur automatique n'est PAS concerné : il continue d'exécuter seul ses setups.
Ce pont ne sert que les actions manuelles demandées depuis Telegram (prendre une
position sur un signal à étudier, fermer, modifier, annuler) — avec :
  - signature SHA-256 (secret partagé bot↔EA) sur chaque commande,
  - horodatage (l'EA rejette une commande de plus de deux minutes),
  - identifiant unique (l'EA ne rejoue jamais deux fois la même commande),
  - verrou DÉMO dur côté EA (refus si le compte n'est pas un démo),
  - plafonds de risque des deux côtés.

Fichiers (Common/Files MT5, monté dans ce conteneur) :
  TG_CMD.txt        commande en attente (une seule à la fois)
  TG_CMD_RES.txt    résultats (append par l'EA : id;statut;détail)
  TG_CMD_ON.txt     interrupteur maître ("1" = pont actif)
  TG_POS.txt        photo des positions/ordres réels (export EA, ~15 s)
"""
from __future__ import annotations

import asyncio
import hashlib
import os
import time
import uuid

from .config import settings

MAX_RISK_PCT = 1.0          # plafond dur côté bot (l'EA re-vérifie de son côté)
RESULT_TIMEOUT_S = 25.0
ACTIONS = {"OPEN", "CLOSE", "MODIFY", "CANCEL"}


class BridgeError(Exception):
    """Erreur du pont, message montrable à l'utilisateur."""


def _dir() -> str:
    return settings.mt5_files_dir


def _path(name: str) -> str:
    return os.path.join(_dir(), name)


def enabled() -> bool:
    """Pont actif ? Il faut le secret (env) ET l'interrupteur fichier à 1."""
    if not settings.tg_cmd_secret:
        return False
    try:
        with open(_path("TG_CMD_ON.txt"), "r", encoding="utf-8", errors="ignore") as f:
            return f.read().strip().split("|", 1)[0] == "1"
    except OSError:
        return False


def sign(payload: str) -> str:
    return hashlib.sha256((settings.tg_cmd_secret + ";" + payload).encode("utf-8")).hexdigest()


def build_command(user_id: int, action: str, symbol: str,
                  p1: str = "", p2: str = "", p3: str = "") -> tuple[str, str]:
    """(id, ligne signée). Validation stricte côté bot AVANT signature."""
    action = action.upper()
    if action not in ACTIONS:
        raise BridgeError("action inconnue")
    if not symbol or any(c in symbol for c in ";|\n\r"):
        raise BridgeError("symbole invalide")
    if action == "OPEN":
        # p1=dir, p2=risk_pct, p3=sl ; le SL est OBLIGATOIRE (pas de trade sans stop).
        if p1.upper() not in ("BUY", "SELL"):
            raise BridgeError("sens invalide (BUY/SELL)")
        try:
            risk = float(p2)
            slp = float(p3)
        except ValueError:
            raise BridgeError("risque ou SL non numérique")
        if not (0 < risk <= MAX_RISK_PCT):
            raise BridgeError(f"risque hors limite (0 < r ≤ {MAX_RISK_PCT}%)")
        if slp <= 0:
            raise BridgeError("SL obligatoire et positif")
        p1 = p1.upper()
    cmd_id = uuid.uuid4().hex[:12]
    payload = f"v1;{cmd_id};{int(time.time())};{user_id};{action};{symbol};{p1};{p2};{p3}"
    return cmd_id, payload + ";" + sign(payload)


async def submit(user_id: int, action: str, symbol: str,
                 p1: str = "", p2: str = "", p3: str = "") -> tuple[str, str]:
    """Écrit la commande et attend le verdict de l'EA. Retourne (statut, détail)."""
    if not enabled():
        raise BridgeError(
            "Le pont de commande est désactivé (TG_CMD_ON.txt ≠ 1 ou secret manquant).")
    cmd_path = _path("TG_CMD.txt")
    try:
        if os.path.exists(cmd_path) and time.time() - os.path.getmtime(cmd_path) < 60:
            raise BridgeError("Une commande est déjà en cours de traitement. Réessaie dans un instant.")
    except OSError:
        pass
    cmd_id, line = build_command(user_id, action, symbol, p1, p2, p3)
    tmp = cmd_path + ".tmp"
    try:
        with open(tmp, "w", encoding="ascii", newline="\n") as f:
            f.write(line + "\n")
        os.replace(tmp, cmd_path)
    except OSError as exc:
        raise BridgeError(f"Écriture du pont impossible ({type(exc).__name__}). "
                          "Le volume MT5 est-il monté en écriture ?")
    return await _wait_result(cmd_id)


async def _wait_result(cmd_id: str) -> tuple[str, str]:
    deadline = time.monotonic() + RESULT_TIMEOUT_S
    res_path = _path("TG_CMD_RES.txt")
    while time.monotonic() < deadline:
        try:
            with open(res_path, "r", encoding="utf-8", errors="ignore") as f:
                for raw in f.read().splitlines()[::-1]:
                    parts = raw.split(";", 2)
                    if len(parts) >= 2 and parts[0] == cmd_id:
                        return parts[1], (parts[2] if len(parts) > 2 else "")
        except OSError:
            pass
        await asyncio.sleep(0.5)
    return "TIMEOUT", ("l'EA n'a pas répondu à temps — vérifie que le terminal tourne "
                       "et que le pont est activé ; la commande NE sera PAS rejouée (péremption).")


def read_positions() -> dict:
    """Photo TG_POS.txt exportée par l'EA : positions et ordres RÉELS avec tickets."""
    out = {"ts": None, "positions": [], "pendings": []}
    try:
        with open(_path("TG_POS.txt"), "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read()
    except OSError:
        return out
    for line in txt.splitlines():
        p = line.strip().split(";")
        try:
            if p[0] == "T" and len(p) >= 2:
                out["ts"] = int(float(p[1]))
            elif p[0] == "P" and len(p) >= 9:
                out["positions"].append({
                    "ticket": p[1], "symbol": p[2], "dir": p[3], "lot": p[4],
                    "entry": p[5], "sl": p[6], "tp": p[7], "profit": p[8],
                })
            elif p[0] == "O" and len(p) >= 8:
                out["pendings"].append({
                    "ticket": p[1], "symbol": p[2], "type": p[3], "lot": p[4],
                    "price": p[5], "sl": p[6], "tp": p[7],
                })
        except (IndexError, ValueError):
            continue
    return out


def positions_fresh(data: dict, max_age_s: int = 120) -> bool:
    ts = data.get("ts")
    return ts is not None and (time.time() - ts) <= max_age_s
