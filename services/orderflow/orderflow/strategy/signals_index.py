"""Registre des signaux d'étude — le PONT entre le cerveau et le bot Telegram.

POURQUOI : le clavier d'un signal ne peut pas transporter le plan complet (Telegram plafonne un
callback à 64 octets). On ne transporte donc qu'un TOKEN court, et le plan exact vit dans un fichier
que le bot lit en LECTURE SEULE : SIGNALS_INDEX.json, écrit ici de façon ATOMIQUE (.tmp + os.replace)
pour qu'un lecteur ne tombe jamais sur un fichier à moitié écrit.

Contrat (respecté à la lettre des deux côtés) :
  {"updated": <epoch s>, "signals": {"<token>": {zone_id, symbol, dir, side, entry, sl, tp, tf,
                                                 kind, stars, score100, created_ts, auto}}}
  token = sha1(zone_id).hexdigest()[:10]  ← MÊME formule côté bot, sinon les boutons ne résolvent rien.
  auto  = True si ce setup part AUSSI dans le feed POI (l'EA a donc un ordre sur cette zone).

Le cerveau réécrit tout le fichier à chaque cycle : signaux actifs + ceux vus depuis moins de 48 h
(fenêtre de purge) — un bouton cliqué le lendemain doit encore retrouver son plan.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import time

log = logging.getLogger("orderflow.strategy.signals_index")

INDEX_NAME = "SIGNALS_INDEX.json"
MAX_AGE_S = 48 * 3600          # au-delà, le plan n'a plus de sens : la zone est morte depuis longtemps


def build_token(zone_id: str) -> str:
    """Identifiant COURT et stable d'une zone (10 hex) — tient dans les 64 octets du callback Telegram."""
    return hashlib.sha1(str(zone_id).encode("utf-8")).hexdigest()[:10]


def entry_from_setup(s, auto: bool = False, created_ts: int | None = None) -> tuple[str, dict]:
    """(token, entrée du registre) pour un Setup. `auto` : le setup part aussi dans le feed POI."""
    meta = getattr(s, "meta", None) or {}
    now = int(created_ts if created_ts is not None else time.time())
    return build_token(s.zone_id), {
        "zone_id": s.zone_id,
        "symbol": s.symbol,
        "dir": s.direction,
        "side": "BUY" if s.direction == "long" else "SELL",
        "entry": s.entry,
        "sl": s.sl,
        "tp": s.tp,
        "tf": s.tf,
        "kind": s.kind,
        "stars": int(meta.get("stars", 0) or 0),
        "score100": int(meta.get("score100", 0) or 0),
        # LOT 4 (contrat L1/L2) : le plan porte son SCÉNARIO et son type d'ordre. Sans cela, un
        # « prendre ce plan » sur un plan B (cassure) partirait en ordre LIMITE, du mauvais côté
        # du marché. Champs additifs : un lecteur qui les ignore retrouve l'ancien comportement.
        "scenario": str(meta.get("scenario") or ("B" if str(s.zone_id).endswith(":B") else "A")),
        "order_kind": str(meta.get("order_kind") or "limit"),
        "trigger": float(meta.get("trigger") or 0.0),
        "created_ts": now,
        "auto": bool(auto),
    }


def purge(entries: dict, now_ts: float | None = None, max_age_s: int = MAX_AGE_S) -> dict:
    """Retire les entrées vues il y a plus de `max_age_s` (48 h par défaut). Une entrée sans
    `created_ts` lisible est gardée : mieux vaut un plan de trop qu'un bouton mort."""
    now = float(now_ts if now_ts is not None else time.time())
    out: dict = {}
    for token, e in (entries or {}).items():
        try:
            age = now - float((e or {}).get("created_ts"))
        except (TypeError, ValueError):
            out[token] = e
            continue
        if age <= max_age_s:
            out[token] = e
    return out


def write_index(bridge_dir: str, entries: dict) -> None:
    """Écrit SIGNALS_INDEX.json de façon ATOMIQUE. Jamais fatal : un pont indisponible ne doit pas
    tuer la boucle du cerveau (le bot dira simplement « plan introuvable »)."""
    if not bridge_dir:
        return
    path = os.path.join(bridge_dir, INDEX_NAME)
    payload = {"updated": int(time.time()), "signals": entries or {}}
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        os.replace(tmp, path)
    except (OSError, TypeError, ValueError) as e:
        log.warning("registre des signaux non ecrit (%s): %s", path, type(e).__name__)


def load_index(bridge_dir: str) -> dict:
    """Relit le registre (au démarrage) → les boutons envoyés avant un redémarrage restent cliquables."""
    try:
        with open(os.path.join(bridge_dir, INDEX_NAME), "r", encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return {}
    sig = (raw or {}).get("signals")
    return dict(sig) if isinstance(sig, dict) else {}
