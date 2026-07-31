"""État des SOURCES externes — le PONT de transparence entre le cerveau et le bot Telegram.

POURQUOI : quand un signal arrive sans contexte TC, sans macro ou sur des bougies périmées, l'utilisateur
n'a aujourd'hui aucun moyen de savoir SI la brique manquait ou SI elle était simplement neutre. Le cerveau
publie donc, à chaque cycle, un état lisible de toutes ses sources — écrit de façon ATOMIQUE (.tmp +
os.replace) dans le bridge, lu en LECTURE SEULE par le bot (contrat K1).

Contrat (respecté à la lettre des deux côtés) :
  {"updated": <epoch s>,
   "sources": {"tc"|"tv"|"dxy": {status, age_h, detail},
               "macro"|"news"|"ia": {status, age_h, value}},
   "symbols": {"<SYMBOLE>": {"tc","tv","bars_d1","bars_h4","bars_h1","bars_m15"}}}
  status public : OK, STALE, MISSING, N/A ou WAITING. Les deux derniers distinguent
  une source non couverte et une bougie qui attend une nouvelle cotation.
  age_h = âge en heures (float, 2 décimales) ou None si inconnu.

Ancrage honnête : ce fichier ne dit RIEN de la valeur prédictive d'une source ; il dit seulement si la
donnée est là et fraîche. Une source « OK » reste une source dont l'apport est en mesure.
"""
from __future__ import annotations

import json
import logging
import os
import time

log = logging.getLogger("orderflow.strategy.sources_index")

INDEX_NAME = "SOURCES_STATUS.json"

# Clé publique (contrat) → clé interne telle que produite par synergy.read_synergy().
_SOURCE_KEYS = {"tc": "tc", "tv": "tv", "macro": "macro_risk", "news": "news",
                "dxy": "dxy", "ia": "ai_risk"}
# Sources décrites par un DÉTAIL (couverture) plutôt que par une valeur numérique.
_DETAIL_SOURCES = ("tc", "tv", "dxy")


def normalize_status(raw) -> str:
    """Statut interne fin vers statut public.

    Tout ce qui n'est ni OK ni périmé est déclaré MISSING : une valeur INVALIDE, un détail TC qui ne
    correspond pas au biais publié ou un fichier illisible sont, du point de vue de la décision,
    exactement la même chose qu'une donnée absente. On ne maquille pas une donnée cassée en « OK ».
    """
    s = str(raw or "").upper()
    if s == "OK":
        return "OK"
    if s in {"N/A", "NA", "NO_COVERAGE", "NOT_APPLICABLE"}:
        return "N/A"
    if s in {"WAITING", "PAUSED", "MARKET_CLOSED"}:
        return "WAITING"
    if "STALE" in s:
        return "STALE"
    return "MISSING"


def normalize_bar_status(raw) -> str:
    """Une bougie ancienne attend une cotation; le moteur la garde STALE en interne."""
    status = normalize_status(raw)
    return "WAITING" if status == "STALE" else status


def _age(entry) -> float | None:
    try:
        return round(float((entry or {}).get("age_h")), 2)
    except (TypeError, ValueError):
        return None


def observe_symbol(synergy: dict | None, bar_health: dict | None) -> dict:
    """Ligne « symbols » du contrat : uniquement des statuts normalisés (pas d'âge, pas de valeur —
    le bot affiche une grille, pas un rapport)."""
    st = (synergy or {}).get("source_status") or {}
    bars = bar_health or {}
    out = {"tc": normalize_status((st.get("tc") or {}).get("status")),
           "tv": normalize_status((st.get("tv") or {}).get("status"))}
    for tf in ("D1", "H4", "H1", "M15"):
        out[f"bars_{tf.lower()}"] = normalize_bar_status(
            (bars.get(tf) or {}).get("status"))
    return out


def _aggregate(entries: list[dict], unit: str) -> dict:
    """Agrège la MÊME source vue depuis plusieurs symboles.

    OK dès qu'un symbole a la donnée fraîche (les fichiers macro/news/IA sont globaux ; TC/TV sont
    par clé et une clé manquante ne doit pas noircir tout le tableau). L'âge retenu est le PLUS
    RÉCENT connu — c'est celui qui décrit l'état réel du flux."""
    n = len(entries)
    norm = [(normalize_status(e.get("status")), e) for e in entries]
    ok = [e for s, e in norm if s == "OK"]
    stale = [e for s, e in norm if s == "STALE"]
    missing = [e for s, e in norm if s == "MISSING"]
    not_applicable = [e for s, e in norm if s == "N/A"]
    status = "OK" if ok else ("STALE" if stale else "MISSING")
    ages = [a for a in (_age(e) for _, e in norm) if a is not None]
    value = None
    for e in ok:
        if e.get("value") is not None:
            value = e["value"]
            break
    parts = [f"{len(ok)} fraîches"]
    if stale:
        parts.append(f"{len(stale)} anciennes")
    if missing:
        parts.append(f"{len(missing)} absentes")
    if not_applicable:
        parts.append(f"{len(not_applicable)} non couvertes")
    return {"status": status, "age_h": (min(ages) if ages else None),
            "detail": " / ".join(parts) + f" ({n} {unit})", "value": value}


def build_payload(observations: dict, dxy_detail: str = "", now_ts: float | None = None) -> dict:
    """observations = {symbole: {"synergy": <read_synergy()>, "bars": <{TF: file_status()}>}}.
    Fonction PURE (aucun I/O) → testable, et le runner n'a qu'à empiler ses observations."""
    sources: dict[str, dict] = {}
    per_symbol: dict[str, dict] = {}
    for symbol, obs in sorted((observations or {}).items()):
        syn = (obs or {}).get("synergy") or {}
        per_symbol[symbol] = observe_symbol(syn, (obs or {}).get("bars"))
    for pub, internal in _SOURCE_KEYS.items():
        entries = []
        for obs in (observations or {}).values():
            st = ((obs or {}).get("synergy") or {}).get("source_status") or {}
            e = st.get(internal)
            if isinstance(e, dict):
                entries.append(e)
        agg = _aggregate(entries, "clés" if pub in ("tc", "tv") else "symboles")
        if pub in _DETAIL_SOURCES:
            detail = agg["detail"]
            if pub == "dxy" and dxy_detail:
                detail = dxy_detail                     # composition réelle de l'indice reconstruit
            sources[pub] = {"status": agg["status"], "age_h": agg["age_h"], "detail": detail}
        else:
            sources[pub] = {"status": agg["status"], "age_h": agg["age_h"], "value": agg["value"]}
    return {"updated": int(now_ts if now_ts is not None else time.time()),
            "sources": sources, "symbols": per_symbol}


def write_status(bridge_dir: str, payload: dict) -> None:
    """Écrit SOURCES_STATUS.json de façon ATOMIQUE. Jamais fatal : un pont indisponible ne doit pas
    tuer la boucle du cerveau (le bot dira simplement « état des sources indisponible »)."""
    if not bridge_dir:
        return
    path = os.path.join(bridge_dir, INDEX_NAME)
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        os.replace(tmp, path)
    except (OSError, TypeError, ValueError) as e:
        log.warning("etat des sources non ecrit (%s): %s", path, type(e).__name__)


def load_status(bridge_dir: str) -> dict:
    """Relecture (diagnostic/tests). {} si absent ou illisible."""
    try:
        with open(os.path.join(bridge_dir, INDEX_NAME), "r", encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return {}
    return raw if isinstance(raw, dict) else {}
