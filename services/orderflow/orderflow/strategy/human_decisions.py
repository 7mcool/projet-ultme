"""Ingestion des DÉCISIONS HUMAINES prises depuis Telegram (contrat tg_bridge/HUMAN_DECISIONS.jsonl).

POURQUOI : sans cette brique, ce que l'utilisateur décide à la main (prendre tel quel / modifier
SL-TP / ignorer) n'existe nulle part dans la mesure. On ne saurait donc jamais si sa main fait mieux
ou moins bien que le plan du cerveau — exactement le genre d'angle mort que la charte interdit.

Le BOT AJOUTE (append) une ligne JSON par décision ; le CERVEAU la lit en incrémental via un curseur
d'OCTETS persisté (human_cursor.json, même patron que les autres curseurs du runner) et n'efface
JAMAIS le fichier (il appartient au bot). Une décision "MODIFIED" devient AUSSI une variante
mesurable du setup (variant_results->plans->human_modified), avec le mécanisme shadow existant.

Tout est fail-safe : fichier absent, ligne tronquée ou JSON cassé = warning + on continue. Cette
ingestion ne doit JAMAIS casser la boucle live.
"""
from __future__ import annotations

import json
import logging
import os

from . import shadow as shadow_mod

log = logging.getLogger("orderflow.strategy.human_decisions")

BRIDGE_SUBDIR = "tg_bridge"
DECISIONS_NAME = "HUMAN_DECISIONS.jsonl"
CURSOR_NAME = "human_cursor.json"
VARIANT_NAME = "human_modified"          # clé de la variante mesurable (contrat de mesure)
VALID_DECISIONS = ("TAKEN", "MODIFIED", "IGNORED")


def decisions_path(bridge_dir: str) -> str:
    return os.path.join(bridge_dir, BRIDGE_SUBDIR, DECISIONS_NAME)


def cursor_path(bridge_dir: str) -> str:
    return os.path.join(bridge_dir, BRIDGE_SUBDIR, CURSOR_NAME)


def _load_int(path: str, default: int) -> int:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return int(json.load(f))
    except (OSError, ValueError, TypeError):
        return default


def _save_int(path: str, n: int) -> None:
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(int(n), f)
        os.replace(tmp, path)
    except OSError as e:
        log.warning("curseur decisions humaines non persiste: %s", type(e).__name__)


def read_new(bridge_dir: str, offset: int) -> tuple[int, list[dict]]:
    """Lit les nouvelles lignes depuis l'octet `offset`. Retourne (nouvel_offset, décisions valides).

    - fichier absent → (offset, []) : le bot n'a peut-être jamais rien écrit, ce n'est pas une erreur ;
    - fichier plus court que le curseur (rotation/troncature) → on repart de 0 plutôt que de perdre tout ;
    - dernière ligne SANS '\\n' → non consommée (le bot est peut-être en train de l'écrire) ;
    - ligne illisible → warning et on passe à la suivante, le curseur avance quand même.
    """
    path = decisions_path(bridge_dir)
    try:
        size = os.path.getsize(path)
    except OSError:
        return offset, []
    if offset > size:
        log.warning("HUMAN_DECISIONS tronque/rotate (curseur=%d, taille=%d) : reprise au debut.", offset, size)
        offset = 0
    try:
        with open(path, "rb") as f:
            f.seek(offset)
            raw = f.read()
    except OSError as e:
        log.warning("lecture HUMAN_DECISIONS impossible: %s", type(e).__name__)
        return offset, []
    if not raw:
        return offset, []
    consumed = raw.rsplit(b"\n", 1)[0] + b"\n" if b"\n" in raw else b""
    if not consumed:
        return offset, []                       # une seule ligne incomplète : on attend le tour suivant
    out: list[dict] = []
    pos = offset
    for raw_line in consumed.split(b"\n")[:-1]:
        pos += len(raw_line) + 1                # octets de la ligne + son '\n'
        d = parse_line(raw_line.decode("utf-8", errors="replace"))
        if d is not None:
            # "_fin" = offset de FIN de cette ligne dans le fichier : permet à ingest() de ne
            # consommer que jusqu'à la dernière décision réellement persistée (panne DB → relue).
            d["_fin"] = pos
            out.append(d)
    return offset + len(consumed), out


def parse_line(line: str) -> dict | None:
    """Valide UNE ligne du journal. None (+ warning) si elle est inutilisable — jamais d'exception."""
    line = (line or "").strip()
    if not line:
        return None
    try:
        d = json.loads(line)
    except ValueError:
        log.warning("decision humaine ILLISIBLE ignoree: %r", line[:160])
        return None
    if not isinstance(d, dict):
        log.warning("decision humaine de type inattendu ignoree: %r", line[:160])
        return None
    decision = str(d.get("decision") or "").upper()
    if decision not in VALID_DECISIONS:
        log.warning("decision humaine inconnue ignoree (%r)", decision)
        return None
    if not d.get("token") and not d.get("zone_id"):
        log.warning("decision humaine sans token ni zone_id ignoree")
        return None
    d["decision"] = decision
    return d


def modified_variant(d: dict) -> dict | None:
    """Variante mesurable d'une décision MODIFIED, à la FORME EXACTE des contrefactuels shadow
    (réutilise shadow.plan_from_levels). None si le plan humain est inexploitable."""
    plan = d.get("plan") or {}
    try:
        entry = float(plan["entry"])
        sl = float(plan["sl"])
        tp = float(plan["tp"])
    except (KeyError, TypeError, ValueError):
        log.warning("decision MODIFIED sans plan chiffre (token=%s) : pas de variante", d.get("token"))
        return None
    if entry == sl:
        log.warning("decision MODIFIED a risque nul (entry=sl) : pas de variante")
        return None
    v = shadow_mod.plan_from_levels(entry, sl, tp)
    v.update({
        "origin": "HUMAN",                      # lu tel quel par la vue v_omni_variant_results
        "direction": "long" if entry > sl else "short",
        "status": "PENDING_FILL",
        "final": False,
        "risk_pct": plan.get("risk"),
        "decided_ts": d.get("ts"),
        "uid": d.get("uid"),
    })
    return v


async def ingest(storage, bridge_dir: str) -> int:
    """Ingère les décisions non encore lues. Retourne le nombre de décisions traitées.
    N'échoue jamais bruyamment : toute erreur est journalisée et la boucle continue."""
    if not bridge_dir:
        return 0
    if getattr(storage, "pool", None) is None:
        # Postgres indisponible : on NE consomme PAS le journal. Une décision humaine est une donnée
        # de mesure rare — mieux vaut la relire plus tard que la perdre en avançant le curseur à vide.
        return 0
    cpath = cursor_path(bridge_dir)
    offset = _load_int(cpath, 0)
    try:
        new_offset, decisions = read_new(bridge_dir, offset)
    except Exception as e:  # noqa: BLE001 — l'ingestion ne doit jamais tuer la boucle
        log.warning("lecture decisions humaines: %s", type(e).__name__)
        return 0
    done = 0
    sauf = offset               # dernier octet SÛR : toutes les décisions avant lui sont persistées
    echec = False
    for d in decisions:
        fin = d.pop("_fin", None)
        try:
            await storage.insert_human_decision(d)
            if d["decision"] == "MODIFIED" and d.get("zone_id"):
                v = modified_variant(d)
                if v is not None:
                    await storage.add_setup_variant(d["zone_id"], VARIANT_NAME, v)
            done += 1
            if fin is not None:
                sauf = fin
            log.info("decision humaine %s %s zone=%s", d["decision"], d.get("symbol"), d.get("zone_id"))
        except Exception as e:  # noqa: BLE001
            # CORRIGÉ 21/07 : on avançait le curseur même sur échec — une panne Postgres
            # TRANSITOIRE perdait la décision POUR TOUJOURS (l'insert n'est pas idempotent, on ne
            # peut pas rejouer à l'aveugle). Désormais : on s'arrête au premier échec, le curseur
            # ne dépasse pas la dernière décision persistée, la fautive sera RELUE au cycle suivant.
            log.warning("decision humaine non persistee (%s): %s — sera relue au prochain cycle",
                        d.get("token"), type(e).__name__)
            echec = True
            break
    if not echec:
        sauf = new_offset       # tout est passé : consomme aussi les lignes invalides de fin
    if sauf != offset:
        _save_int(cpath, sauf)  # curseur avancé APRÈS persistance réelle (pas de perte silencieuse)
    return done
