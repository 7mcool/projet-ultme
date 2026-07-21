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
# 30 s d'attente bot > 25 s de péremption EA : après notre TIMEOUT, la commande NE PEUT
# PLUS s'exécuter côté EA même si le terminal était gelé (fenêtres alignées, fix revue).
RESULT_TIMEOUT_S = 30.0
ACTIONS = {"OPEN", "LIMIT", "CLOSE", "MODIFY", "CANCEL", "SET"}

# Interrupteurs pilotables par l'action SET (liste blanche STRICTE, re-validée côté EA).
# NB : couper TG_CMD_ON via le pont désactive le pont lui-même — la réactivation ne peut
# alors se faire que côté serveur (choix assumé, l'UI prévient).
# SESSION_RESUME (21/07) : reprendre la séance arrêtée après 3 pertes consécutives.
SET_TARGETS = {"ZONE_LIVE", "LEGACY_OFF", "TG_CMD_ON", "CLOSE_ALL", "SESSION_RESUME"}

_submit_lock = asyncio.Lock()   # une seule soumission à la fois (anti double-tap, fix revue)


class BridgeError(Exception):
    """Erreur du pont, message montrable à l'utilisateur."""


def _path(name: str) -> str:
    """Fichiers LUS (ON/RES/POS…) : volume :ro."""
    return os.path.join(settings.mt5_files_dir, name)


def _cmd_path() -> str:
    """Seul fichier ÉCRIT par le bot : la commande, dans le sous-dossier rw dédié."""
    return os.path.join(settings.mt5_cmd_dir, "TG_CMD.txt")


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
    if action == "LIMIT":
        # p1=dir, p2=risk, p3="sl:entry:tp" — prise manuelle du plan EXACT d'un signal.
        # COMPATIBILITÉ : l'ancienne forme à deux champs "sl:entry" reste acceptée (des
        # messages Telegram plus anciens portent encore ce format) ; TP absent ou ≤ 0 =
        # l'EA garde son TP 1R fixe (la règle mesurée), il ne devine rien.
        if p1.upper() not in ("BUY", "SELL"):
            raise BridgeError("sens invalide (BUY/SELL)")
        fields = p3.split(":")
        if len(fields) not in (2, 3):
            raise BridgeError("plan illisible (attendu sl:entry ou sl:entry:tp)")
        try:
            risk = float(p2)
            slp, entry = float(fields[0]), float(fields[1])
            tp = float(fields[2]) if len(fields) == 3 and fields[2].strip() else 0.0
        except ValueError:
            raise BridgeError("risque, SL, entrée ou TP non numérique")
        if not (0 < risk <= MAX_RISK_PCT):
            raise BridgeError(f"risque hors limite (0 < r ≤ {MAX_RISK_PCT}%)")
        if slp <= 0 or entry <= 0:
            raise BridgeError("SL et entrée obligatoires")
        if (p1.upper() == "BUY" and slp >= entry) or (p1.upper() == "SELL" and slp <= entry):
            raise BridgeError("SL du mauvais côté de l'entrée")
        if tp > 0 and ((p1.upper() == "BUY" and tp <= entry)
                       or (p1.upper() == "SELL" and tp >= entry)):
            raise BridgeError("TP du mauvais côté de l'entrée")
        p1 = p1.upper()
    if action == "SET":
        # symbol = nom de l'interrupteur cible ; p1 = "0"/"1".
        if symbol not in SET_TARGETS:
            raise BridgeError("interrupteur hors liste blanche")
        if p1 not in ("0", "1"):
            raise BridgeError("valeur invalide (0 ou 1)")
    cmd_id = uuid.uuid4().hex[:12]
    payload = f"v1;{cmd_id};{int(time.time())};{user_id};{action};{symbol};{p1};{p2};{p3}"
    return cmd_id, payload + ";" + sign(payload)


async def submit(user_id: int, action: str, symbol: str,
                 p1: str = "", p2: str = "", p3: str = "") -> tuple[str, str]:
    """Écrit la commande et attend le verdict de l'EA. Retourne (statut, détail)."""
    if not enabled():
        raise BridgeError(
            "Le pont de commande est désactivé (TG_CMD_ON.txt ≠ 1 ou secret manquant).")
    async with _submit_lock:                      # sérialise : jamais deux commandes en vol
        cmd_path = _cmd_path()
        try:
            if os.path.exists(cmd_path) and time.time() - os.path.getmtime(cmd_path) < 30:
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
            try:
                os.remove(tmp)                    # jamais de .tmp signé orphelin (fix revue)
            except OSError:
                pass
            raise BridgeError(f"Écriture du pont impossible ({type(exc).__name__}). "
                              "Le montage tg_bridge est-il présent ?")
        return await _wait_result(cmd_id)


def _withdraw_command(cmd_id: str) -> bool:
    """Retire NOTRE commande si l'EA ne l'a pas consommée (best-effort, fix revue :
    plus aucune exécution tardive possible après un TIMEOUT annoncé)."""
    cmd_path = _cmd_path()
    try:
        with open(cmd_path, "r", encoding="ascii", errors="ignore") as f:
            if f";{cmd_id};" not in f.read():
                return False
        os.remove(cmd_path)
        return True
    except OSError:
        return False


async def _wait_result(cmd_id: str) -> tuple[str, str]:
    deadline = time.monotonic() + RESULT_TIMEOUT_S
    res_path = _path("TG_CMD_RES.txt")
    while time.monotonic() < deadline:
        try:
            # Lecture de la FIN du fichier seulement (fix revue : pas de relecture intégrale
            # d'un fichier qui grossit, toutes les 0,5 s).
            with open(res_path, "rb") as f:
                f.seek(0, os.SEEK_END)
                f.seek(max(0, f.tell() - 8192))
                tail = f.read().decode("utf-8", errors="ignore")
            for raw in tail.splitlines()[::-1]:
                parts = raw.split(";", 2)
                if len(parts) >= 2 and parts[0] == cmd_id:
                    return parts[1], (parts[2] if len(parts) > 2 else "")
        except OSError:
            pass
        await asyncio.sleep(0.5)
    if _withdraw_command(cmd_id):
        return "RETIRÉE", ("l'EA n'a pas répondu (terminal occupé ?) — la commande a été "
                           "RETIRÉE avant exécution, rien ne partira. Vérifie /trading et relance.")
    return "TIMEOUT", ("l'EA n'a pas répondu dans les temps et la commande est déjà consommée "
                       "ou périmée (25 s côté EA) — vérifie l'état réel dans /trading avant "
                       "toute nouvelle action.")


def read_positions() -> dict:
    """Photo TG_POS.txt exportée par l'EA : positions et ordres RÉELS avec tickets."""
    out = {"ts": None, "positions": [], "pendings": [], "totals": None}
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
                    "origin": p[9] if len(p) > 9 else "?",   # AUTO / MANUEL / LEGACY
                    # Champs ajoutés le 20/07 côté EA (en FIN de ligne : les index ci-dessus ne bougent pas).
                    "opened": p[10] if len(p) > 10 else "",   # epoch d'ouverture → « depuis 3 h »
                    "comment": p[11] if len(p) > 11 else "",  # « ZL:… » = lien vers la zone/le signal
                })
            elif p[0] == "O" and len(p) >= 8:
                out["pendings"].append({
                    "ticket": p[1], "symbol": p[2], "type": p[3], "lot": p[4],
                    "price": p[5], "sl": p[6], "tp": p[7],
                    "origin": p[8] if len(p) > 8 else "?",    # AUTO / MANUEL / LEGACY (ajout 20/07)
                })
            elif p[0] == "A" and len(p) >= 4:
                # Totaux pris au MÊME instant que les positions (photo cohérente).
                out["totals"] = {"equity": p[1], "balance": p[2], "floating": p[3]}
        except (IndexError, ValueError):
            continue
    return out


def positions_fresh(data: dict, max_age_s: int = 120) -> bool:
    ts = data.get("ts")
    return ts is not None and (time.time() - ts) <= max_age_s
