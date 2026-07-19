"""Contexte marché pour le brief : calendrier éco + état du compte, lus sur le pont MT5 (LECTURE SEULE).

Inspiré du projet ROMÉO de l'utilisateur (briefs modulaires « pourquoi c'est important / quoi
faire ») — sans copier : ici les sources sont celles d'OMNI (NEWS_CAL.csv du kill-switch news,
ACCT.txt écrit par l'EA, fh_news en base). Parseurs PURS, testables sans fichier ni réseau.
"""
from __future__ import annotations

import datetime as dt
import os

CURRENCY_FR = {
    "USD": "le dollar américain",
    "EUR": "l'euro",
    "GBP": "la livre sterling",
    "JPY": "le yen",
    "AUD": "le dollar australien",
    "NZD": "le dollar néo-zélandais",
    "CAD": "le dollar canadien",
    "CHF": "le franc suisse",
    "CNY": "le yuan chinois",
    "XAU": "l'or",
}

DAY_FR = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def parse_news_cal(text: str, now: dt.datetime, horizon_hours: int = 48) -> list[dict]:
    """Parse NEWS_CAL.csv (`iso_utc;impact;currency`) → événements À VENIR dans l'horizon.

    Retourne [{when, day_fr, impact, currency, currency_fr}] triés par date, dédupliqués
    (le fichier répète une ligne par période du même événement)."""
    out: list[dict] = []
    seen: set[tuple] = set()
    horizon = now + dt.timedelta(hours=horizon_hours)
    for line in (text or "").splitlines():
        parts = line.strip().split(";")
        if len(parts) < 3 or parts[0].lower().startswith("iso"):
            continue
        try:
            when = dt.datetime.fromisoformat(parts[0])
        except ValueError:
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=dt.timezone.utc)
        if not (now <= when <= horizon):
            continue
        impact = parts[1].strip().upper()
        currency = parts[2].strip().upper()
        key = (when, impact, currency)
        if key in seen:
            continue
        seen.add(key)
        out.append({
            "when": when,
            "day_fr": DAY_FR[when.weekday()],
            "impact": impact,
            "currency": currency,
            "currency_fr": CURRENCY_FR.get(currency, currency),
        })
    out.sort(key=lambda e: e["when"])
    return out


def summarize_events_fr(events: list[dict], max_lines: int = 4) -> list[str]:
    """Phrases QUALITATIVES (sans aucun chiffre) : « des annonces à fort impact attendent
    le dollar américain lundi »."""
    by_key: dict[tuple, int] = {}
    for e in events:
        by_key[(e["day_fr"], e["currency_fr"], e["impact"])] = \
            by_key.get((e["day_fr"], e["currency_fr"], e["impact"]), 0) + 1
    lines: list[str] = []
    for (day, cur, impact), _n in list(by_key.items())[: max_lines]:
        force = "à fort impact" if impact == "HIGH" else "d'importance moyenne"
        lines.append(f"des annonces {force} attendent {cur} {day}")
    return lines


def parse_acct(text: str) -> dict:
    """Parse ACCT.txt (`k=v|k=v|...`) écrit par l'EA. Valeurs texte, conversion à la charge
    de l'appelant (parseur tolérant : lignes/champs cassés ignorés)."""
    out: dict = {}
    for part in (text or "").replace("\n", "|").split("|"):
        if "=" in part:
            k, _, v = part.partition("=")
            out[k.strip()] = v.strip()
    return out


def account_story_fr(acct: dict) -> str:
    """État du compte en UNE phrase qualitative sans chiffres (pour le brief vocal)."""
    if not acct:
        return ""
    try:
        equity = float(acct.get("equity") or 0)
        balance = float(acct.get("balance") or 0)
        zpending = int(float(acct.get("zpending") or 0))
        zpos = int(float(acct.get("zpos") or 0))
        day = float(acct.get("zday_profit") or 0) - float(acct.get("zday_loss") or 0)
    except ValueError:
        return ""
    if balance <= 0:
        return ""
    drift = (equity - balance) / balance
    if abs(drift) < 0.002 and abs(day) < 0.01:
        health = "le compte démo est quasiment à l'équilibre, sans stress"
    elif drift > 0:
        health = "le compte démo respire légèrement au-dessus de son point de départ"
    else:
        health = "le compte démo est légèrement en retrait, dans les limites prévues"
    pos_txt = ("aucune position n'est ouverte" if zpos <= 0
               else "des positions du moteur zone sont ouvertes et surveillées")
    pend_txt = ("aucun ordre n'attend" if zpending <= 0
                else "des ordres limite attendent sagement leur prix dans leurs zones")
    return f"{health} ; {pos_txt} et {pend_txt}"


def read_file(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except OSError:
        return ""


def load_context(files_dir: str, now: dt.datetime | None = None) -> dict:
    """Charge calendrier + compte depuis le volume MT5 (partie montée en LECTURE SEULE —
    la seule zone inscriptible du bot est le sous-dossier de commande tg_bridge, à part).
    Robuste : dict vide si absent."""
    now = now or dt.datetime.now(dt.timezone.utc)
    events = parse_news_cal(read_file(os.path.join(files_dir, "NEWS_CAL.csv")), now)
    acct = parse_acct(read_file(os.path.join(files_dir, "ACCT.txt")))
    return {"events": events, "acct": acct}
