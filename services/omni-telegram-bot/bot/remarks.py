"""📝 MES REMARQUES — la boîte à remarques de l'utilisateur vers l'assistant (contrat L3).

Demande explicite : « je veux une rubrique dans Telegram où je mets mes remarques et ensuite il
te les envoie à toi directement pour que tu corriges ». Le bot AJOUTE une ligne JSON dans
`<mt5_cmd_dir>/REMARQUES.jsonl` (tg_bridge = la SEULE zone où le bot a le droit d'écrire).

Format EXACT d'une REMARQUE (contrat partagé, ordre des champs préservé) :
  {"ts":1784560000,"uid":8641117832,"texte":"…","statut":"NOUVELLE"}

CORRECTION STRUCTURELLE (2026-07-21) — fin du « tri »
----------------------------------------------------
Le statut unique `TRAITEE` a permis de marquer 9 remarques d'un coup sans les traiter. Trois
changements rendent ça IMPOSSIBLE par construction :

1. `TRAITEE` n'est plus écrivable. Les statuts disent ce qui a VRAIMENT été fait :
   NOUVELLE · EN COURS · CORRIGEE (code déployé) · EXPLIQUEE (réponse, sans code) ·
   REFUSEE (avec citation des cours) · EN MESURE (partie partie en shadow).
   Les anciennes lignes `TRAITEE` restent lisibles, marquées « à re-qualifier » — on ne les
   renomme pas en douce : ce serait refaire le même mensonge à l'envers.
2. `set_statut()` ne prend qu'UN identifiant, UN statut et UNE réponse obligatoire non vide.
   Pas de liste, pas de lot, pas de valeur par défaut : marquer 9 remarques demande 9 appels
   et 9 réponses écrites. Un refus exige en plus la CITATION des cours (`source=`).
3. L'écriture reste en APPEND STRICT. Un changement de statut n'écrase pas la remarque : il
   ajoute une ligne d'ÉVÉNEMENT, ce qui laisse l'historique complet et vérifiable :
     {"ts":…,"type":"statut","rid":"a1b2c3d4","statut":"CORRIGEE","reponse":"…","source":"…"}
   `rid` = identifiant STABLE de la remarque (empreinte de ts+auteur+texte), calculé à la
   lecture : aucun champ n'est ajouté aux lignes de remarque, le contrat L3 est intact.

Ce module est PUR : aucun import aiogram, donc testable sans Telegram.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import time

from . import texts
from .config import settings

log = logging.getLogger("omni.remarks")

FILENAME = "REMARQUES.jsonl"

# --- Statuts ------------------------------------------------------------------------------
STATUT_NOUVELLE = "NOUVELLE"
STATUT_EN_COURS = "EN COURS"
STATUT_CORRIGEE = "CORRIGEE"
STATUT_EXPLIQUEE = "EXPLIQUEE"
STATUT_REFUSEE = "REFUSEE"
STATUT_EN_MESURE = "EN MESURE"
# Ancien statut fourre-tout : LU et affiché, plus jamais ÉCRIT (c'est lui qui a permis le tri).
STATUT_LEGACY_TRAITEE = "TRAITEE"

STATUTS = (STATUT_NOUVELLE, STATUT_EN_COURS, STATUT_CORRIGEE, STATUT_EXPLIQUEE,
           STATUT_REFUSEE, STATUT_EN_MESURE)
STATUTS_CONNUS = STATUTS + (STATUT_LEGACY_TRAITEE,)

# Icône + phrase française de chaque statut (l'utilisateur doit comprendre où en est sa remarque).
STATUT_FR: dict[str, tuple[str, str]] = {
    STATUT_NOUVELLE: ("🆕", "en attente (sera prise au prochain passage)"),
    STATUT_EN_COURS: ("🔧", "en cours de correction"),
    STATUT_CORRIGEE: ("✅", "corrigée — code déployé"),
    STATUT_EXPLIQUEE: ("💬", "expliquée — réponse donnée, sans changement de code"),
    STATUT_REFUSEE: ("⛔", "refusée — avec citation des cours"),
    STATUT_EN_MESURE: ("🌑", "en mesure — partie en shadow, verdict plus tard"),
    STATUT_LEGACY_TRAITEE: ("🗂️", "ancien statut groupé « traitée » — à re-qualifier"),
}

# Mot du résumé, au singulier et au pluriel (« 2 nouvelles », pas « 2 nouvelle »).
_RESUME_FR: dict[str, tuple[str, str]] = {
    STATUT_NOUVELLE: ("nouvelle", "nouvelles"),
    STATUT_EN_COURS: ("en cours", "en cours"),
    STATUT_CORRIGEE: ("corrigée", "corrigées"),
    STATUT_EXPLIQUEE: ("expliquée", "expliquées"),
    STATUT_REFUSEE: ("refusée", "refusées"),
    STATUT_EN_MESURE: ("en mesure", "en mesure"),
    STATUT_LEGACY_TRAITEE: ("ancienne « traitée »", "anciennes « traitées »"),
}

# Aliases tolérés à la lecture (le fichier est écrit à la main par l'assistant).
_ALIAS: dict[str, str] = {
    "NOUVEAU": STATUT_NOUVELLE,
    "EN COURS DE CORRECTION": STATUT_EN_COURS,
    "CORRIGE": STATUT_CORRIGEE,
    "EXPLIQUE": STATUT_EXPLIQUEE,
    "REFUSE": STATUT_REFUSEE,
    "SHADOW": STATUT_EN_MESURE,
    "TRAITE": STATUT_LEGACY_TRAITEE,
}

EVENT_TYPE = "statut"

# Bornes : une remarque est un message, pas un roman (Telegram plafonne à ~4096 de toute façon).
MAX_LEN = 2000
# La réponse de l'assistant : assez pour être utile, bornée pour rester lisible.
MAX_REPONSE_LEN = 1200
MAX_SOURCE_LEN = 300
# Longueur affichée dans la liste (le texte complet reste intact dans le fichier).
PREVIEW_LEN = 240
REPONSE_PREVIEW_LEN = 200
# Heure locale Bénin (UTC+1) — demandé explicitement pour l'horodatage affiché.
LOCAL_UTC_OFFSET_H = 1
# Nombre de remarques montrées par défaut dans /remarques.
DEFAULT_LIMIT = 12


# ---------------------------------------------------------------------------
# Écriture (APPEND uniquement)
# ---------------------------------------------------------------------------

def path() -> str:
    """Même répertoire inscriptible que le pont de commande (cf. human_log.path)."""
    return os.path.join(settings.mt5_cmd_dir, FILENAME)


def _clean(raw, limit: int) -> str:
    if raw is None:
        return ""
    text = str(raw).replace("\r\n", "\n").replace("\r", "\n").strip()
    if len(text) > limit:
        text = text[:limit].rstrip() + "…"
    return text


def clean_text(raw) -> str:
    """Texte normalisé : fins de ligne unifiées, bords rognés, longueur bornée.

    Aucun caractère n'est censuré (accents, emojis, guillemets, `|`, `\\n`… passent tels quels) :
    `json.dumps` les échappe et la ligne reste sur UNE ligne physique, comme l'exige le format
    JSONL.
    """
    return _clean(raw, MAX_LEN)


def build_line(uid: int, texte, ts: int | None = None) -> dict:
    """L'objet JSON exact du contrat (pur, testable sans écrire sur disque).

    Lève ValueError si la remarque est vide : mieux vaut le dire que journaliser du vide.
    """
    clean = clean_text(texte)
    if not clean:
        raise ValueError("remarque vide")
    return {
        "ts": int(ts if ts is not None else time.time()),
        "uid": int(uid or 0),
        "texte": clean,
        "statut": STATUT_NOUVELLE,
    }


def _append(row: dict) -> bool:
    """Ajoute UNE ligne JSON au fichier, en APPEND strict. Rend True si elle est écrite."""
    line = json.dumps(row, ensure_ascii=False, separators=(",", ":"))
    target = path()
    os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
    with open(target, "a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")
        f.flush()          # l'assistant lit à l'octet : la ligne doit être complète tout de suite
    return True


def record(uid: int, texte, ts: int | None = None) -> bool:
    """Ajoute la remarque au fichier. Rend True si la ligne est écrite (ne lève JAMAIS).

    APPEND strict : le fichier n'est jamais tronqué ni réécrit (contrat L3).
    """
    try:
        return _append(build_line(uid, texte, ts))
    except Exception as exc:    # noqa: BLE001 — une remarque perdue ne casse JAMAIS l'interaction
        log.warning("remarque non enregistrée (%s): %s", type(exc).__name__, exc)
        return False


# ---------------------------------------------------------------------------
# Identifiant stable d'une remarque
# ---------------------------------------------------------------------------

def make_rid(ts, uid, texte) -> str:
    """Empreinte STABLE d'une remarque (8 hex) : même ligne → même identifiant, toujours.

    Calculée à la lecture : rien n'est ajouté aux lignes écrites, le contrat L3 reste intact.

    Limite dite honnêtement : deux lignes RIGOUREUSEMENT identiques (même seconde, même auteur,
    même texte) partagent le même identifiant et donc le même statut. C'est le seul cas de
    « lot » possible — et ce sont, par construction, deux copies de la même remarque.
    """
    try:
        ts_i = int(float(ts or 0))
    except (TypeError, ValueError):
        ts_i = 0
    try:
        uid_i = int(float(uid or 0))
    except (TypeError, ValueError):
        uid_i = 0
    graine = f"{ts_i}|{uid_i}|{clean_text(texte)}".encode("utf-8")
    return hashlib.sha1(graine).hexdigest()[:8]


# ---------------------------------------------------------------------------
# Changement de statut : UNE remarque à la fois, réponse obligatoire
# ---------------------------------------------------------------------------

def build_statut_event(ident, statut, reponse, *, source="", ts: int | None = None) -> dict:
    """Valide et fabrique l'événement de statut d'UNE remarque (pur, aucune écriture).

    Lève ValueError — toujours avec la raison exacte — si :
      • on passe une liste/un ensemble d'identifiants (le marquage groupé est INTERDIT) ;
      • l'identifiant est vide ;
      • le statut est inconnu, ou vaut l'ancien fourre-tout TRAITEE ;
      • la réponse est vide (dire ce qui a été fait est le minimum) ;
      • un REFUS n'est pas accompagné de sa citation des cours (`source=`).
    """
    if isinstance(ident, (list, tuple, set, frozenset, dict)):
        raise ValueError(
            "une seule remarque à la fois : passe UN identifiant, pas une liste "
            "(le marquage groupé est ce qui a permis de « trier » sans traiter)"
        )
    rid = str(ident or "").strip().lower()
    if not rid:
        raise ValueError("identifiant de remarque manquant (colonne « #… » de /remarques)")

    st = normalize_statut(statut)
    if st == STATUT_LEGACY_TRAITEE:
        raise ValueError(
            "statut « TRAITEE » supprimé : dis ce qui a VRAIMENT été fait — "
            "CORRIGEE (code déployé), EXPLIQUEE (réponse sans code), REFUSEE (avec citation "
            "des cours), EN MESURE (partie en shadow) ou EN COURS"
        )
    if st not in STATUTS:
        raise ValueError(f"statut inconnu : « {st} » (attendus : {', '.join(STATUTS)})")

    rep = _clean(reponse, MAX_REPONSE_LEN)
    if not rep:
        raise ValueError("réponse obligatoire : écris ce qui a été fait, ou pourquoi ça ne l'est pas")

    src = _clean(source, MAX_SOURCE_LEN)
    if st == STATUT_REFUSEE and not src:
        raise ValueError(
            "un refus se justifie : indique la citation des cours (source=…, ex. "
            "« formations/LA_METHODE_FORMATIONS.md — entrée limite, TP fixe 1R »)"
        )

    return {
        "ts": int(ts if ts is not None else time.time()),
        "type": EVENT_TYPE,
        "rid": rid,
        "statut": st,
        "reponse": rep,
        "source": src,
    }


def set_statut(ident, statut, reponse, *, source="", ts: int | None = None) -> dict:
    """Change le statut d'UNE remarque existante et écrit la réponse. Rend l'événement écrit.

    Lève ValueError si la validation échoue (cf. `build_statut_event`) ou si l'identifiant ne
    correspond à AUCUNE remarque du fichier — on ne marque jamais dans le vide.
    Les autres remarques ne sont pas touchées : on ajoute une ligne, on n'en réécrit aucune.
    """
    event = build_statut_event(ident, statut, reponse, source=source, ts=ts)
    connus = {row["rid"] for row in load()}
    if event["rid"] not in connus:
        raise ValueError(f"remarque introuvable : « {event['rid']} » "
                         f"(reprends l'identifiant affiché par /remarques)")
    _append(event)
    return event


# ---------------------------------------------------------------------------
# Lecture tolérante
# ---------------------------------------------------------------------------

def normalize_statut(value) -> str:
    """Statut du contrat, tolérant à la casse et aux accents (« Traitée » → TRAITEE)."""
    s = str(value or "").strip().upper()
    s = (s.replace("É", "E").replace("È", "E").replace("Ê", "E")
          .replace("_", " ").replace("-", " "))
    s = " ".join(s.split())
    s = _ALIAS.get(s, s)
    return s if s in STATUTS_CONNUS else (s or STATUT_NOUVELLE)


def _row(raw) -> dict | None:
    """Une ligne de REMARQUE normalisée, ou None si elle est inexploitable."""
    if not isinstance(raw, dict):
        return None
    texte = clean_text(raw.get("texte"))
    if not texte:
        return None
    try:
        ts = int(float(raw.get("ts") or 0))
    except (TypeError, ValueError):
        ts = 0
    try:
        uid = int(float(raw.get("uid") or 0))
    except (TypeError, ValueError):
        uid = 0
    return {"ts": ts, "uid": uid, "texte": texte,
            "statut": normalize_statut(raw.get("statut")),
            "rid": make_rid(ts, uid, texte),
            "reponse": "", "source": "", "maj_ts": 0}


def _event(raw) -> dict | None:
    """Une ligne d'ÉVÉNEMENT de statut normalisée, ou None si elle est inexploitable."""
    if not isinstance(raw, dict) or str(raw.get("type") or "").strip().lower() != EVENT_TYPE:
        return None
    rid = str(raw.get("rid") or "").strip().lower()
    if not rid:
        return None
    try:
        ts = int(float(raw.get("ts") or 0))
    except (TypeError, ValueError):
        ts = 0
    return {"ts": ts, "rid": rid, "statut": normalize_statut(raw.get("statut")),
            "reponse": _clean(raw.get("reponse"), MAX_REPONSE_LEN),
            "source": _clean(raw.get("source"), MAX_SOURCE_LEN)}


def _read_file() -> tuple[list[dict], dict[str, dict]]:
    """(remarques dans l'ordre du fichier, dernier événement par identifiant)."""
    rows: list[dict] = []
    events: dict[str, dict] = {}
    try:
        with open(path(), "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    raw = json.loads(line)
                except ValueError:
                    continue
                event = _event(raw)
                if event is not None:
                    events[event["rid"]] = event    # le dernier écrit fait foi
                    continue
                row = _row(raw)
                if row is not None:
                    rows.append(row)
    except OSError:
        return [], {}
    return rows, events


def load(uid: int | None = None) -> list[dict]:
    """Toutes les remarques du fichier, de la PLUS RÉCENTE à la plus ancienne.

    Chaque remarque porte son statut À JOUR (dernier événement appliqué), sa réponse et sa
    citation éventuelle. Fichier absent, ligne cassée, JSON illisible → on saute la ligne,
    jamais d'exception. `uid` filtre sur l'auteur (None = tout le monde).
    """
    rows, events = _read_file()
    out: list[dict] = []
    for row in rows:
        event = events.get(row["rid"])
        if event is not None:
            row = {**row, "statut": event["statut"], "reponse": event["reponse"],
                   "source": event["source"], "maj_ts": event["ts"]}
        if uid is not None and row["uid"] != int(uid):
            continue
        out.append(row)
    out.reverse()                   # la dernière écrite est celle qu'on veut voir en premier
    return out


def count_by_statut(rows: list[dict] | None) -> dict[str, int]:
    """Combien de remarques par statut (pour la ligne de résumé)."""
    out: dict[str, int] = {}
    for row in rows or []:
        statut = normalize_statut(row.get("statut"))
        out[statut] = out.get(statut, 0) + 1
    return out


# ---------------------------------------------------------------------------
# Mise en forme
# ---------------------------------------------------------------------------

def local_dt(ts, offset_h: int = LOCAL_UTC_OFFSET_H) -> str:
    """Horodatage LOCAL (UTC+1 par défaut) au format « 20/07 à 14:32 ». Vide si inconnu."""
    try:
        seconds = int(float(ts))
    except (TypeError, ValueError):
        return ""
    if seconds <= 0:
        return ""
    local = time.gmtime(seconds + int(offset_h) * 3600)
    return time.strftime("%d/%m à %H:%M", local)


def _preview(text: str, limit: int = PREVIEW_LEN) -> str:
    return text if len(text) <= limit else text[:limit].rstrip() + "…"


def statut_label(statut) -> tuple[str, str]:
    """(icône, phrase française) d'un statut — jamais d'invention pour un statut inconnu."""
    st = normalize_statut(statut)
    return STATUT_FR.get(st, ("•", st.lower()))


def render_list(rows: list[dict] | None, limit: int = DEFAULT_LIMIT,
                offset_h: int = LOCAL_UTC_OFFSET_H) -> str:
    """Vue /remarques, AÉRÉE : date, statut lisible, réponse tronquée, comptes en tête.

    Fonction PURE. Elle n'affiche QUE ce que les lignes contiennent : pas de réponse
    inventée, pas de statut deviné.
    """
    rows = [r for r in (rows or []) if isinstance(r, dict) and clean_text(r.get("texte"))]
    if not rows:
        return (
            "📝 <b>Mes remarques</b>\n"
            "\n"
            "Tu n'as encore envoyé aucune remarque.\n"
            "\n"
            "Écris <code>/remarque suivi de ton message</code>, envoie un <b>message vocal</b>, "
            "ou passe par le bouton « 📝 Mes remarques » du menu.\n"
            "\n"
            "<i>Chaque remarque a son propre statut et sa propre réponse : aucune ne peut être "
            "classée en lot.</i>"
        )

    counts = count_by_statut(rows)
    parts = []
    for st in STATUTS_CONNUS:
        n = counts.get(st) or 0
        if not n:
            continue
        singulier, pluriel = _RESUME_FR[st]
        parts.append(f"{STATUT_FR[st][0]} {n} {singulier if n == 1 else pluriel}")
    # Statuts hors contrat : comptés eux aussi, jamais masqués.
    for st in sorted(k for k in counts if k not in STATUTS_CONNUS):
        parts.append(f"• {counts[st]} {st.lower()}")
    resume = " · ".join(parts)

    lines = ["📝 <b>Mes remarques</b>", ""]
    if resume:
        lines += [resume, ""]

    shown = rows[:max(1, int(limit or DEFAULT_LIMIT))]
    for row in shown:
        icon, mot = statut_label(row.get("statut"))
        when = local_dt(row.get("ts"), offset_h)
        head = f"{icon} <b>{texts.esc(when)}</b>" if when else f"{icon} <b>date inconnue</b>"
        rid = str(row.get("rid") or "")
        code = f" · <code>#{texts.esc(rid)}</code>" if rid else ""
        lines.append(f"{head}{code} — {texts.esc(mot)}")
        lines.append(f"   {texts.esc(_preview(row['texte']))}")
        reponse = _clean(row.get("reponse"), MAX_REPONSE_LEN)
        if reponse:
            lines.append(f"   ↳ <i>{texts.esc(_preview(reponse, REPONSE_PREVIEW_LEN))}</i>")
        source = _clean(row.get("source"), MAX_SOURCE_LEN)
        if source:
            lines.append(f"   📚 <i>{texts.esc(_preview(source, REPONSE_PREVIEW_LEN))}</i>")
        lines.append("")

    if len(rows) > len(shown):
        lines += [f"… et {len(rows) - len(shown)} remarque(s) plus ancienne(s).", ""]

    if counts.get(STATUT_LEGACY_TRAITEE):
        lines += [
            f"🗂️ <b>{counts[STATUT_LEGACY_TRAITEE]} remarque(s)</b> portent l'ancien statut "
            "groupé « traitée » : elles ont été marquées en lot, sans réponse individuelle. "
            "Elles seront re-qualifiées une par une.",
            "",
        ]

    lines.append("<i>Une remarque « en attente » n'est pas perdue : si l'assistant n'est pas en "
                 "session, elle patiente ici et sera traitée au passage suivant. Chaque remarque "
                 "reçoit son propre statut et sa propre réponse.</i>")
    return "\n".join(lines).rstrip()
