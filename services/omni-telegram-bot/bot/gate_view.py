"""⚖️ Le JUGE DE LA MESURE côté bot — lecture seule des verdicts + convocation à la demande.

Le juge (gate) est la brique qui rend la charte falsifiable : une brique ne garde le droit de
piloter un ordre QUE si sa mesure le porte. Il était mort (jamais convoqué, panier unique,
verdicts sans effet). Le CERVEAU le répare et publie désormais son verdict dans un fichier ;
le bot ne fait que le RENDRE VISIBLE et le CONVOQUER.

Contrat partagé (G1) — écrit ATOMIQUEMENT par le cerveau dans le pont MT5, lu ici :
  {"updated": 1784600000, "min_n": 30,
   "verdicts": {"FVG|A@intraday": {"brique": "FVG repli", "horizon": "intraday", "n": 23,
                                   "pf": 0.94, "exp": -0.043, "enabled": true,
                                   "reason": "...", "restant": 7}}}
  - clé = "<KIND>|<SCENARIO>@<horizon>" (horizon = swing|day|intraday|longterm) ;
  - enabled=false → la brique est RÉTROGRADÉE : elle ne pilote plus d'ordre, mais elle
    continue d'être mesurée (on n'efface jamais un procès en cours) ;
  - restant = trades manquants avant le verdict (0 dès que n ≥ min_n).

Contrat partagé (G2) — convocation : le bot pose `<mt5_cmd_dir>/GATE_NOW.flag` (epoch), le
cerveau le voit à son cycle suivant, juge, puis SUPPRIME le drapeau. C'est la SEULE écriture
de ce module, et elle vise la seule zone inscriptible du bot (tg_bridge).

Module PUR (aucun import aiogram) : entièrement testable sans Telegram. Lecture TOLÉRANTE —
fichier absent, tronqué, cassé ou de forme inattendue ⇒ aucune ligne inventée, un message
honnête. Le rendu est du TEXTE BRUT (il est échappé par l'appelant, comme le reste de 🧪).
"""
from __future__ import annotations

import json
import os
import time

from .config import settings

FILENAME = "GATE_VERDICTS.json"
HEALTH_FILENAME = "STRATEGY_HEALTH.txt"
FLAG_FILENAME = "GATE_NOW.flag"

# Seuil par défaut si le fichier ne le dit pas — la même valeur que le défaut du cerveau.
DEFAULT_MIN_N = 30

# Horizons du contrat → libellé français (identique au vocabulaire de 🧪 Modules).
HORIZON_FR: dict[str, str] = {
    "swing": "📅 Swing (zones H4)",
    "day": "🕐 Day trading (zones H1)",
    "intraday": "⚡ Intraday (zones M15)",
    "longterm": "🗓️ Long terme (zones D1)",
}

# Types de zone (KIND) et scénarios d'entrée (SCENARIO) → français, quand le cerveau
# n'a pas déjà fourni un libellé « brique ».
KIND_FR: dict[str, str] = {
    "OB": "Order Block",
    "FVG": "FVG (déséquilibre)",
    "RANGE_SHADOW": "Moteur RANGE (retour à la moyenne)",
    "D1_ZONE_SHADOW": "Zones D1 (swing long)",
    "V1_CHOCH_SHADOW": "Ancienne v1 (CHoCH H4 + sweep)",
}
SCENARIO_FR: dict[str, str] = {
    "A": "repli dans la zone (entrée limite)",
    "B": "cassure confirmée (entrée stop)",
}

# Paniers qui appartiennent à un moteur SHADOW PUR : ils ne pilotent AUCUN ordre, quel que
# soit leur verdict — ils sont mesurés pour savoir, pas pour décider. On les montre à part
# pour qu'on ne lise jamais « validé » comme « armé ».
SHADOW_KINDS: frozenset = frozenset(KIND_FR.keys()) - {"OB", "FVG"}
SHADOW_HORIZONS: frozenset = frozenset({"longterm"})

_TITLE = "— ⚖️ LE JUGE DE LA MESURE (verdicts publiés par le cerveau) —"
_SHADOW_TITLE = "— 🌓 PANIERS DES MOTEURS SHADOW PURS (jamais armés, mesurés quand même) —"
_NO_VERDICT = ("Le juge n'a pas encore rendu de verdict — il tourne chaque matin, "
               "ou à la demande (⚙️ Réglages système → « Juger maintenant »).")


# ---------------------------------------------------------------------------
# Chemins
# ---------------------------------------------------------------------------

def path() -> str:
    """`<mt5_files_dir>/GATE_VERDICTS.json` — volume monté en LECTURE SEULE."""
    return os.path.join(settings.mt5_files_dir, FILENAME)


def health_path() -> str:
    return os.path.join(settings.mt5_files_dir, HEALTH_FILENAME)


def flag_path() -> str:
    """`<mt5_cmd_dir>/GATE_NOW.flag` — la seule zone inscriptible du bot (tg_bridge)."""
    return os.path.join(settings.mt5_cmd_dir, FLAG_FILENAME)


# ---------------------------------------------------------------------------
# Lecture tolérante
# ---------------------------------------------------------------------------

def _int(value, default: int = 0) -> int:
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        return default


def _float(value):
    """Nombre lisible, ou None (NaN/inf/illisible → None : on n'affichera rien plutôt qu'un faux)."""
    try:
        out = float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return None
    if out != out or out in (float("inf"), float("-inf")):
        return None
    return out


def split_key(key) -> tuple[str, str, str]:
    """« FVG|A@intraday » → (« FVG », « A », « intraday »). Tolérant : champs manquants = ""."""
    txt = str(key or "")
    head, _, horizon = txt.partition("@")
    kind, _, scenario = head.partition("|")
    return kind.strip(), scenario.strip().upper(), horizon.strip().lower()


def load() -> dict:
    """Le fichier de verdicts, NORMALISÉ. Absent / JSON cassé / forme inattendue → {}.

    Rend `{"updated": int, "min_n": int, "verdicts": {clé: {…}}}`. Un fichier présent mais
    sans aucun panier rend un dict avec `verdicts` vide : « le juge a tourné, rien à juger »
    n'est PAS la même chose que « le juge n'a jamais tourné ».
    """
    try:
        with open(path(), "r", encoding="utf-8", errors="ignore") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}

    min_n = _int(raw.get("min_n"), DEFAULT_MIN_N)
    if min_n <= 0:
        min_n = DEFAULT_MIN_N

    raw_verdicts = raw.get("verdicts")
    if not isinstance(raw_verdicts, dict):
        raw_verdicts = {}

    verdicts: dict[str, dict] = {}
    for key, val in raw_verdicts.items():
        if not isinstance(key, str) or not isinstance(val, dict):
            continue                       # entrée illisible : écartée, jamais devinée
        kind, scenario, horizon = split_key(key)
        verdicts[key] = {
            "key": key,
            "kind": kind,
            "scenario": scenario,
            "horizon": str(val.get("horizon") or horizon or "").strip().lower(),
            "brique": str(val.get("brique") or "").strip(),
            "n": max(0, _int(val.get("n"))),
            "pf": _float(val.get("pf")),
            "exp": _float(val.get("exp")),
            "enabled": bool(val.get("enabled", True)),
            "reason": str(val.get("reason") or "").strip(),
            "restant": None if val.get("restant") is None else max(0, _int(val.get("restant"))),
            "min_n": min_n,
        }
    return {"updated": _int(raw.get("updated")), "min_n": min_n, "verdicts": verdicts}


def load_runtime() -> dict:
    """Etat publie toutes les 30 secondes par le cerveau. Une valeur absente reste inconnue."""
    try:
        with open(health_path(), "r", encoding="utf-8-sig") as f:
            raw = f.read(4096).strip()
    except OSError:
        return {}
    fields: dict[str, str] = {}
    for part in raw.split("|"):
        key, sep, value = part.partition("=")
        if sep:
            fields[key.strip()] = value.strip()
    out = {"ts": _int(fields.get("ts"))}
    for key in ("zone_live", "proof_required", "h4_arm", "range_arm", "scenario_b_arm"):
        if fields.get(key) in ("0", "1"):
            out[key] = fields[key] == "1"
    return out


def updated_ts(data: dict | None = None) -> int:
    d = load() if data is None else (data or {})
    return _int(d.get("updated"))


# ---------------------------------------------------------------------------
# Mise en forme
# ---------------------------------------------------------------------------

def is_shadow(row: dict) -> bool:
    """Panier d'un moteur SHADOW PUR (jamais armé) : par type de brique ou par horizon D1.

    Le test « SHADOW dans le nom » attrape aussi un moteur d'observation ajouté plus tard
    côté cerveau : mieux vaut le ranger avec les shadows que le laisser passer pour armé.
    """
    kind = str(row.get("kind") or "").upper()
    return (kind in SHADOW_KINDS or "SHADOW" in kind
            or str(row.get("horizon") or "").lower() in SHADOW_HORIZONS)


def remaining(row: dict) -> int:
    """Trades manquants avant le verdict : celui du cerveau s'il est donné, sinon min_n − n."""
    if row.get("restant") is not None:
        return int(row["restant"])
    return max(0, int(row.get("min_n") or DEFAULT_MIN_N) - int(row.get("n") or 0))


def _detag(text: str) -> str:
    """« RANGE_SHADOW OB repli » → « Moteur RANGE (retour à la moyenne) · OB repli ».

    Le cerveau préfixe les paniers shadow par leur tag technique ; on le traduit à l'affichage
    sans rien retirer de l'information (contrat G1 : le libellé du cerveau fait foi).
    """
    for tag in SHADOW_KINDS:
        for sep in (" ", ":"):
            if text.startswith(tag + sep):
                rest = text[len(tag) + 1:].strip()
                return f"{KIND_FR[tag]} · {rest}" if rest else KIND_FR[tag]
    return text


def label_of(row: dict) -> str:
    """Libellé de la brique : celui du cerveau s'il existe, sinon reconstruit depuis la clé."""
    if row.get("brique"):
        return _detag(str(row["brique"]))
    kind = str(row.get("kind") or "").upper()
    tag, _, base = kind.rpartition(":")     # « RANGE_SHADOW:OB » → tag + type de zone
    name = KIND_FR.get(base or kind, base or kind or "brique inconnue")
    if tag:
        name = f"{KIND_FR.get(tag, tag)} · {name}"
    scenario = SCENARIO_FR.get(str(row.get("scenario") or "").upper())
    return f"{name} · {scenario}" if scenario else str(name)


def horizon_label(row: dict) -> str:
    h = str(row.get("horizon") or "").lower()
    return HORIZON_FR.get(h, h or "horizon non précisé")


def verdict_fr(row: dict, proof_required: bool | None = None) -> str:
    """Le verdict en français — enabled fait foi, le reste explique.

    Un panier SHADOW PUR ne pilote jamais d'ordre : dire « valide, elle pilote » serait un
    mensonge par raccourci. Son verdict porte donc sur la MESURE, pas sur un droit d'agir.
    """
    rest = remaining(row)
    shadow = is_shadow(row)
    if not row.get("enabled", True):
        return ("RÉTROGRADÉ : mesuré perdant (ce moteur ne pilotait déjà aucun ordre)"
                if shadow else "RÉTROGRADÉ : ne pilote plus d'ordre, la mesure continue")
    if rest > 0:
        base = f"EN MESURE : encore {rest} trade{'s' if rest > 1 else ''} avant le verdict"
        if shadow:
            return base + " ; observation uniquement"
        if proof_required is True:
            return base + " ; aucun ordre avant le verdict"
        if proof_required is False:
            return base + " ; peut piloter un ordre démo pendant la mesure"
        return base
    return ("MESURÉ PORTEUR : reste en observation, ce moteur ne pilote aucun ordre"
            if shadow else "VALIDE : la brique garde le droit de piloter un ordre")


def stats_fr(row: dict) -> str:
    """« 23/30 résolus · PF 0.94 · espérance -0.043 R » — aucun chiffre inventé."""
    parts = [f"{int(row.get('n') or 0)}/{int(row.get('min_n') or DEFAULT_MIN_N)} résolus"]
    pf = row.get("pf")
    parts.append(f"PF {pf:.2f}" if pf is not None else "PF non calculé")
    exp = row.get("exp")
    if exp is not None:
        parts.append(f"espérance {exp:+.3f} R")
    return " · ".join(parts)


def human_since(updated, now: float | None = None) -> str:
    """« à l'instant » / « il y a 42 min » / « il y a 8 h » / « il y a 3 j » — vide si inconnu."""
    ts = _int(updated)
    if ts <= 0:
        return ""
    delta = (now if now is not None else time.time()) - ts
    if delta < 0:
        return "à l'instant"
    mins = int(delta // 60)
    if mins < 1:
        return "à l'instant"
    if mins < 90:
        return f"il y a {mins} min"
    hours = int(round(delta / 3600.0))
    if hours < 48:
        return f"il y a {hours} h"
    return f"il y a {int(delta // 86400)} j"


def _progress(row: dict) -> float:
    min_n = int(row.get("min_n") or DEFAULT_MIN_N) or DEFAULT_MIN_N
    return float(row.get("n") or 0) / float(min_n)


def rows(data: dict | None = None) -> list[dict]:
    """Les paniers, TRIÉS du plus avancé vers le moins avancé (puis n décroissant, puis clé)."""
    d = load() if data is None else (data or {})
    items = list((d.get("verdicts") or {}).values())
    return sorted(items, key=lambda r: (-_progress(r), -int(r.get("n") or 0), str(r.get("key"))))


def _row_lines(row: dict, proof_required: bool | None = None) -> list[str]:
    out = [f"• {label_of(row)} — {horizon_label(row)}",
           f"   {stats_fr(row)}",
           f"   → {verdict_fr(row, proof_required)}"]
    if row.get("reason"):
        out.append(f"   ↳ {row['reason']}")
    out.append("")
    return out


def render_verdicts(data: dict | None = None, now: float | None = None) -> str:
    """Le bloc ⚖️ complet, en TEXTE BRUT (aéré), prêt à être inséré dans 🧪 Modules.

    Ne lève jamais. Fichier absent/cassé → on le DIT, on n'invente aucune ligne.
    """
    d = load() if data is None else (data or {})
    runtime = load_runtime()
    lines: list[str] = [_TITLE, ""]
    now_ts = now if now is not None else time.time()
    runtime_age = now_ts - _int(runtime.get("ts")) if runtime.get("ts") else None
    runtime_fresh = runtime_age is not None and -30 <= runtime_age <= 120
    proof_required = runtime.get("proof_required") if runtime_fresh else None
    if runtime and not runtime_fresh:
        lines += [
            "Exécution Zone : ÉTAT INCONNU, le suivi du cerveau est périmé",
            "Aucun ancien statut n'est présenté comme actuel.",
            "",
        ]
    elif "zone_live" in runtime:
        lines += [
            "Exécution Zone : " + (
                "ACTIVE sur le compte démo" if runtime["zone_live"]
                else "ARRÊTÉE, Shadow continue"
            ),
            "Familles encore en mesure : " + (
                "bloquées jusqu'au verdict" if proof_required
                else "autorisées en démo, sauf famille déjà rétrogradée"
            ) if proof_required is not None else "Règle d'autorisation : inconnue",
            "Branches séparées : "
            f"H4 {'exécuté' if runtime.get('h4_arm') else 'Shadow'} · "
            f"Range {'exécuté' if runtime.get('range_arm') else 'Shadow'} · "
            f"cassure B {'exécutée' if runtime.get('scenario_b_arm') else 'Shadow'}",
            "",
        ]
    if not d:
        lines += [_NO_VERDICT, ""]
        return "\n".join(lines)

    all_rows = rows(d)
    min_n = int(d.get("min_n") or DEFAULT_MIN_N)
    since = human_since(d.get("updated"), now)
    head = f"Dernier passage du juge : {since}." if since else "Dernier passage du juge : inconnu."
    lines += [f"{head} Verdict à partir de {min_n} trades résolus.", ""]
    if not all_rows:
        lines += [_NO_VERDICT, "",
                  "Le fichier existe mais aucun panier n'a encore de trade résolu.", ""]
        return "\n".join(lines)

    live = [r for r in all_rows if not is_shadow(r)]
    shadow = [r for r in all_rows if is_shadow(r)]
    if live:
        for row in live:
            lines += _row_lines(row, proof_required)
    else:
        lines += ["• (aucun panier armé n'a encore de trade résolu)", ""]
    if shadow:
        lines += [_SHADOW_TITLE, "",
                  "Ces paniers ne pilotent AUCUN ordre, quel que soit leur verdict :",
                  "ils sont mesurés pour savoir, pas pour décider.", ""]
        for row in shadow:
            lines += _row_lines(row, proof_required)
    return "\n".join(lines)


def summary_line(data: dict | None = None, now: float | None = None) -> str:
    """Résumé d'une ligne pour l'écran de réglages (texte brut, sans HTML)."""
    d = load() if data is None else (data or {})
    if not d:
        return "Aucun verdict publié pour l'instant — le juge n'a pas encore tourné."
    all_rows = rows(d)
    retro = sum(1 for r in all_rows if not r.get("enabled", True))
    since = human_since(d.get("updated"), now) or "date inconnue"
    return (f"Dernier passage : {since} · {len(all_rows)} panier(s) suivi(s) · "
            f"{retro} rétrogradé(s).")


# ---------------------------------------------------------------------------
# Convocation du juge (contrat G2) — SEULE écriture de ce module
# ---------------------------------------------------------------------------

def request_gate_now(now: float | None = None) -> tuple[bool, str]:
    """Pose `GATE_NOW.flag` (epoch, écriture atomique). Ne lève JAMAIS : (ok, message)."""
    ts = int(now if now is not None else time.time())
    target = flag_path()
    tmp = target + ".tmp"
    try:
        with open(tmp, "w", encoding="ascii", newline="\n") as f:
            f.write(f"{ts}\n")
        os.replace(tmp, target)
    except OSError as exc:
        try:
            os.remove(tmp)                 # jamais de .tmp orphelin (même patron que le pont)
        except OSError:
            pass
        return False, (
            f"❌ Impossible d'enregistrer la demande ({type(exc).__name__}).\n\n"
            "Le dossier de commande n'est pas accessible (montage tg_bridge absent ?). "
            "Rien n'a été demandé — réessaie plus tard."
        )
    return True, (
        "⚖️ <b>Demande envoyée — le verdict tombe dans la minute.</b>\n\n"
        "Le cerveau voit le drapeau à son prochain cycle, juge chaque panier, puis publie "
        "ses verdicts.\n\n"
        "<i>Va les lire dans 🧪 Modules. Un panier sous le seuil reste EN MESURE : "
        "aucun retrait a priori.</i>"
    )
