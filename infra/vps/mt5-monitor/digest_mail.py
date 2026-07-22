#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""digest_mail.py — LE rapport quotidien OMNI. UN SEUL MAIL, propre.

Remplace digest_html.sh (« [Trading] ») + digest_shadow.sh (« [OMNI SHADOW] ») + digest.sh (mort).
Constats corrigés (enquête 2026-07-20) :
  - aucun en-tête Date: ni Message-ID:  -> Gmail affichait les mails dans le désordre ;
  - lignes HTML jusqu'à 5889 octets (> 998 = violation RFC 5322) -> le relais coupait au milieu
    des balises (« trucs vilains ») ; ici tout le corps passe en quoted-printable (lignes <= 76) ;
  - fins de ligne mixtes (en-têtes CRLF, corps LF) -> smtplib + policy.SMTP normalisent en CRLF ;
  - sujet non encodé -> EmailMessage encode en RFC 2047 automatiquement ;
  - 2 à 8 mails/jour dont deux à la MÊME seconde, l'un sur forward_trades (ancien flux) et l'autre
    sur omni_setups -> UN envoi quotidien (07:10 UTC), hebdo/mensuel = SECTIONS du même mail ;
  - « drawdown 116.9 % » impossible (formule sur un capital codé en dur DEP=1000) -> drawdown
    calculé sur l'ÉQUITÉ RÉELLE (ACCT.txt + omni_trades) et « non calculable » si la donnée manque.

Aucun secret dans ce fichier : tout vient de l'environnement (mêmes variables que monitor.env,
que le cron source déjà via cron_notify.sh / l'appel `set -a . monitor.env`).

Usage :
  digest_mail.py                      envoie le rapport du jour
  digest_mail.py --dry-run --out F    écrit le message COMPLET (en-têtes + corps) dans F, sans envoyer
  digest_mail.py --date 2026-07-19    force la date du rapport (rattrapage)
  digest_mail.py --force-weekly --force-monthly   force les sections longues (test)
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import shutil
import smtplib
import subprocess
import sys
from email.message import EmailMessage
from email.utils import format_datetime, make_msgid

for _s in (sys.stdout, sys.stderr):              # cron n'a pas de locale : accents lisibles
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ---------------------------------------------------------------- configuration (environnement)

def _load_env_file(path: str) -> None:
    """Charge KEY=VALUE depuis monitor.env SANS écraser l'environnement déjà fourni.

    Nécessaire parce que cron_notify.sh source monitor.env dans SON shell sans exporter :
    un enfant python ne verrait rien. Aucun secret n'est écrit ici, seulement lu depuis le
    fichier qui vit hors dépôt (/opt/mt5-monitor/monitor.env, chmod 600).
    """
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
    except OSError:
        return
    for raw in content.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        key, _, val = line.partition("=")
        key = key.strip()
        if not key or key in os.environ:
            continue
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        os.environ[key] = val


_load_env_file(os.environ.get(
    "MONITOR_ENV",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "monitor.env")))

COMMON_DIR = os.environ.get(
    # 22/07 : nom DISTINCT par contexte. Ce script lit les fichiers depuis l'HÔTE (chemin du volume
    # docker) → MT5_COMMON_DIR_HOST. Les scripts qui lisent via `docker exec` utilisent, eux,
    # MT5_COMMON_DIR_CONTAINER. Une seule variable partagée était une mine : la définir globalement
    # aurait donné à un des deux groupes un chemin inexistant, en silence.
    "MT5_COMMON_DIR_HOST",
    "/var/lib/docker/volumes/metatrader-5-umed_mt5-config/_data/.wine/drive_c/users/abc"
    "/AppData/Roaming/MetaQuotes/Terminal/Common/Files",
)
PG_CONTAINER = os.environ.get("PG_CONTAINER", "trading-pg-db-1")
PG_USER = os.environ.get("PG_USER", "trading")
PG_DB = os.environ.get("PG_DB", "trading")
EVENT_LOG = os.environ.get("CRON_EVENT_LOG", "/var/log/mt5-cron-events.log")
MT5_CONTAINER = os.environ.get("MT5_CONTAINER", "metatrader-5-umed-mt5-1")
OMNI_CONTAINERS = [c for c in os.environ.get(
    "OMNI_CONTAINERS", "omni-strategy omni-telegram-bot trading-pg-db-1 " + MT5_CONTAINER).split() if c]

SMTP_HOST = os.environ.get("SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "465") or 465)
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASS = os.environ.get("SMTP_PASS", "")
SMTP_TO = os.environ.get("SMTP_TO", "")
SMTP_FROM = os.environ.get("SMTP_FROM", "") or SMTP_USER
SMTP_REPLY_TO = os.environ.get("SMTP_REPLY_TO", "") or SMTP_FROM
SMTP_FROM_NAME = os.environ.get("SMTP_FROM_NAME", "OMNI")
SMTP_TIMEOUT = int(os.environ.get("SMTP_TIMEOUT", "45") or 45)

MAX_CLOSED_TRADES = int(os.environ.get("MAIL_MAX_CLOSED_TRADES", "10") or 10)
MAX_ZONES = int(os.environ.get("MAIL_MAX_ZONES", "25") or 25)

# ---------------------------------------------------------------- traductions honnêtes

BLOCK_FR = {
    "BLOCK_ACCOUNT_EXPOSURE": "le risque déjà engagé sur le compte atteint le plafond : aucune "
                              "nouvelle position tant qu'un ordre n'est pas clos ou annulé",
    "BLOCK_EXPOSURE": "risque cumulé du moteur Zone déjà au plafond",
    "BLOCK_CLUSTER": "trop de positions corrélées en même temps (plafond de grappe)",
    "BLOCK_CORRELATED": "un instrument trop corrélé est déjà en position",
    "BLOCK_DAILY_LOSS": "perte du jour au plafond : le compte est mis au repos jusqu'à demain",
    "BLOCK_DAILY_TARGET": "objectif du jour atteint : on arrête d'engager du risque",
    "BLOCK_LOSS_STREAK": "série de pertes consécutives : pause de sécurité",
    "BLOCK_DRAWDOWN": "baisse du compte trop forte depuis le sommet",
    "BLOCK_MAX_TRADES": "nombre maximum de trades atteint",
    "BLOCK_POSITION_OPEN": "une position est déjà ouverte sur cet instrument",
    "BLOCK_MTF_CONTRA": "les unités de temps ne sont pas d'accord (biais contraire)",
    "BLOCK_NO_OB": "pas de zone d'intérêt exploitable dans le contexte",
    "BLOCK_MARKET_CLOSED": "marché fermé",
    "BLOCK_NEWS": "annonce économique dans la fenêtre de sécurité",
    "BLOCK_NEWS_STALE": "calendrier économique périmé : par prudence, on n'engage rien",
    "OBS_SIGNAL": "signal observé (shadow, aucun ordre)",
    "DIAG_NO_ORDER": "plan calculé, ordre volontairement non posé",
    "NO_SIGNAL": "aucun signal sur la bougie",
    "OBS_LOT_OR_MARGIN": "lot ou marge théorique impossible",
    "OBS_INVALID_PLAN": "plan théorique invalide",
}

HORIZON_FR = {"H4": "swing", "H1": "day trading", "M15": "intraday", "D1": "structurel"}


def block_fr(code: str) -> str:
    """Traduit un code de blocage en français lisible (jamais BLOCK_ACCOUNT_EXPOSURE brut)."""
    code = (code or "").strip()
    if not code:
        return "aucun blocage"
    if code in BLOCK_FR:
        return BLOCK_FR[code]
    if code.startswith("BLOCK_NEWS_"):
        return f"annonce économique proche sur {code[len('BLOCK_NEWS_'):]}"
    if code.startswith("BLOCK_OF_"):
        return f"order flow indisponible ou périmé ({code[len('BLOCK_OF_'):].lower()})"
    if code.startswith("BLOCK_LTF_"):
        return f"bougies M15 indisponibles ou périmées ({code[len('BLOCK_LTF_'):].lower()})"
    if code.startswith("BLOCK_"):
        return code[len("BLOCK_"):].replace("_", " ").lower()
    return code


def horizon_fr(tf: str, meta_horizon: str = "") -> str:
    if meta_horizon:
        return meta_horizon
    return HORIZON_FR.get((tf or "").upper(), tf or "?")


def stars_txt(n) -> str:
    try:
        n = int(n)
    except (TypeError, ValueError):
        return "—"
    if n <= 0:
        return "standard (0)"
    return ("★" * min(n, 5)) + f" ({n})"


# ---------------------------------------------------------------- petites briques de lecture

def read_text(path: str, limit: int = 400_000) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read(limit)
    except OSError:
        return ""


def file_age_h(path: str):
    try:
        return (dt.datetime.now().timestamp() - os.path.getmtime(path)) / 3600.0
    except OSError:
        return None


def parse_kv(line: str) -> dict:
    """`a=1|b=2` -> dict."""
    out = {}
    for chunk in (line or "").strip().split("|"):
        if "=" in chunk:
            k, _, v = chunk.partition("=")
            out[k.strip()] = v.strip()
    return out


def fnum(v, default=None):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return default


def pg(query: str) -> list[list[str]]:
    """psql via docker exec (même chemin que les scripts .sh existants). [] si indisponible."""
    try:
        res = subprocess.run(
            ["docker", "exec", "-i", PG_CONTAINER, "psql", "-U", PG_USER, "-d", PG_DB,
             "-tAF|", "-c", query],
            capture_output=True, text=True, timeout=90)
    except (OSError, subprocess.SubprocessError):
        return []
    if res.returncode != 0:
        return []
    rows = []
    for line in res.stdout.splitlines():
        if line.strip() == "":
            continue
        rows.append(line.split("|"))
    return rows


def pg_alive() -> bool:
    return bool(pg("SELECT 1;"))


# ---------------------------------------------------------------- sources OMNI

def read_acct() -> dict:
    """ACCT.txt : équité/solde RÉELS écrits par l'EA (~15 s). Jamais de capital codé en dur."""
    raw = read_text(os.path.join(COMMON_DIR, "ACCT.txt"), 4096)
    d = parse_kv(raw)
    d["_age_h"] = file_age_h(os.path.join(COMMON_DIR, "ACCT.txt"))
    d["_raw"] = raw.strip()
    return d


def read_positions() -> dict:
    """TG_POS.txt (photo EA) : positions et ordres en attente RÉELS, avec tickets."""
    out = {"ts": None, "positions": [], "pendings": [], "totals": None,
           "age_h": file_age_h(os.path.join(COMMON_DIR, "TG_POS.txt"))}
    for line in read_text(os.path.join(COMMON_DIR, "TG_POS.txt"), 200_000).splitlines():
        p = line.strip().split(";")
        if not p or not p[0]:
            continue
        try:
            if p[0] == "T" and len(p) >= 2:
                out["ts"] = int(float(p[1]))
            elif p[0] == "P" and len(p) >= 9:
                out["positions"].append({
                    "ticket": p[1], "symbol": p[2], "dir": p[3], "lot": p[4], "entry": p[5],
                    "sl": p[6], "tp": p[7], "profit": p[8],
                    "origin": p[9] if len(p) > 9 else "?",
                    "opened": p[10] if len(p) > 10 else "",
                    "comment": p[11] if len(p) > 11 else ""})
            elif p[0] == "O" and len(p) >= 8:
                out["pendings"].append({
                    "ticket": p[1], "symbol": p[2], "type": p[3], "lot": p[4], "price": p[5],
                    "sl": p[6], "tp": p[7], "origin": p[8] if len(p) > 8 else "?"})
            elif p[0] == "A" and len(p) >= 4:
                out["totals"] = {"equity": p[1], "balance": p[2], "floating": p[3]}
        except (IndexError, ValueError):
            continue
    return out


def read_signals_index() -> dict:
    raw = read_text(os.path.join(COMMON_DIR, "SIGNALS_INDEX.json"), 2_000_000)
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def read_pois() -> list[dict]:
    """POI_<SYM>.txt : une ligne par zone armée, avec le champ block= (raison de non-prise)."""
    out = []
    try:
        names = sorted(n for n in os.listdir(COMMON_DIR)
                       if n.startswith("POI_") and n.endswith(".txt"))
    except OSError:
        return out
    for name in names:
        sym = name[len("POI_"):-len(".txt")]
        for line in read_text(os.path.join(COMMON_DIR, name), 200_000).splitlines():
            if not line.strip():
                continue
            d = parse_kv(line)
            if not d:
                continue
            d["symbol"] = sym
            out.append(d)
    return out


def read_zone_live() -> str:
    raw = read_text(os.path.join(COMMON_DIR, "ZONE_LIVE.txt"), 4096).strip()
    return raw


# ---------------------------------------------------------------- verdict et drawdown honnêtes

def money(v, suffix=" $"):
    f = fnum(v)
    return "non disponible" if f is None else f"{f:,.2f}".replace(",", " ") + suffix


def compute_drawdown(equity_now, closed_rows) -> tuple[str, str]:
    """Drawdown MAXIMUM sur l'équité RÉELLE reconstruite.

    Courbe : équité actuelle - somme des profits postérieurs -> équité avant chaque trade.
    Un drawdown > 100 % est impossible : si le calcul le produit, c'est que la donnée est
    incohérente -> on renvoie « non calculable » plutôt qu'un chiffre faux (constat 116.9 %).
    Retourne (valeur affichable, explication courte).
    """
    if equity_now is None:
        return "non calculable", "équité réelle absente (ACCT.txt illisible)"
    profits = []
    for r in closed_rows:
        p = fnum(r.get("profit"))
        if p is not None:
            profits.append(p)
    if not profits:
        return "non calculable", "aucun trade fermé enregistré sur la période"
    start = equity_now - sum(profits)
    if start <= 0:
        return "non calculable", "équité de départ reconstruite <= 0 (historique incomplet)"
    eq, peak, worst = start, start, 0.0
    # reversed() : closed_trades() rend les lignes ORDER BY closed_at DESC — la courbe d'équité
    # doit se parcourir en ordre CHRONOLOGIQUE, sinon le drawdown maximum mesuré est faux
    # (corrigé 21/07 ; la somme, elle, ne dépendait pas de l'ordre).
    for p in reversed(profits):
        eq += p
        peak = max(peak, eq)
        if peak > 0:
            worst = max(worst, (peak - eq) / peak * 100.0)
    if worst < 0 or worst > 100:
        return "non calculable", "série d'équité incohérente (dépôts/retraits non tracés)"
    return f"{worst:.2f} %", f"sur {len(profits)} trades fermés, équité de départ {money(start)}"


def verdict_line(net_r, net_money, n_trades) -> str:
    if n_trades == 0:
        return "aucun trade fermé"
    if net_money is None:
        return f"{n_trades} trade(s) fermé(s)"
    if net_money > 0:
        return f"+{net_money:.2f} $"
    if net_money < 0:
        return f"{net_money:.2f} $"
    return "à l'équilibre"


# ---------------------------------------------------------------- collecte des sections

def closed_trades(interval: str) -> list[dict]:
    rows = pg(
        "SELECT position_id, symbol, dir, entry, exit_price, lot, profit, result_r, status, "
        "to_char(opened_at,'YYYY-MM-DD HH24:MI'), to_char(closed_at,'YYYY-MM-DD HH24:MI'), "
        "coalesce(setup_id,'') "
        f"FROM omni_trades WHERE closed_at >= now() - interval '{interval}' "
        "ORDER BY closed_at DESC;")
    out = []
    for r in rows:
        r = r + [""] * (12 - len(r))
        out.append({"position_id": r[0], "symbol": r[1], "dir": r[2], "entry": r[3],
                    "exit": r[4], "lot": r[5], "profit": r[6], "result_r": r[7],
                    "status": r[8], "opened": r[9], "closed": r[10], "setup_id": r[11]})
    return out


def period_stats(rows: list[dict]) -> dict:
    profits = [fnum(r.get("profit"), 0.0) or 0.0 for r in rows]
    rs = [fnum(r.get("result_r")) for r in rows]
    rs = [x for x in rs if x is not None]
    wins = [p for p in profits if p > 0]
    losses = [p for p in profits if p < 0]
    gross_loss = -sum(losses)
    pf = (sum(wins) / gross_loss) if gross_loss > 0 else None
    return {"n": len(rows), "net": sum(profits) if profits else 0.0,
            "net_r": sum(rs) if rs else None, "wins": len(wins), "losses": len(losses),
            "pf": pf,
            "winrate": (len(wins) / len(rows) * 100.0) if rows else None}


def measurement_rows(interval: str) -> list[list[str]]:
    """La mesure en cours : moteurs/variantes shadow (omni_setups), sans promesse."""
    return pg(
        "SELECT coalesce(tag,'?'), count(*), "
        "count(*) FILTER (WHERE result_r IS NOT NULL), "
        "count(*) FILTER (WHERE result_r > 0), "
        "coalesce(round(avg(result_r)::numeric,3)::text,'n/a'), "
        "coalesce(round(sum(result_r)::numeric,3)::text,'n/a'), "
        "coalesce(round((sum(result_r) FILTER (WHERE result_r>0) / "
        " nullif(-sum(result_r) FILTER (WHERE result_r<0),0))::numeric,2)::text,'n/a') "
        f"FROM omni_setups WHERE coalesce(signal_dt, created_at) >= now() - interval '{interval}' "
        "GROUP BY 1 ORDER BY count(*) DESC;")


def blocked_rows(interval: str) -> list[list[str]]:
    return pg(
        "SELECT coalesce(nullif(guard_reason,''),'(aucun)'), count(*) "
        f"FROM omni_setups WHERE coalesce(signal_dt, created_at) >= now() - interval '{interval}' "
        "GROUP BY 1 ORDER BY count(*) DESC;")


def cron_health(hours: int = 26) -> tuple[list[list[str]], int]:
    """Dernier état de chaque job cron (via /var/log/mt5-cron-events.log de cron_notify.sh)."""
    now = dt.datetime.now().timestamp()
    latest: dict[str, tuple[float, str, str]] = {}
    fails = 0
    for line in read_text(EVENT_LOG, 3_000_000).splitlines()[-4000:]:
        parts = line.split("\t")
        if len(parts) < 5:
            continue
        try:
            ts = float(parts[0])
        except ValueError:
            continue
        if now - ts > hours * 3600:
            continue
        label, status, rc = parts[2], parts[3], parts[4]
        prev = latest.get(label)
        if prev is None or ts > prev[0]:
            latest[label] = (ts, status, rc)
    rows = []
    for label, (ts, status, rc) in sorted(latest.items()):
        age_min = (now - ts) / 60.0
        if status != "OK":
            fails += 1
        rows.append([label, status, rc, f"il y a {age_min:.0f} min"])
    return rows, fails


def containers_health() -> list[list[str]]:
    try:
        res = subprocess.run(["docker", "ps", "--format", "{{.Names}}\t{{.Status}}"],
                             capture_output=True, text=True, timeout=45)
        running = dict(l.split("\t", 1) for l in res.stdout.splitlines() if "\t" in l)
    except (OSError, subprocess.SubprocessError, ValueError):
        return [["docker", "indisponible", ""]]
    rows = []
    for name in OMNI_CONTAINERS:
        st = running.get(name)
        rows.append([name, "en marche" if st else "ARRÊTÉ", st or "—"])
    return rows


def disk_usage() -> tuple[int | None, str]:
    try:
        total, used, free = shutil.disk_usage("/")
    except (OSError, ValueError):
        return None, "non mesurable"
    if total <= 0:
        return None, "non mesurable"
    used_pct = int(round(used / total * 100))
    return used_pct, f"{used_pct} % utilisé, {free / 1e9:.1f} Go libres"


def bars_freshness() -> list[list[str]]:
    """Fraîcheur des bougies exportées par l'EA, par symbole et par unité de temps."""
    try:
        names = [n for n in os.listdir(COMMON_DIR)
                 if n.startswith("BARS_") and n.endswith(".csv")]
    except OSError:
        return []
    seuils = {"M15": 1.0, "H1": 3.0, "H4": 9.0, "D1": 30.0}
    rows = []
    for n in sorted(names):
        m = re.match(r"^BARS_(.+)_(M15|H1|H4|D1)\.csv$", n)
        if not m:
            continue
        sym, tf = m.group(1), m.group(2)
        age = file_age_h(os.path.join(COMMON_DIR, n))
        if age is None:
            continue
        if age > seuils.get(tf, 9.0):
            rows.append([sym, tf, f"{age:.1f} h", "PÉRIMÉ"])
    return rows


# ---------------------------------------------------------------- modèle de rendu (texte + HTML)

class Block:
    def __init__(self, title, lead=None, lines=None, head=None, rows=None, note=None):
        self.title = title
        self.lead = lead
        self.lines = lines or []
        self.head = head
        self.rows = rows or []
        self.note = note


def render_text(subject_title: str, blocks: list[Block]) -> str:
    out = [subject_title, "=" * min(len(subject_title), 72), ""]
    for b in blocks:
        out.append(b.title.upper())
        out.append("-" * min(len(b.title), 72))
        if b.lead:
            out.append(b.lead)
        for line in b.lines:
            out.append(f"  - {line}")
        if b.head and b.rows:
            out.append("  " + " | ".join(b.head))
            for r in b.rows:
                out.append("  " + " | ".join(str(c) for c in r))
        elif b.head and not b.rows:
            out.append("  (rien sur la période)")
        if b.note:
            out.append(f"  ({b.note})")
        out.append("")
    out.append("OMNI — mesure honnête, démo. Rien ici n'est une promesse de gain.")
    return "\n".join(out) + "\n"


CSS = (
    "body{font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;"
    "font-size:15px;color:#1a1a1a;background:#f6f7f9;margin:0;padding:16px}"
    ".w{max-width:760px;margin:0 auto;background:#fff;border-radius:10px;padding:20px}"
    "h1{font-size:19px;margin:0 0 4px}"
    "h2{font-size:15px;margin:26px 0 8px;padding-bottom:5px;border-bottom:2px solid #e6e8ec}"
    "p{margin:6px 0;line-height:1.5}"
    "ul{margin:6px 0 6px 18px;padding:0}li{margin:3px 0;line-height:1.5}"
    "table{border-collapse:collapse;width:100%;margin:8px 0;font-size:13px}"
    "th,td{border:1px solid #e0e3e8;padding:5px 7px;text-align:left}"
    "th{background:#f0f2f5}"
    ".sub{color:#666;font-size:12px;margin:0 0 14px}"
    ".note{color:#666;font-size:12px;font-style:italic}"
    ".foot{color:#888;font-size:12px;margin-top:24px;border-top:1px solid #e6e8ec;padding-top:10px}"
)


def render_html(subject_title: str, subtitle: str, blocks: list[Block]) -> str:
    e = html.escape
    parts = ["<div class=\"w\">", f"<h1>{e(subject_title)}</h1>",
             f"<p class=\"sub\">{e(subtitle)}</p>"]
    for b in blocks:
        parts.append(f"<h2>{e(b.title)}</h2>")
        if b.lead:
            parts.append(f"<p>{e(b.lead)}</p>")
        if b.lines:
            parts.append("<ul>")
            for line in b.lines:
                parts.append(f"<li>{e(str(line))}</li>")
            parts.append("</ul>")
        if b.head:
            if b.rows:
                parts.append("<table><tr>"
                             + "".join(f"<th>{e(str(h))}</th>" for h in b.head) + "</tr>")
                for r in b.rows:
                    parts.append("<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in r) + "</tr>")
                parts.append("</table>")
            else:
                parts.append("<p>(rien sur la période)</p>")
        if b.note:
            parts.append(f"<p class=\"note\">{e(b.note)}</p>")
    parts.append("<p class=\"foot\">OMNI — mesure honnête, compte démo. "
                 "Aucune ligne de ce rapport n'est une promesse de gain.</p>")
    parts.append("</div>")
    # Une balise par ligne : même sans quoted-printable, aucune ligne ne s'approche des 998 octets.
    body = "\n".join(parts)
    return f"<html><head><meta charset=\"utf-8\"><style>\n{CSS}\n</style></head>\n<body>\n{body}\n</body></html>"


# ---------------------------------------------------------------- construction du rapport

def build_report(today: dt.date, with_weekly: bool, with_monthly: bool) -> tuple[str, str, list[Block]]:
    acct = read_acct()
    pos = read_positions()
    equity = fnum(acct.get("equity"))
    balance = fnum(acct.get("balance"))
    if equity is None and pos.get("totals"):
        equity = fnum(pos["totals"].get("equity"))
    if balance is None and pos.get("totals"):
        balance = fnum(pos["totals"].get("balance"))

    db_ok = pg_alive()
    day_rows = closed_trades("1 day") if db_ok else []
    day = period_stats(day_rows)
    all_rows = closed_trades("10 years") if db_ok else []
    dd, dd_why = compute_drawdown(equity, all_rows)

    blocks: list[Block] = []

    # 1) verdict du jour, chiffres RÉELS du compte
    lead = (f"Résultat du jour : {verdict_line(day['net_r'], day['net'], day['n'])}"
            f" sur {day['n']} trade(s) fermé(s).")
    lines = [
        f"Équité réelle : {money(equity)} — solde : {money(balance)}"
        + (f" (ACCT.txt vieux de {acct['_age_h']:.1f} h)" if (acct.get("_age_h") or 0) > 1 else ""),
    ]
    if day["n"]:
        lines.append(f"Gagnants {day['wins']} / perdants {day['losses']}"
                     + (f" — taux de réussite {day['winrate']:.0f} %" if day["winrate"] is not None else ""))
        if day["net_r"] is not None:
            lines.append(f"Somme des R du jour : {day['net_r']:+.2f} R")
        if day["pf"] is not None:
            lines.append(f"Facteur de profit du jour : {day['pf']:.2f}")
    day_loss = fnum(acct.get("day_loss_pct"))
    day_profit = fnum(acct.get("day_profit_pct"))
    if day_loss is not None or day_profit is not None:
        lines.append(f"Compteurs EA du jour : perte {day_loss if day_loss is not None else '?'} %, "
                     f"gain {day_profit if day_profit is not None else '?'} %")
    lines.append(f"Drawdown maximum mesuré : {dd} ({dd_why})")
    zl = read_zone_live()
    if zl:
        lines.append(f"État du feu vert (ZONE_LIVE) : {zl}")
    blocks.append(Block("1. Verdict du jour", lead=lead, lines=lines,
                        note="Équité et solde lus dans ACCT.txt / omni_trades — aucun capital codé en dur."))

    # 2) trades fermés (10 max)
    head = ["Fermé (UTC)", "Symbole", "Sens", "Lot", "Entrée", "Sortie", "R", "Profit $", "Statut"]
    rows = [[t["closed"], t["symbol"], t["dir"], t["lot"], t["entry"], t["exit"],
             t["result_r"] or "—", t["profit"] or "—", t["status"]] for t in day_rows[:MAX_CLOSED_TRADES]]
    note = None
    if len(day_rows) > MAX_CLOSED_TRADES:
        note = f"{len(day_rows) - MAX_CLOSED_TRADES} trade(s) supplémentaire(s) non listé(s)."
    if not db_ok:
        note = "Base de données indisponible : liste non lisible ce matin."
    blocks.append(Block("2. Trades fermés (24 h)", head=head, rows=rows, note=note))

    # 3) ce qui est en cours
    lines = []
    if pos.get("age_h") is not None and pos["age_h"] > 0.25:
        lines.append(f"Attention : la photo TG_POS.txt date de {pos['age_h']:.1f} h "
                     "(l'EA l'écrit normalement toutes les ~15 s).")
    p_head = ["Type", "Ticket", "Symbole", "Sens", "Lot", "Prix", "SL", "TP", "Origine"]
    p_rows = [["position", p["ticket"], p["symbol"], p["dir"], p["lot"], p["entry"],
               p["sl"], p["tp"], p["origin"]] for p in pos["positions"]]
    p_rows += [["ordre en attente", o["ticket"], o["symbol"], o["type"], o["lot"], o["price"],
                o["sl"], o["tp"], o["origin"]] for o in pos["pendings"]]
    blocks.append(Block("3. Ce qui est en cours", lead=(
        f"{len(pos['positions'])} position(s) ouverte(s), {len(pos['pendings'])} ordre(s) en attente."),
        lines=lines, head=p_head, rows=p_rows))

    # 4) zones armées du jour, étoiles et horizon
    idx = read_signals_index()
    sig = idx.get("signals") if isinstance(idx.get("signals"), dict) else {}
    z_head = ["Symbole", "Sens", "UT", "Horizon", "Étoiles", "Entrée", "SL", "TP", "Zone"]
    z_rows = []
    for sid, s in list(sig.items())[:MAX_ZONES]:
        if not isinstance(s, dict):
            continue
        z_rows.append([s.get("symbol", "?"), s.get("side", s.get("dir", "?")), s.get("tf", "?"),
                       horizon_fr(s.get("tf", ""), s.get("horizon", "")), stars_txt(s.get("stars")),
                       s.get("entry", "—"), s.get("sl", "—"), s.get("tp", "—"),
                       (s.get("zone_id") or "")[:56]])
    z_note = ("Étoiles 0-based : 0 = standard, 5 = très rare. Une étoile n'est pas une promesse, "
              "c'est un repère de rareté mesuré.")
    blocks.append(Block("4. Zones armées", lead=f"{len(sig)} zone(s) armée(s) dans SIGNALS_INDEX.json.",
                        head=z_head, rows=z_rows, note=z_note))

    # 5) pourquoi rien n'a été pris (français)
    reasons: dict[str, int] = {}
    for poi in read_pois():
        code = (poi.get("block") or "").strip()
        if code:
            reasons[code] = reasons.get(code, 0) + 1
    for r in blocked_rows("1 day"):
        if len(r) < 2:
            continue
        code = r[0]
        if code in ("(aucun)", ""):
            continue
        try:
            reasons[code] = reasons.get(code, 0) + int(r[1])
        except ValueError:
            continue
    r_head = ["Raison (en clair)", "Occurrences", "Code technique"]
    r_rows = [[block_fr(c), n, c] for c, n in sorted(reasons.items(), key=lambda kv: -kv[1])]
    lead5 = ("Aucun blocage relevé sur la période." if not r_rows
             else "Ce qui a empêché de prendre des zones valides :")
    blocks.append(Block("5. Pourquoi rien n'a été pris", lead=lead5, head=r_head, rows=r_rows))

    # 6) la mesure en cours (moteurs / variantes shadow)
    m_head = ["Moteur / variante", "Signaux", "Résolus", "Gagnants", "R moyen", "R cumulé", "PF"]
    m_rows = measurement_rows("7 days") if db_ok else []
    m_note = ("Shadow démo : ces briques sont MESURÉES, pas promues. Le PF système plafonne "
              "honnêtement autour de 1.16 ; au-dessus, c'est du surajustement.")
    blocks.append(Block("6. La mesure en cours (7 jours)", head=m_head, rows=m_rows, note=m_note))

    # 7) santé du système
    h_lines = []
    used_pct, disk_txt = disk_usage()
    h_lines.append(f"Disque / : {disk_txt}" + ("  — ATTENTION, seuil 85 % dépassé"
                                               if used_pct is not None and used_pct >= 85 else ""))
    h_lines.append("Base de données trading : " + ("accessible" if db_ok else "INACCESSIBLE"))
    stale = bars_freshness()
    if stale:
        h_lines.append("Bougies périmées : " + ", ".join(f"{s[0]} {s[1]} ({s[2]})" for s in stale[:12]))
    else:
        h_lines.append("Bougies : toutes fraîches (ou marché fermé)")
    for name, sfile, seuil in (("SIGNALS_INDEX.json", "SIGNALS_INDEX.json", 2.0),
                               ("NEWS_CAL.csv", "NEWS_CAL.csv", 12.0)):
        age = file_age_h(os.path.join(COMMON_DIR, sfile))
        if age is None:
            h_lines.append(f"{name} : absent")
        else:
            h_lines.append(f"{name} : {age:.1f} h" + ("  — PÉRIMÉ" if age > seuil else ""))
    c_head = ["Conteneur", "État", "Détail"]
    c_rows = containers_health()
    cron_rows, cron_fails = cron_health()
    if cron_fails:
        h_lines.append(f"{cron_fails} job(s) cron en échec sur les dernières 26 h (voir tableau)")
    blocks.append(Block("7. Santé du système", lines=h_lines, head=c_head, rows=c_rows))
    if cron_rows:
        blocks.append(Block("7b. Derniers passages des automatismes",
                            head=["Job", "Statut", "Code", "Quand"],
                            rows=[r for r in cron_rows if r[1] != "OK"] or cron_rows[:15],
                            note="Seuls les échecs sont listés quand il y en a."))

    # 8) SECTION HEBDO (lundi) — plus jamais un mail séparé
    if with_weekly:
        w_rows = closed_trades("7 days") if db_ok else []
        w = period_stats(w_rows)
        lines = [f"{w['n']} trade(s) fermé(s), résultat net {w['net']:+.2f} $",
                 f"Gagnants {w['wins']} / perdants {w['losses']}"
                 + (f" — taux de réussite {w['winrate']:.0f} %" if w["winrate"] is not None else ""),
                 f"Facteur de profit : {w['pf']:.2f}" if w["pf"] is not None
                 else "Facteur de profit : non calculable (aucune perte sur la période)"]
        if w["net_r"] is not None:
            lines.append(f"Somme des R : {w['net_r']:+.2f} R")
        blocks.append(Block("8. Bilan de la semaine (section, plus un mail séparé)",
                            lines=lines, head=["Moteur / variante", "Signaux", "Résolus", "Gagnants",
                                               "R moyen", "R cumulé", "PF"],
                            rows=measurement_rows("7 days") if db_ok else []))

    # 9) SECTION MENSUELLE (le 1er)
    if with_monthly:
        m_rows2 = closed_trades("1 month") if db_ok else []
        m = period_stats(m_rows2)
        mdd, mdd_why = compute_drawdown(equity, m_rows2)
        lines = [f"{m['n']} trade(s) fermé(s), résultat net {m['net']:+.2f} $",
                 f"Gagnants {m['wins']} / perdants {m['losses']}"
                 + (f" — taux de réussite {m['winrate']:.0f} %" if m["winrate"] is not None else ""),
                 f"Facteur de profit : {m['pf']:.2f}" if m["pf"] is not None
                 else "Facteur de profit : non calculable",
                 f"Drawdown du mois : {mdd} ({mdd_why})"]
        blocks.append(Block("9. Bilan du mois (section, plus un mail séparé)",
                            lines=lines, head=["Moteur / variante", "Signaux", "Résolus", "Gagnants",
                                               "R moyen", "R cumulé", "PF"],
                            rows=measurement_rows("1 month") if db_ok else []))

    result_txt = verdict_line(day["net_r"], day["net"], day["n"])
    title = f"OMNI — Rapport du {today.strftime('%d/%m/%Y')} — {result_txt} — {day['n']} trades"
    subtitle = (f"Compte démo · équité {money(equity)} · généré le "
                f"{dt.datetime.now(dt.timezone.utc):%d/%m/%Y %H:%M} UTC")
    return title, subtitle, blocks


# ---------------------------------------------------------------- message et envoi

def build_message(title: str, subtitle: str, blocks: list[Block]) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = title                       # encodé RFC 2047 automatiquement (accents, tirets)
    msg["From"] = f"{SMTP_FROM_NAME} <{SMTP_FROM}>" if SMTP_FROM else SMTP_FROM_NAME
    msg["To"] = ", ".join(a.strip() for a in re.split(r"[,;]", SMTP_TO) if a.strip())
    if SMTP_REPLY_TO:
        msg["Reply-To"] = SMTP_REPLY_TO
    msg["Date"] = format_datetime(dt.datetime.now(dt.timezone.utc))
    domain = (SMTP_FROM.split("@")[-1] if "@" in SMTP_FROM else "omni.local")
    msg["Message-ID"] = make_msgid(domain=domain)
    msg["Auto-Submitted"] = "auto-generated"
    msg["X-OMNI-Report"] = "daily"
    # quoted-printable : garantit des lignes <= 76 octets (limite RFC 998 jamais approchée).
    msg.set_content(render_text(title, blocks), subtype="plain", charset="utf-8",
                    cte="quoted-printable")
    msg.add_alternative(render_html(title, subtitle, blocks), subtype="html", charset="utf-8",
                        cte="quoted-printable")
    return msg


def send(msg: EmailMessage) -> None:
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=SMTP_TIMEOUT) as s:
        if SMTP_USER and SMTP_PASS:
            s.login(SMTP_USER, SMTP_PASS)
        s.send_message(msg)


def main() -> int:
    ap = argparse.ArgumentParser(description="Rapport quotidien OMNI (un seul mail).")
    ap.add_argument("--dry-run", action="store_true", help="ne pas envoyer")
    ap.add_argument("--out", help="écrire le message complet dans ce fichier")
    ap.add_argument("--date", help="date du rapport (YYYY-MM-DD), défaut aujourd'hui UTC")
    ap.add_argument("--force-weekly", action="store_true")
    ap.add_argument("--force-monthly", action="store_true")
    args = ap.parse_args()

    today = dt.datetime.now(dt.timezone.utc).date()
    if args.date:
        try:
            today = dt.date.fromisoformat(args.date)
        except ValueError:
            print(f"[digest_mail] date invalide: {args.date}", file=sys.stderr)
            return 2

    with_weekly = args.force_weekly or today.weekday() == 0     # lundi
    with_monthly = args.force_monthly or today.day == 1         # 1er du mois

    if not args.dry_run:
        missing = [k for k, v in (("SMTP_HOST", SMTP_HOST), ("SMTP_USER", SMTP_USER),
                                  ("SMTP_PASS", SMTP_PASS), ("SMTP_TO", SMTP_TO)) if not v]
        if missing:
            print("[digest_mail] configuration SMTP incomplete: " + ", ".join(missing),
                  file=sys.stderr)
            return 2

    title, subtitle, blocks = build_report(today, with_weekly, with_monthly)
    msg = build_message(title, subtitle, blocks)

    if args.out:
        with open(args.out, "wb") as f:
            f.write(msg.as_bytes())
        print(f"[digest_mail] message ecrit dans {args.out} ({os.path.getsize(args.out)} octets)")
    if args.dry_run:
        print(f"[digest_mail] dry-run : sujet = {title}")
        return 0
    try:
        send(msg)
    except (smtplib.SMTPException, OSError) as e:
        print(f"[digest_mail] envoi impossible: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    print(f"[digest_mail] envoye: {title}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
