"""Rapport Markdown — l'espérance MESURÉE, sans édulcorer. Le verdict suit des règles fixées d'avance."""
from __future__ import annotations

import math

from .config import QUALIFY_N, STYLES, START_EQUITY
from .engine import iso, style_open
from .features import BASE_FEATURES
from .learners import Skill, Track

MIN_LIVE_TRADES = 30


def _fmt_ci(t: Track) -> str:
    if t.n < 2:
        return "—"
    lo, hi = t.ci95
    return f"{t.mean:+.3f} [{lo:+.3f} ; {hi:+.3f}]"


def _pf(t: Track) -> str:
    return "—" if t.n == 0 else ("∞" if math.isinf(t.pf) else f"{t.pf:.2f}")


def max_dd_r(rows: list[dict], phase: str) -> float:
    peak = cum = dd = 0.0
    for r in rows:
        if r["phase"] != phase:
            continue
        cum += float(r["r_net"])
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return dd


def verdict(t: Track) -> str:
    if t.n < MIN_LIVE_TRADES:
        return f"⏳ **EDGE NON PROUVÉ** — {t.n}/{MIN_LIVE_TRADES} trades live minimum avant de lire quoi que ce soit."
    lo, hi = t.ci95
    if lo > 0:
        return (f"✅ **Espérance live positive mesurée** ({t.mean:+.3f} R/trade, IC95 > 0 sur {t.n} trades). "
                "À confirmer en démo MT5 ; le réel reste une décision explicite de l'utilisateur.")
    if hi < 0:
        return f"❌ **PERDANT mesuré** ({t.mean:+.3f} R/trade, IC95 < 0 sur {t.n} trades)."
    return f"⚖️ **EDGE NON PROUVÉ** — {t.mean:+.3f} R/trade, l'IC95 contient 0 ({t.n} trades)."


def _hit(s: Skill) -> str:
    if s.sign_n == 0:
        return "—"
    h = 1.96 * math.sqrt(0.25 / s.sign_n)
    return f"{s.hit:.1%} ±{h:.1%}"


def build(state: dict, rows: list[dict], now_ms: int, guards: bool, errors: dict[str, str]) -> str:
    paper = {k: Track.from_dict(v) for k, v in state["paper"].items()}
    acct = state["account"]
    live = paper["live"]
    out = [
        "# 🤖 IA autonome OMNI — rapport paper (shadow)",
        "",
        f"_Mis à jour {iso(now_ms)} UTC · live depuis {iso(state['live_since_ms'])} UTC · "
        f"garde-fous : **{'ON' if guards else 'OFF (coupés par l’utilisateur)'}** · argent réel : **NON** (Zone 1)._",
        "",
        "## Verdict honnête",
        "",
        verdict(live),
        "",
        "Toutes les mesures sont **hors-échantillon** (l'IA prédit avant de voir la suite). Le *backfill* est le "
        "rattrapage initial sur l'historique récent : honnête mais indicatif ; seul le **live** fait foi.",
        "",
        "## Compte paper",
        "",
        f"Equity **{acct['equity']:,.2f} $** (départ {START_EQUITY:,.0f} $) · positions ouvertes : "
        f"{len(state['positions'])} · trades bloqués par les garde-fous : "
        f"{sum(state['blocks'].values())} {state['blocks'] or ''}",
        "",
        "| Phase | Trades | Gagnants | R net moyen [IC95] | PF | R total | DD max (R) |",
        "|---|---|---|---|---|---|---|",
    ]
    for ph in ("live", "backfill"):
        t = paper[ph]
        win = f"{t.wins / t.n:.0%}" if t.n else "—"
        out.append(f"| {ph} | {t.n} | {win} | {_fmt_ci(t)} | {_pf(t)} | {t.sum_r:+.2f} | {max_dd_r(rows, ph):.2f} |")

    out += [
        "",
        "## Ce que l'IA a choisi — styles notés en shadow (toutes ses intentions, prises ou non)",
        "",
        f"Un style est jouable en exploration jusqu'à {QUALIFY_N} trades shadow, puis seulement si son score "
        "récent (≈ 20 derniers trades) est positif. R² OOS > 0 = le modèle prédit mieux que la moyenne naïve ; "
        "justesse du sens = % de bonnes directions sur **toutes** les bougies (50 % = hasard).",
        "",
        "| Style | Statut | Trades shadow | R net moyen [IC95] | dont live | Score récent | R² OOS long / short | Justesse du sens (long) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for st in STYLES:
        sh = Track.from_dict(state["shadow"][st.name]["all"])
        shl = Track.from_dict(state["shadow"][st.name]["live"])
        sk = {k: Skill.from_dict(v) for k, v in state["skill"][st.name].items()}
        status = "exploration" if sh.n < QUALIFY_N else ("✅ actif" if style_open(sh) else "⛔ écarté")
        out.append(
            f"| {st.name} (SL {st.k_sl} ATR, TP {st.rr}R, {st.horizon} h) | {status} | {sh.n} | {_fmt_ci(sh)} | "
            f"{shl.n} ({shl.mean:+.3f}) | {sh.ew:+.3f} | {sk['L'].r2_oos:+.4f} / {sk['S'].r2_oos:+.4f} | {_hit(sk['L'])} |"
        )

    used = {}
    for r in rows:
        used[r["style"]] = used.get(r["style"], 0) + 1
    focus = max(used, key=used.get) if used else STYLES[1].name
    w = state["models"][focus]["L"]["w"][:len(BASE_FEATURES)]
    top = sorted(zip(BASE_FEATURES, w), key=lambda p: -abs(p[1]))[:6]
    out += [
        "",
        f"## Ce que l'IA croit en ce moment (modèle « {focus} », côté achat)",
        "",
        "Poids appris (+ pousse vers l'achat, − vers la vente). Ils bougent en continu avec le présent.",
        "",
        " · ".join(f"`{n}` {v:+.3f}" for n, v in top),
        "",
        "## Positions ouvertes",
        "",
    ]
    if state["positions"]:
        out += ["| Instrument | Style | Sens | Entrée | SL | TP | Ouverte (UTC) | Phase |", "|---|---|---|---|---|---|---|---|"]
        for p in state["positions"]:
            out.append(f"| {p['sym']} | {p['style']} | {'LONG' if p['side'] > 0 else 'SHORT'} | {p['entry']:.5g} | "
                       f"{p['sl']:.5g} | {p['tp']:.5g} | {iso(p['opened_ts'])} | {p['phase']} |")
    else:
        out.append("Aucune.")
    out += ["", "## Données", ""]
    if errors:
        out += [f"- ⚠️ {sym} : {msg}" for sym, msg in sorted(errors.items())]
    else:
        out.append("- Tous les fournisseurs ont répondu.")
    last = state["runs"][-1] if state["runs"] else None
    if last:
        out.append(f"- Dernier run : {last['at']} UTC, {last['events']} bougies traitées, {last['closed']} trades clôturés.")
    out.append("")
    return "\n".join(out)
