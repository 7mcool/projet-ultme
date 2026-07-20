"""📝 MES REMARQUES — la boîte à remarques de l'utilisateur vers l'assistant (contrat L3).

Demande explicite : « je veux une rubrique dans Telegram où je mets mes remarques et ensuite il
te les envoie à toi directement pour que tu corriges ; comme ça les remarques sont assemblées et
traitées d'un coup ». Le bot AJOUTE donc une ligne JSON dans `<mt5_cmd_dir>/REMARQUES.jsonl`
(tg_bridge = la SEULE zone où le bot a le droit d'écrire, comme HUMAN_DECISIONS.jsonl).

Format EXACT d'une ligne (contrat partagé, ordre des champs préservé) :
  {"ts":1784560000,"uid":8641117832,"texte":"…","statut":"NOUVELLE"}

Le fichier est lu par l'assistant (hors de ce bot) : on écrit UNIQUEMENT en APPEND, on ne
tronque ni ne réécrit JAMAIS. Le statut est mis à jour côté assistant, pas côté bot — ici on
sait seulement le LIRE et l'afficher.

Honnêteté : si l'assistant n'est pas en session, la remarque n'est pas perdue — elle s'empile
dans le fichier et sera traitée au passage suivant, avec les autres.

Ce module est PUR : aucun import aiogram, donc testable sans Telegram.
"""
from __future__ import annotations

import json
import logging
import os
import time

from . import texts
from .config import settings

log = logging.getLogger("omni.remarks")

FILENAME = "REMARQUES.jsonl"

STATUT_NOUVELLE = "NOUVELLE"
STATUT_EN_COURS = "EN COURS"
STATUT_TRAITEE = "TRAITEE"
STATUTS = (STATUT_NOUVELLE, STATUT_EN_COURS, STATUT_TRAITEE)

# Icône + phrase française de chaque statut (l'utilisateur doit comprendre où en est sa remarque).
STATUT_FR: dict[str, tuple[str, str]] = {
    STATUT_NOUVELLE: ("🆕", "en attente (sera prise au prochain passage)"),
    STATUT_EN_COURS: ("🔧", "en cours de correction"),
    STATUT_TRAITEE: ("✅", "traitée"),
}

# Mot du résumé, au singulier et au pluriel (« 2 nouvelles », pas « 2 nouvelle »).
_RESUME_FR: dict[str, tuple[str, str]] = {
    STATUT_NOUVELLE: ("nouvelle", "nouvelles"),
    STATUT_EN_COURS: ("en cours", "en cours"),
    STATUT_TRAITEE: ("traitée", "traitées"),
}

# Bornes : une remarque est un message, pas un roman (Telegram plafonne à ~4096 de toute façon).
MAX_LEN = 2000
# Longueur affichée dans la liste (le texte complet reste intact dans le fichier).
PREVIEW_LEN = 240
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


def clean_text(raw) -> str:
    """Texte normalisé : fins de ligne unifiées, bords rognés, longueur bornée.

    Aucun caractère n'est censuré (accents, emojis, guillemets, `|`, `\\n`… passent tels quels) :
    `json.dumps` les échappe et la ligne reste sur UNE ligne physique, comme l'exige le format
    JSONL.
    """
    if raw is None:
        return ""
    text = str(raw).replace("\r\n", "\n").replace("\r", "\n").strip()
    if len(text) > MAX_LEN:
        text = text[:MAX_LEN].rstrip() + "…"
    return text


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


def record(uid: int, texte, ts: int | None = None) -> bool:
    """Ajoute la remarque au fichier. Rend True si la ligne est écrite (ne lève JAMAIS).

    APPEND strict : le fichier n'est jamais tronqué ni réécrit (contrat L3).
    """
    try:
        row = build_line(uid, texte, ts)
        line = json.dumps(row, ensure_ascii=False, separators=(",", ":"))
        target = path()
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        with open(target, "a", encoding="utf-8", newline="\n") as f:
            f.write(line + "\n")
            f.flush()          # l'assistant lit à l'octet : la ligne doit être complète tout de suite
        return True
    except Exception as exc:    # noqa: BLE001 — une remarque perdue ne casse JAMAIS l'interaction
        log.warning("remarque non enregistrée (%s): %s", type(exc).__name__, exc)
        return False


# ---------------------------------------------------------------------------
# Lecture tolérante
# ---------------------------------------------------------------------------

def normalize_statut(value) -> str:
    """Statut du contrat, tolérant à la casse et aux accents (« Traitée » → TRAITEE)."""
    s = str(value or "").strip().upper()
    s = (s.replace("É", "E").replace("È", "E").replace("Ê", "E")
          .replace("_", " ").replace("-", " "))
    s = " ".join(s.split())
    return s if s in STATUTS else (s or STATUT_NOUVELLE)


def _row(raw) -> dict | None:
    """Une ligne du fichier normalisée, ou None si elle est inexploitable."""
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
    return {"ts": ts, "uid": uid, "texte": texte, "statut": normalize_statut(raw.get("statut"))}


def load(uid: int | None = None) -> list[dict]:
    """Toutes les remarques du fichier, de la PLUS RÉCENTE à la plus ancienne.

    Fichier absent, ligne cassée, JSON illisible → on saute la ligne, jamais d'exception.
    `uid` filtre sur l'auteur (None = tout le monde : toi et ton oncle voient chacun les leurs).
    """
    rows: list[dict] = []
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
                row = _row(raw)
                if row is None:
                    continue
                if uid is not None and row["uid"] != int(uid):
                    continue
                rows.append(row)
    except OSError:
        return []
    rows.reverse()                  # la dernière écrite est celle qu'on veut voir en premier
    return rows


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


def _preview(text: str) -> str:
    return text if len(text) <= PREVIEW_LEN else text[:PREVIEW_LEN].rstrip() + "…"


def render_list(rows: list[dict] | None, limit: int = DEFAULT_LIMIT,
                offset_h: int = LOCAL_UTC_OFFSET_H) -> str:
    """Vue /remarques, AÉRÉE (une ligne vide entre chaque remarque). Fonction PURE."""
    rows = [r for r in (rows or []) if isinstance(r, dict) and clean_text(r.get("texte"))]
    if not rows:
        return (
            "📝 <b>Mes remarques</b>\n"
            "\n"
            "Tu n'as encore envoyé aucune remarque.\n"
            "\n"
            "Écris <code>/remarque suivi de ton message</code>, ou passe par le bouton "
            "« 📝 Mes remarques » du menu.\n"
            "\n"
            "<i>Chaque remarque part directement à l'assistant : elles sont assemblées et "
            "traitées d'un coup.</i>"
        )

    counts = count_by_statut(rows)
    parts = []
    for st in STATUTS:
        n = counts.get(st) or 0
        if not n:
            continue
        singulier, pluriel = _RESUME_FR[st]
        parts.append(f"{STATUT_FR[st][0]} {n} {singulier if n == 1 else pluriel}")
    resume = " · ".join(parts)
    lines = ["📝 <b>Mes remarques</b>", ""]
    if resume:
        lines += [resume, ""]

    shown = rows[:max(1, int(limit or DEFAULT_LIMIT))]
    for row in shown:
        icon, mot = STATUT_FR.get(row["statut"], ("•", row["statut"].lower()))
        when = local_dt(row.get("ts"), offset_h)
        head = f"{icon} <b>{texts.esc(when)}</b>" if when else f"{icon} <b>date inconnue</b>"
        lines.append(f"{head} — {texts.esc(mot)}")
        lines.append(f"   {texts.esc(_preview(row['texte']))}")
        lines.append("")

    if len(rows) > len(shown):
        lines += [f"… et {len(rows) - len(shown)} remarque(s) plus ancienne(s).", ""]

    lines.append("<i>Une remarque « en attente » n'est pas perdue : si l'assistant n'est pas en "
                 "session, elle patiente ici et sera traitée au passage suivant.</i>")
    return "\n".join(lines).rstrip()
