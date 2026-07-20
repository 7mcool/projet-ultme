"""Registre des signaux d'étude — LECTURE SEULE côté bot.

Le CERVEAU écrit `SIGNALS_INDEX.json` dans le répertoire pont (Common/Files de MT5) à chaque
cycle, de façon atomique (.tmp + os.replace). Le bot ne fait que le LIRE : il n'a aucun droit
d'écriture dans cette zone, et un fichier absent / à moitié écrit / cassé ne doit JAMAIS casser
une interaction (on rend simplement « signal inconnu »).

Contrat partagé (identique des deux côtés) :
  {"updated": 1784530000,
   "signals": {"<token>": {"zone_id": "ETHUSDm:H4:FVG:demand:1791.86:1790.98",
                           "symbol": "ETHUSDm", "dir": "long", "side": "BUY",
                           "entry": 1790.98, "sl": 1775.67, "tp": 1806.29,
                           "tf": "H4", "kind": "FVG", "stars": 2, "score100": 44,
                           "created_ts": 1784491212, "auto": true}}}
  token = sha1(zone_id).hexdigest()[:10]  (MÊME formule côté cerveau et côté bot)
  "auto" = true si le setup part AUSSI dans le feed POI (donc exécuté par l'EA).

Honnêteté : le registre est une PHOTO. Un signal peut avoir disparu (fenêtre 48 h côté cerveau)
ou son prix être déjà passé — l'EA reste le seul juge de la faisabilité de l'ordre.
"""
from __future__ import annotations

import hashlib
import json
import os

from .config import settings

FILENAME = "SIGNALS_INDEX.json"

# Champs qui doivent être des prix exploitables pour proposer une prise manuelle.
_PRICE_FIELDS = ("entry", "sl", "tp")


def token_of(zone_id: str) -> str:
    """token = sha1(zone_id)[:10] — la formule EXACTE du cerveau (ne jamais la changer seul)."""
    return hashlib.sha1((zone_id or "").encode("utf-8")).hexdigest()[:10]


def _path() -> str:
    return os.path.join(settings.mt5_files_dir, FILENAME)


def _num(value) -> float | None:
    try:
        out = float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return None
    return out if out == out else None          # NaN écarté


def load() -> dict:
    """Tout le registre `{token: signal}`. Absent / JSON cassé / structure inattendue → {}."""
    try:
        with open(_path(), "r", encoding="utf-8", errors="ignore") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    signals = raw.get("signals")
    if not isinstance(signals, dict):
        return {}
    return {k: v for k, v in signals.items() if isinstance(k, str) and isinstance(v, dict)}


def updated_ts() -> int:
    """Horodatage de la dernière écriture du cerveau (0 si inconnu) — pour dire la fraîcheur."""
    try:
        with open(_path(), "r", encoding="utf-8", errors="ignore") as f:
            raw = json.load(f)
        return int(raw.get("updated") or 0)
    except (OSError, ValueError, TypeError):
        return 0


def get_signal(token: str) -> dict | None:
    """Le plan complet d'un signal, ou None si le registre ne le connaît (plus) pas.

    Le dict rendu est NORMALISÉ : prix en float, `side` en BUY/SELL, `symbol` non vide.
    Un enregistrement incomplet vaut « inconnu » : mieux vaut refuser que poser un ordre bancal.
    """
    if not token or not isinstance(token, str):
        return None
    raw = load().get(token)
    if not isinstance(raw, dict):
        return None
    sig = dict(raw)
    symbol = str(sig.get("symbol") or "").strip()
    if not symbol or any(c in symbol for c in ";|\n\r:"):
        return None
    sig["symbol"] = symbol
    side = str(sig.get("side") or "").strip().upper()
    if side not in ("BUY", "SELL"):
        # Repli sur le sens « long/short » si le cerveau n'a pas rempli `side`.
        side = "BUY" if str(sig.get("dir") or "").lower().startswith("l") else "SELL"
    sig["side"] = side
    for field in _PRICE_FIELDS:
        value = _num(sig.get(field))
        if field == "tp":
            sig["tp"] = value if (value or 0) > 0 else 0.0   # tp absent/0 = TP 1R de l'EA
        elif value is None or value <= 0:
            return None
        else:
            sig[field] = value
    sig["token"] = token
    sig["zone_id"] = str(sig.get("zone_id") or "")
    sig["auto"] = bool(sig.get("auto"))
    return sig
