"""VERDICTS DE MESURE PERSISTÉS — le chaînon qui manquait entre « mesurer » et « décider ».

POURQUOI ce module existe (constat honnête) : le juge `gate.py` produisait des verdicts corrects,
les journalisait, les envoyait sur Telegram… puis les OUBLIAIT. Rien n'était relu à l'armement :
une brique mesurée perdante continuait donc de piloter des ordres à perpétuité. La mesure ne
gouvernait pas — elle commentait.

Ce module ferme la boucle, exactement sur le patron de `signals_index.py` / `sources_index.py` :
  - le CERVEAU écrit GATE_VERDICTS.json dans le bridge, de façon ATOMIQUE (.tmp + os.replace) ;
  - le BOT le lit en LECTURE SEULE (contrat G1) ;
  - l'ARMEMENT le relit et retire du feed EA les briques rétrogradées.

Contrat G1 (respecté à la lettre des deux côtés) :
  {"updated": <epoch s>, "min_n": 30,
   "verdicts": {"FVG|A@intraday": {"brique","horizon","n","pf","exp","enabled","reason","restant"}}}
  clé = "<KIND>|<SCENARIO>@<horizon>"  (horizon = swing|day|intraday|longterm)
  enabled=false => brique RETROGRADÉE : elle ne pilote plus d'ordre, mais elle reste cartographiée,
                   persistée en base et COMPTÉE dans la mesure (doctrine shadow de la charte —
                   ce n'est pas une suppression).
  restant = trades manquants avant le verdict (0 dès que n >= min_n).

Ancrage honnête, deux règles non négociables :
  1. information MANQUANTE => TOUT RESTE ACTIF. Un fichier absent, illisible ou tronqué ne doit
     JAMAIS bloquer une brique : on ne retire rien sur une absence de preuve.
  2. les moteurs SHADOW purs (range / D1 / V1) ont leurs PROPRES paniers, jamais mélangés au
     moteur principal — sinon un moteur jamais exécuté maquillerait le verdict de celui qui trade.
"""
from __future__ import annotations

import json
import logging
import os
import time

log = logging.getLogger("orderflow.strategy.gate_state")

VERDICTS_NAME = "GATE_VERDICTS.json"
FLAG_NAME = "GATE_NOW.flag"        # écrit par le bot dans <bridge>/tg_bridge/ (contrat G2)
FLAG_SUBDIR = "tg_bridge"

# Tags des moteurs mesurés en SHADOW PURE : ils ne sont jamais armés, donc leurs issues ne doivent
# jamais entrer dans le panier du moteur principal (ni le sauver, ni le noircir).
SHADOW_ENGINE_TAGS = ("RANGE_SHADOW", "D1_ZONE_SHADOW", "V1_CHOCH_SHADOW", "H4_ONLY_SHADOW")
MAIN_ENGINE_TAGS = ("", "MAIN", "NORMAL", "DEFAULT")

_SCENARIO_FR = {"A": "repli", "B": "cassure"}


# ─────────────────────────────── clés & libellés (fonctions PURES) ───────────────────────────────

def normalize_scenario(scenario, zone_id: str = "") -> str:
    """« A » (repli, ordre limite) ou « B » (cassure confirmée, ordre stop) — contrat L2.
    Repli sur le suffixe du zone_id quand la colonne shadow n'a pas été renseignée (lignes anciennes)."""
    s = str(scenario or "").strip().upper()
    if s in ("A", "B"):
        return s
    return "B" if str(zone_id or "").endswith(":B") else "A"


def brick_id(kind, scenario, tag: str = "", zone_id: str = "", engine: str = "") -> str:
    """Identité de la BRIQUE mesurée : « FVG|A ». Un moteur shadow pur est PRÉFIXÉ par son tag
    (« RANGE_SHADOW:OB|A ») → panier distinct, jamais confondu avec le moteur principal."""
    k = str(kind or "?").strip().upper() or "?"
    sc = normalize_scenario(scenario, zone_id)
    t = str(tag or "").strip().upper()
    e = str(engine or "").strip().upper()
    if t in SHADOW_ENGINE_TAGS:
        prefix = f"{t}:"
    elif e not in MAIN_ENGINE_TAGS:
        prefix = f"{e}:"
    else:
        prefix = ""
    return f"{prefix}{k}|{sc}"


def verdict_key(brick: str, horizon: str = "") -> str:
    """Clé du contrat G1 : « FVG|A@intraday ». Sans horizon, la clé reste la brique nue."""
    return f"{brick}@{horizon}" if horizon else str(brick)


def brick_label(brick: str) -> str:
    """Libellé lisible d'une brique (« FVG repli », « RANGE_SHADOW OB cassure ») pour le bot et
    les messages Telegram. On ne traduit que ce qu'on connaît : le reste est rendu tel quel."""
    raw = str(brick or "")
    prefix = ""
    if ":" in raw:
        prefix, raw = raw.split(":", 1)
        prefix += " "
    if "|" in raw:
        kind, sc = raw.split("|", 1)
        return f"{prefix}{kind} {_SCENARIO_FR.get(sc.strip().upper(), sc)}".strip()
    return f"{prefix}{raw}".strip()


def _horizon_of(tf) -> str:
    """UT de cartographie → horizon du contrat. Import LOCAL : garde ce module sans dépendance
    de chargement vers le registre (il est lu par des outils légers, dont les tests)."""
    from .zone_registry import horizon_key
    return horizon_key(tf)


def group_by_brick(rows) -> dict[tuple[str, str], list[float]]:
    """Lignes résolues d'omni_setups → {(brique, horizon): [R, …]} — matière du juge (T2).

    Fonction PURE (aucun I/O) : le regroupement, qui est LA décision (« que compare-t-on ? »),
    est testable sans Postgres. Une ligne sans result_r lisible est ignorée plutôt que comptée 0 :
    un trade non mesuré n'est pas un trade à l'équilibre.
    """
    out: dict[tuple[str, str], list[float]] = {}
    for r in rows or []:
        try:
            r_val = float(r.get("result_r"))
        except (TypeError, ValueError, AttributeError):
            continue
        brick = brick_id(
            r.get("kind"), r.get("scenario"), r.get("tag"), r.get("zone_id"), r.get("engine"))
        out.setdefault((brick, _horizon_of(r.get("tf"))), []).append(r_val)
    return out


# ─────────────────────────────── persistance (contrat G1) ───────────────────────────────

def _finite(v):
    """PF infini (aucune perte encore encaissée) → None. On n'écrit pas `Infinity` : ce n'est pas
    du JSON valide pour un lecteur strict, et un « PF = ∞ » affiché serait une promesse fausse."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f == f and abs(f) != float("inf") else None


def build_payload(verdicts: dict, min_n: int = 30, now_ts: float | None = None) -> dict:
    """{clé: BrickVerdict} (sortie de gate.gate_map_by_horizon) → payload du contrat G1. PURE."""
    entries: dict[str, dict] = {}
    for key, v in (verdicts or {}).items():
        n = int(getattr(v, "n", 0) or 0)
        entries[str(key)] = {
            "brique": brick_label(getattr(v, "tag", "") or str(key).split("@", 1)[0]),
            "horizon": str(getattr(v, "horizon", "") or ""),
            "n": n,
            "pf": _finite(getattr(v, "pf", None)),
            "exp": _finite(getattr(v, "expectancy_r", None)),
            "enabled": bool(getattr(v, "enabled", True)),
            "reason": str(getattr(v, "reason", "")),
            "restant": max(0, int(min_n) - n),
        }
    return {"updated": int(now_ts if now_ts is not None else time.time()),
            "min_n": int(min_n), "verdicts": entries}


def write_verdicts(bridge_dir: str, verdicts: dict, min_n: int = 30,
                   now_ts: float | None = None) -> dict:
    """Écrit GATE_VERDICTS.json de façon ATOMIQUE. Jamais fatal : un pont indisponible ne doit pas
    tuer la boucle du cerveau — et, faute de fichier, l'armement laisse TOUT actif (règle 1)."""
    payload = build_payload(verdicts, min_n, now_ts)
    if not bridge_dir:
        return payload
    path = os.path.join(bridge_dir, VERDICTS_NAME)
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, allow_nan=False)
        os.replace(tmp, path)
    except (OSError, TypeError, ValueError) as e:
        log.warning("verdicts de mesure non ecrits (%s): %s", path, type(e).__name__)
    return payload


def load_verdicts(bridge_dir: str) -> dict:
    """Relit les verdicts. TOLÉRANT PAR CONSTRUCTION : fichier absent, JSON cassé, structure
    inattendue → {} , c'est-à-dire « aucune brique rétrogradée, tout reste actif ». On ne bloque
    jamais une brique sur une information manquante."""
    if not bridge_dir:
        return {}
    try:
        with open(os.path.join(bridge_dir, VERDICTS_NAME), "r", encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return {}
    return _verdict_map(raw)


def _verdict_map(raw) -> dict:
    """Accepte le payload complet OU la carte nue des verdicts (le bot peut passer l'un ou l'autre)."""
    if not isinstance(raw, dict):
        return {}
    inner = raw.get("verdicts")
    if isinstance(inner, dict):
        return {str(k): v for k, v in inner.items() if isinstance(v, dict)}
    return {str(k): v for k, v in raw.items() if isinstance(v, dict)}


# ─────────────────────────────── décision d'armement (fonction PURE) ───────────────────────────────

def brick_enabled(verdicts, kind, scenario, tf, *, engine: str = "",
                  require_proof: bool = False, min_n: int = 30) -> bool:
    """La brique de CE setup a-t-elle le droit de piloter un ordre ?

    Renvoie True dès que le verdict est absent ou illisible : le silence de la mesure ne retire
    rien (règle d'or de la charte). Seul un `enabled: false` explicite rétrograde la brique."""
    entry = (_verdict_map(verdicts) or {}).get(
        verdict_key(brick_id(kind, scenario, engine=engine), _horizon_of(tf)))
    if not isinstance(entry, dict):
        return not require_proof
    try:
        n = int(entry.get("n") or 0)
    except (TypeError, ValueError):
        n = 0
    if require_proof and n < max(1, int(min_n)):
        return False
    return bool(entry.get("enabled", True))


def brick_state(verdicts, kind, scenario, tf, *, engine: str = "") -> dict:
    """État complet de la brique (pour l'affichage) : {} si aucun verdict connu."""
    entry = (_verdict_map(verdicts) or {}).get(
        verdict_key(brick_id(kind, scenario, engine=engine), _horizon_of(tf)))
    return dict(entry) if isinstance(entry, dict) else {}


def brick_note(verdicts, kind, scenario, tf, min_n: int = 30, *, engine: str = "",
               require_proof: bool = False) -> str:
    """UNE ligne courte pour le message d'étude détaillé (T4) : où en est la mesure de cette brique.
    Rien à dire tant qu'aucun verdict n'existe → chaîne vide (pas de pavé, pas de remplissage)."""
    st = brick_state(verdicts, kind, scenario, tf, engine=engine)
    if not st:
        if require_proof:
            label = brick_label(brick_id(kind, scenario, engine=engine))
            return (f"📏 Brique <b>{label}</b> en observation : "
                    f"0/{int(min_n)} trades avant autorisation.")
        return ""
    label = str(st.get("brique") or brick_label(brick_id(kind, scenario, engine=engine)))
    n = int(st.get("n") or 0)
    if not st.get("enabled", True):
        pf, exp = st.get("pf"), st.get("exp")
        chiffres = f"n={n}" + (f" · PF {pf:.2f}" if isinstance(pf, (int, float)) else "")
        chiffres += f" · esp {exp:+.3f}R" if isinstance(exp, (int, float)) else ""
        return (f"⛔ Brique <b>{label}</b> RÉTROGRADÉE par la mesure ({chiffres}) — "
                "elle ne pilote plus d'ordre, elle continue d'être mesurée.")
    restant = st.get("restant")
    if restant is None:
        restant = max(0, int(min_n) - n)
    if int(restant) > 0:
        return f"📏 Brique <b>{label}</b> en mesure : {n}/{n + int(restant)} trades avant verdict."
    pf = st.get("pf")
    return (f"✅ Brique <b>{label}</b> : verdict porteur (n={n}"
            + (f" · PF {pf:.2f}" if isinstance(pf, (int, float)) else "") + ").")


# ─────────────────────────────── changements d'état → Telegram (T3) ───────────────────────────────

def state_changes(old, new) -> list[dict]:
    """Briques dont l'état d'armement a CHANGÉ entre deux jugements.

    Une brique nouvellement connue n'est un « changement » que si elle arrive DÉJÀ rétrogradée :
    annoncer « FVG|A est active » le premier jour serait du bruit."""
    prev, cur = _verdict_map(old), _verdict_map(new)
    out: list[dict] = []
    for key, entry in sorted(cur.items()):
        was = prev.get(key)
        before = bool(was.get("enabled", True)) if isinstance(was, dict) else True
        now = bool(entry.get("enabled", True))
        if now == before:
            continue
        out.append({"key": key, "enabled": now, **{k: entry.get(k)
                                                   for k in ("brique", "horizon", "n", "pf", "exp", "reason")}})
    return out


def format_changes(changes: list[dict]) -> str:
    """Message Telegram des changements d'état. Toujours chiffré (n, PF, espérance) et toujours
    accompagné de la phrase honnête : une brique rétrogradée n'est pas supprimée, elle est mesurée."""
    if not changes:
        return ""
    lines = ["⚖️ <b>VERDICT DE MESURE</b> — la mesure vient de changer un état."]
    for c in changes:
        pf, exp, n = c.get("pf"), c.get("exp"), int(c.get("n") or 0)
        chiffres = f"n={n}"
        chiffres += f" · PF {pf:.2f}" if isinstance(pf, (int, float)) else " · PF —"
        chiffres += f" · espérance {exp:+.3f}R" if isinstance(exp, (int, float)) else " · espérance —"
        horizon = c.get("horizon") or "toutes UT"
        titre = ("⛔ RÉTROGRADÉE (ne pilote plus d'ordre)" if not c.get("enabled")
                 else "✅ REMISE EN SERVICE (la mesure l'a rendue porteuse)")
        lines.append(f"\n{titre}\n• <b>{c.get('brique') or c.get('key')}</b> [{horizon}] — {chiffres}")
        if c.get("reason"):
            lines.append(f"<i>{c['reason']}</i>")
    lines.append("\nℹ️ Une brique rétrogradée reste cartographiée, persistée et visible : "
                 "elle continue d'être mesurée.")
    return "\n".join(lines)


# ─────────────────────────────── déclenchement à la demande (contrat G2) ───────────────────────────────

_flag_seen: dict[str, float] = {}     # chemin → horodatage du dernier drapeau CONSOMMÉ


def consume_flag(bridge_dir: str) -> bool:
    """True si le bot a demandé un jugement immédiat (<bridge>/tg_bridge/GATE_NOW.flag).

    Le drapeau est SUPPRIMÉ dès qu'il est vu → il ne déclenche qu'une seule fois. Si la suppression
    échoue (droits, verrou), on mémorise son horodatage : il faudra un drapeau PLUS RÉCENT pour
    rejouer le juge, sinon un fichier indélébile relancerait le jugement à chaque cycle."""
    if not bridge_dir:
        return False
    path = os.path.join(bridge_dir, FLAG_SUBDIR, FLAG_NAME)
    try:
        stamp = os.path.getmtime(path)
    except OSError:
        return False
    if stamp <= _flag_seen.get(path, 0.0):
        return False                       # déjà consommé (drapeau non supprimable) → on ne rejoue pas
    _flag_seen[path] = stamp
    try:
        os.remove(path)
    except OSError as e:
        log.warning("drapeau %s non supprime (%s) : jugement joue une seule fois quand meme",
                    path, type(e).__name__)
    return True
