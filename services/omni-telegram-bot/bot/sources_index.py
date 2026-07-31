"""🩺 Santé des sources — LECTURE SEULE côté bot (contrat K1) + drapeau de rafraîchissement TC (K3).

Le CERVEAU écrit `SOURCES_STATUS.json` dans le répertoire pont (Common/Files de MT5) de façon
ATOMIQUE (.tmp + os.replace). Le bot ne fait que le LIRE : un fichier absent, à moitié écrit ou
cassé ne doit JAMAIS casser la vue (on rend simplement « relevé indisponible »).

Contrat partagé (identique des deux côtés) :
  {"updated": 1784536000,
   "sources": {"tc":  {"status":"OK","age_h":0.7,"detail":"16/16 clés"},
               "tv":  {"status":"OK","age_h":0.3,"detail":"11 symboles"},
               "macro":{"status":"OK","age_h":0.2,"value":0.8},
               "news":{"status":"OK","age_h":0.1,"value":1.0},
               "dxy": {"status":"STALE","age_h":8.0,"detail":"..."},
               "ia":  {"status":"OK","age_h":2.0,"value":0.71}},
   "symbols": {"EURUSDm": {"tc":"OK","tv":"OK","bars_h4":"OK","bars_h1":"OK","bars_m15":"OK"}}}
  Statuts autorisés : "OK" | "STALE" | "MISSING" | "N/A" | "WAITING".

Pourquoi ce fichier existe : avant, /sources lisait la BASE (le JSON `shadow` du dernier setup),
donc la vue restait VIDE tant qu'aucun signal n'était produit — et elle mentait par omission.
Ici la donnée est toujours fraîche, même sans signal. La base ne sert plus que de REPLI.

Ce module est PUR : aucun import aiogram, donc testable sans Telegram.
"""
from __future__ import annotations

import json
import os
import time

from . import texts
from .config import settings

FILENAME = "SOURCES_STATUS.json"
TC_FLAG_FILENAME = "TC_REFRESH.flag"

# Ordre d'affichage = ordre d'importance pour la décision.
SOURCE_LABELS: dict[str, str] = {
    "tc": "Trading Central (objectifs & niveaux)",
    "tv": "TradingView (niveaux techniques)",
    "macro": "Macro par symbole (contexte dollar/risque)",
    "news": "Calendrier économique (kill-switch news)",
    "dxy": "Dollar de référence (DXY)",
    "ia": "IA contextuelle et dosage (toutes les 3 h)",
}

# Statuts du contrat → icône + mot français.
STATUS_FR: dict[str, tuple[str, str]] = {
    "OK": ("✅", "à jour"),
    "STALE": ("🟠", "périmée"),
    "MISSING": ("⛔", "absente"),
    "N/A": ("➖", "non couverte"),
    "WAITING": ("⏳", "en attente de cotation"),
}

# Colonnes « bougies » de la ligne par symbole.
SYMBOL_FIELDS: tuple[tuple[str, str], ...] = (
    ("bars_h4", "H4"),
    ("bars_h1", "H1"),
    ("bars_m15", "M15"),
    ("tc", "TC"),
    ("tv", "TV"),
)

# Phrase d'explication quand ce n'est pas « à jour » : l'utilisateur doit comprendre
# la conséquence, pas seulement lire une étiquette.
_EXPLAIN_STALE: dict[str, str] = {
    "tc": "Les objectifs Trading Central datent : ils ne pèsent plus dans la lecture. "
          "Appuie sur « 🔄 Rafraîchir TC » pour demander une récupération.",
    "tv": "Les niveaux TradingView datent : ils restent affichés mais ne servent plus de repère.",
    "macro": "Le contexte macro date : il n'influence plus le dosage tant qu'il n'est pas rafraîchi.",
    "news": "Le calendrier date : le kill-switch news pourrait manquer une annonce à venir.",
    "dxy": "Le dollar de référence n'est plus à jour : la lecture macro par symbole est dégradée.",
    "ia": "Le dernier avis de dosage remonte à plus longtemps que prévu : le risque reste au réglage standard.",
}
_EXPLAIN_MISSING: dict[str, str] = {
    "tc": "Aucune donnée Trading Central reçue. Appuie sur « 🔄 Rafraîchir TC » : "
          "ton PC ira la chercher au prochain passage.",
    "news": "Aucun calendrier chargé : le kill-switch news ne peut PAS protéger les entrées.",
}
_DEFAULT_STALE = ("Donnée trop ancienne pour peser dans une décision : "
                  "elle est ignorée tant qu'elle n'est pas rafraîchie.")
_DEFAULT_MISSING = "Aucune donnée reçue : la source est hors ligne ou n'a jamais répondu."

_MAX_SYMBOLS = 20            # borne d'affichage (limite Telegram) — le reste est compté


# ---------------------------------------------------------------------------
# Lecture tolérante
# ---------------------------------------------------------------------------

def _path() -> str:
    return os.path.join(settings.mt5_files_dir, FILENAME)


def _int(value) -> int:
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        return 0


def _float(value):
    try:
        out = float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return None
    return out if out == out else None       # NaN écarté


def _status(value) -> str:
    s = str(value or "").strip().upper()
    return s if s in STATUS_FR else "MISSING"


def load() -> dict:
    """Le relevé complet, NORMALISÉ. Absent / JSON cassé / structure inattendue → {}.

    Rend `{"updated": int, "sources": {clé: {...}}, "symbols": {symbole: {champ: statut}}}`.
    """
    try:
        with open(_path(), "r", encoding="utf-8", errors="ignore") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}

    raw_sources = raw.get("sources")
    raw_symbols = raw.get("symbols")
    if not isinstance(raw_sources, dict):
        raw_sources = {}
    if not isinstance(raw_symbols, dict):
        raw_symbols = {}

    sources: dict[str, dict] = {}
    for key, val in raw_sources.items():
        if not isinstance(key, str) or not isinstance(val, dict):
            continue
        sources[key] = {
            "status": _status(val.get("status")),
            "age_h": _float(val.get("age_h")),
            "detail": str(val.get("detail") or "").strip(),
            "value": val.get("value"),
        }

    symbols: dict[str, dict] = {}
    for sym, val in raw_symbols.items():
        if not isinstance(sym, str) or not isinstance(val, dict):
            continue
        symbols[sym] = {str(k): _status(v) for k, v in val.items() if isinstance(k, str)}

    if not sources and not symbols:
        return {}
    return {"updated": _int(raw.get("updated")), "sources": sources, "symbols": symbols}


def updated_ts() -> int:
    """Horodatage de la dernière écriture du cerveau (0 si inconnu)."""
    return _int(load().get("updated"))


# ---------------------------------------------------------------------------
# Mise en forme
# ---------------------------------------------------------------------------

def human_age(age_h) -> str:
    """« il y a 42 min » / « il y a 8 h » / « il y a 3 j » — vide si l'âge est inconnu."""
    h = _float(age_h)
    if h is None or h < 0:
        return ""
    mins = int(round(h * 60))
    if mins < 1:
        return "à l'instant"
    if mins < 90:
        return f"il y a {mins} min"
    hours = int(round(h))
    if hours < 48:
        return f"il y a {hours} h"
    return f"il y a {hours // 24} j"


def _explain(key: str, status: str) -> str:
    if status == "STALE":
        return _EXPLAIN_STALE.get(key, _DEFAULT_STALE)
    if status == "MISSING":
        return _EXPLAIN_MISSING.get(key, _DEFAULT_MISSING)
    return ""


def _detail_of(info: dict) -> str:
    detail = str(info.get("detail") or "").strip()
    if detail:
        return detail
    value = info.get("value")
    return f"valeur {value}" if value is not None else ""


def _source_block(key: str, info: dict) -> list[str]:
    status = _status(info.get("status"))
    icon, word = STATUS_FR[status]
    label = SOURCE_LABELS.get(key, key)
    age = human_age(info.get("age_h"))
    head = f"{icon} <b>{texts.esc(label)}</b> — {word}"
    if age:
        head += f" · {age}"
    out = [head]
    detail = _detail_of(info)
    if detail:
        out.append(f"   {texts.esc(detail)}")
    why = _explain(key, status)
    if why:
        out.append(f"   <i>{texts.esc(why)}</i>")
    return out


def _symbol_line(symbol: str, fields: dict) -> str:
    parts = []
    for field, short in SYMBOL_FIELDS:
        if field in fields:
            parts.append(f"{short} {STATUS_FR[_status(fields[field])][0]}")
    if not parts:
        return f"• <b>{texts.esc(symbol)}</b> — rien de renseigné"
    return f"• <b>{texts.esc(symbol)}</b> — " + " · ".join(parts)


def _relief_line(updated: int, now: float | None) -> str:
    if not updated:
        return "Relevé du cerveau : horodatage inconnu."
    age_h = max(0.0, ((now if now is not None else time.time()) - updated) / 3600.0)
    return f"Relevé du cerveau : {human_age(age_h)}."


def render(index: dict | None, db_rows: list[dict] | None = None,
           now: float | None = None, can_refresh: bool = False) -> str:
    """Vue /sources, AÉRÉE. Le relevé fichier prime ; la base ne sert que de REPLI.

    Fonction PURE : aucun accès disque, aucun réseau — tout est passé en argument.
    """
    index = index or {}
    sources = index.get("sources") or {}
    symbols = index.get("symbols") or {}

    if not sources and not symbols:
        return _render_fallback(db_rows)

    ordered = [k for k in SOURCE_LABELS if k in sources]
    ordered += [k for k in sources if k not in SOURCE_LABELS]
    healthy = sum(1 for key in ordered if _status((sources.get(key) or {}).get("status")) == "OK")
    lines: list[str] = [
        "🩺 <b>Santé des sources</b>",
        "",
        f"<b>Flux opérationnels : {healthy}/{len(ordered)}</b>",
        _relief_line(_int(index.get("updated")), now),
        "",
    ]
    if ordered:
        lines += ["<b>Les flux</b>", ""]
        for key in ordered:
            lines += _source_block(key, sources.get(key) or {})
            lines.append("")

    if symbols:
        lines += [
            "<b>Données par marché</b>",
            "<i>✅ fraîche · 🟠 ancienne · ⏳ attend une cotation · ➖ non couverte</i>",
            "",
        ]
        for i, symbol in enumerate(sorted(symbols)):
            if i >= _MAX_SYMBOLS:
                lines.append(f"… et {len(symbols) - _MAX_SYMBOLS} autre(s) symbole(s).")
                break
            lines.append(_symbol_line(symbol, symbols[symbol] or {}))
        lines.append("")

    lines.append("<i>« Flux opérationnel » signifie disponible et frais, pas rentable. "
                 "⏳ indique généralement une pause de marché ou l'attente de la prochaine bougie; "
                 "➖ signifie que la source ne couvre pas cet instrument.</i>")
    if can_refresh:
        lines += ["", "<i>« 🔄 Rafraîchir TC » demande une vraie nouvelle collecte à ton PC "
                      "(prise en charge sous 2 minutes).</i>"]
    return "\n".join(lines).rstrip()


def _render_fallback(db_rows: list[dict] | None) -> str:
    """REPLI : dernier `source_status` capturé avec un setup Shadow (24 h)."""
    rows = [r for r in (db_rows or []) if isinstance(r, dict)]
    if not rows:
        return (
            "🩺 <b>Santé des sources</b>\n\n"
            "Aucun relevé disponible pour l'instant.\n\n"
            "Le cerveau publie <code>SOURCES_STATUS.json</code> à chaque cycle : si ce fichier "
            "manque, c'est le cerveau lui-même qui ne tourne pas (ou le partage de fichiers qui "
            "n'est pas monté).\n\n"
            "<i>Rien n'est caché ici : quand je n'ai pas la donnée, je le dis.</i>"
        )
    lines = [
        "🩺 <b>Santé des sources</b>",
        "",
        "<i>Relevé de secours : le fichier du cerveau est absent, "
        "j'affiche le dernier état capturé avec un signal (24 h).</i>",
        "",
    ]
    for row in rows:
        sources = row.get("sources")
        if isinstance(sources, str):
            # asyncpg rend souvent une colonne json/jsonb en TEXTE : on la décode ici,
            # sinon tout s'afficherait « absent » à tort.
            try:
                sources = json.loads(sources)
            except ValueError:
                sources = {}
        if not isinstance(sources, dict):
            sources = {}
        states = []
        for key, label in SOURCE_LABELS.items():
            info = sources.get(key)
            status = _status((info or {}).get("status") if isinstance(info, dict) else info)
            short = label.split(" (")[0]
            states.append(f"{short} {STATUS_FR[status][0]}")
        when = row.get("created_at")
        try:
            when = when.strftime("%d/%m %H:%M")
        except Exception:
            when = str(when) if when else "?"
        lines.append(f"• <b>{texts.esc(row.get('symbol') or '?')}</b> · {texts.esc(when)}")
        lines.append("   " + " · ".join(states))
        lines.append("")
    return "\n".join(lines).rstrip()


# ---------------------------------------------------------------------------
# Drapeau de rafraîchissement TC (contrat K3) — SEULE écriture de ce module
# ---------------------------------------------------------------------------

def tc_flag_path() -> str:
    """`<mt5_cmd_dir>/TC_REFRESH.flag` : la seule zone inscriptible du bot (tg_bridge)."""
    return os.path.join(settings.mt5_cmd_dir, TC_FLAG_FILENAME)


def request_tc_refresh(now: float | None = None) -> tuple[bool, str]:
    """Pose le drapeau (epoch) lu par le veilleur du PC. Ne lève JAMAIS : (ok, message)."""
    ts = int(now if now is not None else time.time())
    path = tc_flag_path()
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="ascii", newline="\n") as f:
            f.write(f"{ts}\n")
        os.replace(tmp, path)
    except OSError as exc:
        try:
            os.remove(tmp)
        except OSError:
            pass
        return False, (
            f"❌ Impossible d'enregistrer la demande ({type(exc).__name__}).\n\n"
            "Le dossier de commande n'est pas accessible (montage tg_bridge absent ?). "
            "Rien n'a été envoyé — réessaie plus tard."
        )
    return True, (
        "🔄 <b>Demande envoyée.</b>\n\n"
        "Ton PC lancera une vraie nouvelle collecte sous 2 minutes, même si une collecte "
        "récente existe déjà. Le relevé se mettra ensuite à jour tout seul.\n\n"
        "<i>Si ton PC est éteint, la demande attendra qu'il se rallume.</i>"
    )
