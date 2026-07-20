"""AUDIT DES STOPS TOUCHÉS — l'outil que les cours recommandent après une série de pertes.

Question posée par les cours : « quand mon stop est pris, est-ce que le prix repartait ensuite dans
mon sens (stop trop serré = BRUIT) ou est-ce que le scénario était réellement mort (VRAIE
INVALIDATION) ? » — et la réponse dicte l'action : « pour resserrer, AFFINER LA ZONE, pas rapprocher
le stop », « les stops serrés sortent des trades qui repartaient ».

Ce module ne fabrique AUCUN chiffre : il classe des mesures déjà produites par les résolveurs
(`omni_setups_resolve.resolve_on_bars`, colonnes mfe_r/mae_r/post_sl_mfe_r de `omni_setups`).
- post_sl_mfe_r = meilleur gain atteint APRÈS que le stop ait été touché, exprimé en R du plan.
- Sans cette mesure (résolution ancienne, résolveur M1 externe), le verdict est « inconnu ».
  Un inconnu reste un inconnu : on ne le range ni en bruit ni en invalidation.

Fonctions PURES (aucun I/O sauf `write_audit`, qui publie un JSON pour la vue Modules du bot).
"""
from __future__ import annotations

import json
import logging
import os
import time

log = logging.getLogger("orderflow.strategy.sl_audit")

AUDIT_NAME = "SL_AUDIT.json"

# Statuts de résolution qui correspondent à un STOP réellement touché.
STOP_STATUSES = ("SL_HIT", "BOTH_HIT_SAME_BAR")

# Seuil de classement : le prix a-t-il, après le stop, atteint ce que le plan visait (1R) ?
# C'est le seuil le plus HONNÊTE disponible — il ne suppose aucune gestion alternative, il dit
# seulement « le trade coupé serait allé au bout ». Modifiable, jamais deviné.
NOISE_TARGET_R = 1.0

BRUIT = "bruit"
INVALIDATION = "invalidation"
INCONNU = "inconnu"
HORS_SUJET = "hors_sujet"


def classify_stop(status: str | None, post_sl_mfe_r: float | None,
                  target_r: float = NOISE_TARGET_R) -> str:
    """Classe UN stop touché à partir du meilleur gain atteint APRÈS le stop (en R).

    - « bruit »        : après le stop, le prix a atteint l'objectif du plan (≥ target_r) →
                         le scénario tenait, c'est le stop qui était dans le bruit ;
    - « invalidation » : il ne l'a pas atteint → l'idée elle-même était morte ;
    - « inconnu »      : la mesure post-stop n'existe pas (on ne devine pas) ;
    - « hors_sujet »   : la ligne n'est pas un stop touché.
    """
    if str(status or "") not in STOP_STATUSES:
        return HORS_SUJET
    if post_sl_mfe_r is None:
        return INCONNU
    try:
        value = float(post_sl_mfe_r)
    except (TypeError, ValueError):
        return INCONNU
    return BRUIT if value >= float(target_r) else INVALIDATION


def audit_counts(rows: list[dict], target_r: float = NOISE_TARGET_R) -> dict:
    """Comptage par verdict sur des lignes {status, post_sl_mfe_r}. PUR.

    `part_bruit` n'est calculée que sur les stops RÉELLEMENT classés (bruit + invalidation) et vaut
    None tant qu'il n'y en a aucun : une part sur zéro mesure serait un chiffre inventé.
    """
    counts = {BRUIT: 0, INVALIDATION: 0, INCONNU: 0}
    for r in rows or []:
        verdict = classify_stop((r or {}).get("status"), (r or {}).get("post_sl_mfe_r"), target_r)
        if verdict in counts:
            counts[verdict] += 1
    classes = counts[BRUIT] + counts[INVALIDATION]
    return {
        "n_stops": counts[BRUIT] + counts[INVALIDATION] + counts[INCONNU],
        "n_classes": classes,
        "bruit": counts[BRUIT],
        "invalidation": counts[INVALIDATION],
        "inconnu": counts[INCONNU],
        "part_bruit": (round(counts[BRUIT] / classes, 3) if classes else None),
        "seuil_r": float(target_r),
    }


def build_payload(rows: list[dict], days: int, now_ts: float | None = None,
                  target_r: float = NOISE_TARGET_R) -> dict:
    """Charge utile publiée pour la vue « Modules en mesure » du bot (lecture seule). PURE."""
    payload = audit_counts(rows, target_r)
    payload.update({"days": int(days),
                    "updated": int(now_ts if now_ts is not None else time.time())})
    return payload


def write_audit(bridge_dir: str, payload: dict) -> None:
    """Écrit SL_AUDIT.json de façon ATOMIQUE. Jamais fatal : un audit indisponible ne doit pas
    tuer la boucle du cerveau (le bot affichera simplement « audit des stops indisponible »)."""
    if not bridge_dir:
        return
    path = os.path.join(bridge_dir, AUDIT_NAME)
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        os.replace(tmp, path)
    except (OSError, TypeError, ValueError) as e:
        log.warning("audit des stops non ecrit (%s): %s", path, type(e).__name__)


def load_audit(bridge_dir: str) -> dict:
    """Relecture (diagnostic/tests). {} si absent ou illisible."""
    try:
        with open(os.path.join(bridge_dir, AUDIT_NAME), "r", encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return {}
    return raw if isinstance(raw, dict) else {}
