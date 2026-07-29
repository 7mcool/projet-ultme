"""Notification Telegram via le bot OMNI (toi + oncle). DEUX flux clairs, données COMPLÈTES + utiles,
jargon gardé mais expliqué en FRANÇAIS SIMPLE pour étudier soi-même :
- ✅ TRADE EXÉCUTÉ (démo) : ce qui a été pris sur la démo + scénarios multi-TP (pivots S/R, style Exness).
- 📡 SIGNAL À ÉTUDIER : score de QUALITÉ MESURÉE (confirmé + OB + H1) + contexte ACTUEL (prix/distance/statut) + pivots + synergie TC/TV
  + scénarios multi-TP → décision humaine. (+ commentaire IA en message séparé.)
Ancrage honnête : tag obligatoire, pas un conseil.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import logging
import time

import httpx

from ..config import settings
from . import instruments
from .signals_index import build_token
from .types import Setup

# Heure LOCALE de l'utilisateur (Bénin, UTC+1, pas de changement d'heure) : le signal doit être
# lisible tel quel, sans conversion mentale depuis UTC.
LOCAL_UTC_OFFSET_H = 1

log = logging.getLogger("orderflow.strategy.notify")

TAG = "🧪 OMNI v2 · signal expérimental, pas un conseil. Son résultat sera mesuré automatiquement."


# QUALITÉ MESURÉE (23/07) — REMPLACE les étoiles (retirées : mesuré NON prédictives, 4-5⭐ = les PIRES).
# Bâtie sur les 3 SEULS facteurs qui prédisent réellement le gain (mesuré sur le moteur vivant, hors XAU
# manuel) : confirmation FRANCHE (confirm_score>=0.5), Order Block (vs FVG), horizon H1/day. Relation
# MONOTONE mesurée : grade 0-1 = -0.05R (standard), grade 2 = +0.34R, grade 3 = +0.50R. Transparente :
# on affiche POURQUOI (les facteurs présents), pas un score opaque. À re-mesurer quand l'échantillon grossit.
_GRADE_FR = {
    0: "◽ Qualité mesurée : standard",
    1: "◽ Qualité mesurée : standard",
    2: "✅ Qualité mesurée : BONNE — segment mesuré gagnant",
    3: "💎 Qualité mesurée : EXCELLENTE — rare, segment mesuré gagnant",
}


def _measured_grade(s, m) -> tuple[int, list[str]]:
    """(grade 0-3, facteurs présents). QUE des facteurs MESURÉS prédictifs — aucune formule à la main."""
    reasons: list[str] = []
    g = 0
    try:
        if float(getattr(s, "confirm_score", 0) or 0) >= 0.5:
            g += 1
            reasons.append("confirmé")
    except (TypeError, ValueError):
        pass
    if getattr(s, "kind", "") == "OB":
        g += 1
        reasons.append("Order Block")
    if str((m or {}).get("horizon") or "").lower() == "day":
        g += 1
        reasons.append("H1")
    return g, reasons


def _grade_line(s, m) -> str:
    g, reasons = _measured_grade(s, m)
    line = f"{_GRADE_FR.get(g, _GRADE_FR[0])} ({g}/3)"
    return line + (f" · {' + '.join(reasons)}" if reasons else "")


def _fmt(v, digits: int | None = None) -> str:
    """Prix formaté aux DÉCIMALES DE L'INSTRUMENT.

    BUG CORRIGÉ 20/07 : « %g » tronquait à 6 chiffres significatifs (118234.56 → 118235, et pire,
    notation scientifique au-delà de 1e6). Un plan de trading affiché à 1 dollar près n'est pas un
    plan. Sans `digits` connu, on rend le nombre complet sans zéros inutiles — jamais d'arrondi
    silencieux, jamais de notation scientifique."""
    if v is None:
        return "?"
    if not isinstance(v, (int, float)):
        return str(v)
    if digits is not None:
        return f"{float(v):.{int(digits)}f}"
    return f"{float(v):.8f}".rstrip("0").rstrip(".") or "0"


def _digits_of(s) -> int | None:
    """Décimales de l'instrument du setup : d'abord l'instantané du signal (meta), sinon le registre."""
    d = (getattr(s, "meta", None) or {}).get("digits")
    if isinstance(d, int):
        return d
    ins = instruments.get(getattr(s, "symbol", "") or "")
    return ins.digits if ins else None


def _digits_for_symbol(symbol) -> int | None:
    ins = instruments.get(str(symbol or ""))
    return ins.digits if ins else None


def _fr_bias(b: str) -> str:
    return {"long": "haussier", "short": "baissier", "range": "neutre (range)"}.get(b, b or "?")


def _fr_dir(d: str) -> str:
    return "🟢 ACHAT (long)" if d == "long" else "🔴 VENTE (short)"


_ZONE_FR = {
    "OB": "Order Block (zone d'achat/vente institutionnelle)",
    "FVG": "FVG (déséquilibre de prix, zone fraîche)",
    "RANGE": "bord de range (retour à la moyenne)",
    "CHOCH": "changement de caractère (CHoCH) après prise de liquidité",
}


def _fr_zone(kind: str, pd_side: str) -> str:
    z = _ZONE_FR.get(kind, str(kind or "zone"))
    if pd_side == "discount":
        z += " · en discount (moitié basse = on achète bas ✅)"
    elif pd_side == "premium":
        z += " · en premium (moitié haute = on vend haut ✅)"
    return z


def _news_line(nw: dict | None) -> str:
    """Contexte calendrier/news pour le symbole (garde-fou défensif, pas un prédicteur)."""
    if not nw or not nw.get("label"):
        return "🗞️ News : rien de majeur en vue sur ses devises"
    return f"🗞️ {nw['label']}"


def _fusion_line(fus: dict | None) -> str:
    """Confluences des cours (OTE, W1, régime, niveau rond) — affichées en OBSERVATION (mesurées, pas une garantie)."""
    if not fus:
        return ""
    labels = fus.get("labels") or []
    n = fus.get("count", 0)
    if not labels:
        return "➕ Confluences (cours, en observation) : aucune ce coup-ci"
    return f"➕ Confluences (cours, en observation · {n}) : " + " · ".join(labels)


def _sources_line(statuses: dict | None) -> str:
    if not statuses:
        return "🔌 Sources externes : état non fourni"
    labels = {
        "tc": "TC", "tv": "TradingView", "macro_risk": "macro",
        "ai_risk": "IA risque", "news": "news", "dxy": "DXY",
    }
    out = []
    for key, label in labels.items():
        data = statuses.get(key)
        if not isinstance(data, dict):
            continue
        status = str(data.get("status") or "?")
        age = data.get("age_h")
        if status == "OK":
            simple = "OK"
        elif "STALE" in status:
            simple = "périmée"
        elif "MISSING" in status:
            simple = "absente"
        else:
            simple = "neutralisée"
        age_txt = f", {age} h" if age is not None else ""
        out.append(f"{label} {simple}{age_txt}")
    return "🔌 Sources externes : " + (" · ".join(out) if out else "état non fourni")


# NOTE 20/07 : les libellés de blocage EA (_guard_label) et d'ordre théorique (_order_label) ont été
# retirés. Le SIGNAL D'ÉTUDE ne parle plus d'exécution : il décrit le PLAN à étudier, point. L'état
# d'exécution reste visible dans les logs du runner et dans les notifications du flux exécuté.


def _pivots_block(pv: dict | None, digits: int | None = None, period: str = "") -> str:
    """Grille des pivots. `period` dit de QUELLE période ils viennent (jour/semaine/mois) — donc
    jusqu'à quand ils sont valables. Sans période connue, on ne prétend plus « du jour »."""
    if not pv:
        return ""
    titre = f"📐 {period}" if period else "📐 Pivots (repères support/résistance)"
    return (f"{titre} :\n"
            f"   Résistances : R1 {_fmt(pv.get('R1'), digits)} · R2 {_fmt(pv.get('R2'), digits)}"
            f" · R3 {_fmt(pv.get('R3'), digits)}\n"
            f"   Pivot central : PP {_fmt(pv.get('PP'), digits)}\n"
            f"   Supports : S1 {_fmt(pv.get('S1'), digits)} · S2 {_fmt(pv.get('S2'), digits)}"
            f" · S3 {_fmt(pv.get('S3'), digits)}")


def _tp_block(scenarios: list | None, fallback_tp, digits: int | None = None) -> str:
    """Objectifs TECHNIQUES (achat → R1/R2/R3, vente → S1/S2/S3) + le TP réel de l'ordre à part.

    Le ratio R n'est plus un objectif : c'est une INFO de contrôle sur chaque niveau technique
    (décision utilisateur 2026-07-19)."""
    order_line = (f"   • TP de l'ordre exécuté : <b>{_fmt(fallback_tp, digits)}</b>"
                  " (1R fixe — règle mesurée)")
    if not scenarios:
        return f"🎯 Objectifs :\n{order_line}"
    lines = ["🎯 Objectifs techniques (niveaux support/résistance du jour) :"]
    for s in scenarios:
        k = s.get("kind", "")
        if k == "1R":
            note = "objectif de l'ordre réel"
        elif k.startswith("R"):
            note = f"résistance {k}"
        elif k.startswith("S"):
            note = f"support {k}"
        elif k == "PP":
            note = "pivot central"
        else:
            note = k
        r = s.get("r")
        r_txt = f"  →  ≈<b>{r}R</b> (info : {r}× le risque)" if r is not None else ""
        lines.append(f"   • <b>{s['name']}</b> : {_fmt(s['price'], digits)}  ({note}){r_txt}")
    lines.append(order_line)
    return "\n".join(lines)


# Bandes de qualité /100 : (seuil, pastille, libellé). Note de CONFLUENCE, pas une probabilité de gain.
_SCORE_BANDS = (
    (90, "🟢", "Signal A+ (étude prioritaire)"),
    (75, "🟡", "Bon scénario à étudier"),
    (60, "🟠", "Prudence"),
    (0, "🔴", "Pas de trade proposé (observation seulement)"),
)


def _score_band(score: int) -> tuple[str, str]:
    for seuil, pastille, texte in _SCORE_BANDS:
        if score >= seuil:
            return pastille, texte
    return "🔴", _SCORE_BANDS[-1][2]


def _score_line(score: int) -> str:
    """Bandeau de qualité /100 (note de CONFLUENCE mesurable, pas une promesse de gain)."""
    pastille, texte = _score_band(score)
    return f"{pastille} <b>{score}/100 — {texte}</b>"


def _fr_when(ts: float | None = None) -> str:
    """Date/heure LISIBLE en heure locale (UTC+1, Bénin) : « 20/07 08:05 »."""
    when = dt.datetime.fromtimestamp(float(ts if ts is not None else time.time()), dt.timezone.utc)
    return (when + dt.timedelta(hours=LOCAL_UTC_OFFSET_H)).strftime("%d/%m %H:%M")


_SESSION_FR = {"asia": "Asie", "london": "Londres", "overlap": "Londres+New York", "newyork": "New York"}
_KZ_FR = {"london_kz": "killzone de Londres", "ny_kz": "killzone de New York", "none": "hors killzone"}


def _confluence_lines(s: Setup) -> list[str]:
    """Tout le CONTEXTE déjà calculé mais jamais montré : fusion (OTE/W1/EMA50/niveau rond), ADR,
    session/killzone, liquidité (equal highs/lows), premium/discount. En OBSERVATION shadow :
    ces briques n'ont encore altéré ni l'entrée, ni les étoiles."""
    m = s.meta or {}
    dg = _digits_of(s)
    out: list[str] = []
    fus = _fusion_line(m.get("fusion"))
    if fus:
        out.append(fus)

    # Premium/discount : où se trouve l'entrée dans le range (le « on achète bas / on vend haut » des cours).
    fib = m.get("pd_range_fib")
    if s.pd_side:
        pos = f" (repère {fib} du range)" if isinstance(fib, (int, float)) else ""
        good = ((s.direction == "long" and s.pd_side == "discount")
                or (s.direction == "short" and s.pd_side == "premium"))
        out.append(f"   • Zone du range : {s.pd_side}{pos} {'✅ bon côté' if good else '⚠️ côté défavorable'}")

    # Amplitude quotidienne : un objectif plus large que la journée moyenne est rarement atteint dans la journée.
    adr = m.get("adr")
    if adr:
        ok = m.get("adr_tp_ok")
        note = "objectif dans l'amplitude ✅" if ok else ("objectif au-delà de l'amplitude ⚠️" if ok is False else "")
        out.append(f"   • Amplitude moyenne du jour (ADR) : {_fmt(adr, dg)}"
                   + (f" — {note}" if note else ""))

    # Session / killzone (les cours les disent inutiles en swing → on les MESURE, on ne les impose pas).
    sh = m.get("shadow") or {}
    if sh.get("session") or sh.get("killzone"):
        sess = _SESSION_FR.get(sh.get("session"), sh.get("session") or "?")
        kz = _KZ_FR.get(sh.get("killzone"), sh.get("killzone") or "?")
        out.append(f"   • Moment : session {sess} · {kz}")

    # Liquidité : les egal sommets/creux que le prix « va chercher » (draw on liquidity).
    liq = m.get("liquidity") or {}
    if liq.get("pools"):
        cible = "sommets égaux au-dessus" if liq.get("side") == "equal_highs_above" else "creux égaux en dessous"
        beyond = " (au-delà de l'objectif)" if liq.get("beyond_tp") else ""
        out.append(f"   • Liquidité : {liq['pools']} {cible}, "
                   f"le plus proche {_fmt(liq.get('nearest'), dg)}{beyond}")
    elif liq:
        out.append("   • Liquidité : aucun sommet/creux égal repéré devant le prix")

    if s.swept:
        out.append("   • Liquidité balayée avant la zone (sweep) — hypothèse des cours, EN MESURE")
    return out


_ENGINE_FR = {
    "range": "moteur RANGE (contrefactuel de retour à la moyenne)",
    "d1": "cartographie D1 (top-down étendu)",
    "v1_choch": "moteur V1 CHoCH + sweep (ancien edge remesuré)",
}


def _measure_line(s: Setup) -> str:
    """Dire QUI a produit ce signal et rappeler que ces briques sont en mesure (verdict à n≥30)."""
    m = s.meta or {}
    engine = m.get("engine")
    if engine:
        who = _ENGINE_FR.get(engine, str(engine))
    elif s.tag and not str(s.tag).startswith("SHADOW"):
        who = str(s.tag)
    else:
        who = "moteur principal : tendance top-down par zones (biais D1→H4 + POI + confirmation)"
    return (f"🔬 <b>En mesure</b> — produit par {who}.\n"
            "Confluences, liquidité, moment de séance et IA restent en OBSERVATION shadow : "
            "aucun verdict tant que n &lt; 30 résultats mesurés.")


def _gate_line(m: dict) -> str:
    """UNE ligne : où en est le VERDICT de la brique qui produit ce plan (posée par le runner).

    Deux cas seulement, et jamais un pavé : « en mesure (n/min_n) » ou « rétrogradée — elle
    continue d'être mesurée ». Silencieux tant qu'aucun verdict n'existe : dire « inconnu » chaque
    fois serait du bruit, et l'absence de verdict ne retire rien (règle d'or)."""
    return str(m.get("gate_note") or "")


def _day_line(m: dict) -> str:
    """UNE ligne sur LE JOUR comme CONFIRMATION (jamais comme veto) — posée par zone_registry.

    Deux informations fondues en une seule ligne, parce qu'elles se lisent ensemble :
      - la QUALITÉ D'ALIGNEMENT du couple Jour/4h (aligné, 4h neutre, Jour en range…) ;
      - la VEILLE DU JOUR : « on ne sait jamais, regardons si quelque chose se prépare » — un CHoCH
        récent CONTRE le biais du Jour bascule la ligne en ⚠️.
    Silencieuse si l'information manque (ancienne ligne persistée, moteur qui ne l'a pas posée) :
    on n'affiche jamais un état inventé."""
    al = (m or {}).get("day_alignment") or {}
    watch = (m or {}).get("day_watch") or {}
    label = str(al.get("label") or "")
    if not label and not watch.get("flag"):
        return ""
    if watch.get("flag"):
        note = str(watch.get("note") or "changement de caractère récent")
        base = f"{label} — " if label else ""
        return f"⚠️ Jour : {base}un retournement se prépare ({note})"
    return f"🌍 Jour : {label}"


def _horizon_txt(m: dict) -> str:
    """Libellé d'horizon HONNÊTE : celui recalculé sur la validité réelle si le runner l'a posé."""
    return str(m.get("horizon_label") or m.get("horizon") or "")


def _horizon_line(m: dict, tf: str) -> str:
    """Ligne « horizon + unité de temps ». Le libellé porte déjà son icône (⚡ intraday, 🕐 day-trade,
    📅 swing…) : on n'en rajoute une que s'il n'en a pas (ancien état persisté, clé de contrat nue)."""
    h = _horizon_txt(m)
    prefix = "" if h[:1] in ("📅", "⚡", "🕐", "🗓️") else "📅 "
    return f"{prefix}{h} · {tf}" if h else f"📅 {tf}"


def _order_kind_txt(m: dict) -> str:
    """Type d'ordre du plan. Contrat L2 : deux scénarios coexistent sur la même zone — le repli
    (A, limite) et la cassure confirmée (B, stop). L'utilisateur doit voir LEQUEL il lit."""
    if str(m.get("order_kind", "limit")) != "stop":
        return "ordre limite (repli sur la zone)"
    if str(m.get("scenario") or "").upper() == "B":
        return "ordre stop (cassure confirmée de la zone)"
    return "ordre stop (cassure)"


def _pp_line(m: dict, digits: int | None) -> str:
    """Repère PP des cours — INFORMATION, jamais un veto (aucun n mesuré à ce jour)."""
    pp = m.get("pp") or {}
    if pp.get("pp") is None or pp.get("side") in (None, "unknown"):
        return ""
    where = "au-dessus" if pp["side"] == "above" else ("en dessous" if pp["side"] == "below" else "sur")
    lecture = ("les cours privilégient alors les ACHATS vers R1/R2" if pp["side"] == "above"
               else "les cours privilégient alors les VENTES vers S1/S2")
    accord = "✅ le plan va dans ce sens" if pp.get("aligned") else "⚠️ le plan va à contre-sens (info)"
    return f"🧭 Prix {where} du PP {_fmt(pp['pp'], digits)} — {lecture}. {accord}"


def _ai_line(m: dict) -> str:
    """Dire, en UNE ligne, si l'IA a été sollicitée sur ce signal — et sinon pourquoi (contrat L4).
    Silencieux si le runner n'a rien renseigné (ancien état persisté)."""
    if "ai_asked" not in m:
        return ""
    if m.get("ai_asked"):
        return "🤖 Avis IA demandé — il arrive dans un message séparé."
    why = str(m.get("ai_skip_reason") or "").strip()
    return "🤖 IA non sollicitée" + (f" : {why}." if why else " sur ce signal.")


def format_others_line(others: dict | None, current_symbol: str = "",
                       max_age_s: float = 3600.0) -> str:
    """UNE ligne factuelle : pourquoi les AUTRES symboles ne produisent rien en ce moment.

    `others` = {symbole: {"d1","h4","veto","ts"}} — la photo de biais du dernier tour, telle que
    mesurée. On ne compte que les deux causes réellement lisibles : biais D1 en range, ou H4
    contraire au D1 (VETO de la charte). Aucun autre motif n'est extrapolé ; s'il n'y a rien à dire,
    on ne dit rien. Une photo trop vieille (marché fermé, export figé) est IGNORÉE : mieux vaut se
    taire que d'affirmer un état qu'on n'observe plus.
    """
    now = time.time()
    # On NOMME les symboles muets (demande du 21/07 : « je ne vois jamais les autres actifs,
    # pourquoi ? »). Un compte tout seul n'apprend rien ; la liste, si.
    ranges, vetos = [], []
    for sym, st in sorted((others or {}).items()):
        if not isinstance(st, dict) or sym == current_symbol:
            continue
        ts = st.get("ts")
        if ts is not None:
            try:
                if now - float(ts) > max_age_s:
                    continue
            except (TypeError, ValueError):
                continue
        court = str(sym)[:-1] if str(sym).endswith("m") else str(sym)   # « EURUSDm » → « EURUSD »
        if st.get("veto"):
            vetos.append(court)
        elif st.get("d1") == "range":
            ranges.append(court)
    if not ranges and not vetos:
        return ""

    def _liste(noms: list[str], maxi: int = 6) -> str:
        if len(noms) <= maxi:
            return ", ".join(noms)
        return ", ".join(noms[:maxi]) + f" (+{len(noms) - maxi})"

    bits = []
    if ranges:
        bits.append(f"Jour en range : {_liste(ranges)}")
    if vetos:
        bits.append(f"4h contraire au Jour : {_liste(vetos)}")
    return ("🔇 Actifs muets — " + " · ".join(bits)
            + "\n   Règle des cours : jamais contre le 4h."
              " Ils reviendront dès que leur biais se réaligne.")


def format_signal_court(s: Setup, when_ts: float | None = None) -> str:
    """MESSAGE COURT (celui qui porte le clavier) : une info par ligne, aéré, lisible sur un
    téléphone en trois secondes. Le détail part dans un SECOND message (contrat K2) — mélanger les
    deux produisait un pavé que personne ne lit et qui repoussait les boutons hors de l'écran.
    `when_ts` : horodatage PARTAGÉ avec le message détaillé (les deux messages doivent porter la
    MÊME heure, sinon rien ne dit à l'utilisateur qu'ils parlent du même signal)."""
    m = s.meta or {}
    dg = _digits_of(s)
    score = int(m.get("score100", 0) or 0)
    pastille, texte = _score_band(score)

    sc = m.get("tp_scenarios") or []
    tp1 = f"{_fmt(sc[0]['price'], dg)} ({sc[0].get('kind', '')})" if len(sc) > 0 else _fmt(s.tp, dg)
    tp2 = (f"{_fmt(sc[1]['price'], dg)} ({sc[1].get('kind', '')})" if len(sc) > 1
           else "aucun palier au-delà")
    best_r = max((t.get("r") or 0) for t in sc[:3]) if sc else 1.0

    # 29/07 : `n_stars` / `stars_txt` étaient encore CALCULÉS ici et dans le message détaillé, mais
    # plus jamais utilisés depuis le retrait des étoiles du 23/07. Du texte d'étoiles prêt à l'emploi
    # qui traîne dans une fonction d'affichage, c'est une rechute qui attend son refactor : retiré.
    d1_ok = " ✅" if s.bias_d1 == s.direction else ""
    return (
        # 23/07 — SYSTÈME D'ÉTOILES RETIRÉ de l'affichage (demande user) : les étoiles ne prédisent PAS
        # l'issue (mesuré : 4-5⭐ = les PIRES) → elles perturbaient l'analyse. La note reste calculée et
        # persistée (annotation shadow, pour re-calibrer un jour) mais n'est PLUS montrée.
        # Les DEUX messages d'un signal sont explicitement liés : « 1/2 » ici, « 2/2 » sur le détail.
        f"📡 <b>1/2 — l'essentiel</b> · SIGNAL D'ÉTUDE · {_fr_when(when_ts)}\n"
        f"\n"
        f"📈 <b>{s.symbol}</b>\n"
        f"{_fr_dir(s.direction)}\n"
        f"\n"
        f"💰 Entrée : <b>{_fmt(s.entry, dg)}</b> — {_order_kind_txt(m)}\n"
        f"🛑 Stop : <b>{_fmt(s.sl, dg)}</b>\n"
        f"🎯 TP1 : {tp1}\n"
        f"🎯 TP2 : {tp2}\n"
        f"⚖️ Risque/Rendement : <b>1R</b> visé sur le plan · palier le plus loin ≈ {best_r}R\n"
        f"\n"
        f"🔥 {pastille} <b>{score}/100</b> — {texte}\n"
        f"{_grade_line(s, m)}\n"
        f"{_horizon_line(m, s.tf)}\n"
        f"🌍 Biais Jour {_fr_bias(s.bias_d1)}{d1_ok} · 4h {_fr_bias(s.bias_h4)}\n"
        f"\n"
        f"{TAG}")


def _section(title: str, lines: list[str]) -> str:
    body = [ln for ln in lines if ln]
    return (f"<b>{title}</b>\n" + "\n".join(body)) if body else ""


def format_signal_detail(s: Setup, auto_taken: bool = False, when_ts: float | None = None,
                         others: dict | None = None) -> str:
    """MESSAGE DÉTAILLÉ (sans clavier) : le dossier complet du plan, en sections courtes séparées
    par une ligne vide. Français professionnel : aucune définition pour débutant, aucun remplissage.
    Il décrit un PLAN — jamais une exécution. Une seule ligne discrète dit que le robot travaille
    aussi cette zone (`auto_taken`, fourni par le runner).
    `when_ts` = MÊME horodatage que le message court (les deux se répondent : 1/2 puis 2/2).
    `others` = photo de biais des autres symboles → une ligne factuelle expliquant leur silence."""
    m = s.meta or {}
    dg = _digits_of(s)
    score = int(m.get("score100", 0) or 0)
    cur, dist, status = m.get("cur_price"), m.get("dist_atr"), m.get("status", "")

    _h = _horizon_txt(m)
    plan = _section("LE PLAN", [
        f"{_fr_dir(s.direction)} · {s.tf}" + (f" · {_h}" if _h else ""),
        f"🧱 Zone : {_fr_zone(s.kind, s.pd_side)}",
        f"💰 Entrée : <b>{_fmt(s.entry, dg)}</b> — {_order_kind_txt(m)}",
        f"🛑 Stop : <b>{_fmt(s.sl, dg)}</b>",
        f"🎯 Objectif de référence : <b>{_fmt(s.tp, dg)}</b> (1R fixe, règle mesurée)",
        (f"📍 Prix : {_fmt(cur, dg)} → <b>{status}</b> (entrée à {dist}·ATR)"
         if cur is not None else ""),
    ])

    sc = m.get("tp_scenarios") or []
    paliers_lines = []
    for t in sc[:3]:
        k = t.get("kind", "")
        note = ("objectif 1R du plan" if k == "1R"
                else (f"résistance {k}" if k.startswith("R") else f"support {k}"))
        r = t.get("r")
        paliers_lines.append(f"   • <b>{t['name']}</b> : {_fmt(t['price'], dg)} ({note})"
                             + (f" · ≈{r}R" if r is not None else ""))
    paliers_lines.append(_pivots_block(m.get("pivots"), dg, m.get("pivots_period", "")))
    paliers_lines.append(_pp_line(m, dg))
    # UNE seule ligne de légende, et une seule fois : elle vaut pour tout le bloc. Inutile de la
    # servir quand il n'y a aucun palier à lire (pivots absents) — ce serait du remplissage.
    if any(paliers_lines):
        paliers_lines.append("ℹ️ Ces paliers sont des repères de lecture. Le plan, lui, vise 1R fixe.")
    paliers = _section("LES PALIERS", paliers_lines)

    confluences = _section("LES CONFLUENCES", _confluence_lines(s))

    d1_ok = " ✅" if s.bias_d1 == s.direction else ""
    sess = m.get("session_course") or {}
    warn = []
    if m.get("abnormal_candle"):
        warn.append("⚠️ Bougie anormale (pic d'amplitude) — piège possible.")
    if m.get("adr_tp_ok") is False:
        warn.append("⚠️ Objectif au-delà de l'amplitude quotidienne moyenne.")
    contexte = _section("LE CONTEXTE", [
        f"🌍 Biais : Jour {_fr_bias(s.bias_d1)}{d1_ok} · 4h {_fr_bias(s.bias_h4)}",
        # Le 4h reste LA règle ; le Jour est dit ici en CONFIRMATION (aligné / neutre), et la veille
        # signale un retournement en formation. Information seule — aucun setup n'est retiré.
        _day_line(m),
        _sources_line(m.get("source_status")),
        _news_line(m.get("news")) if m.get("news") else "",
        f"🕐 Séance : {sess.get('label')}" if sess.get("label") else "",
        # Pourquoi les autres instruments sont muets : factuel, une ligne, jamais une excuse.
        format_others_line(others, s.symbol),
        *warn,
    ])

    mesure = _section("EN MESURE", [
        _measure_line(s),
        _gate_line(m),          # verdict de la brique : en mesure (n/min_n) ou rétrogradée
        _ai_line(m),
        "🤖 OMNI a aussi un ordre sur cette zone." if auto_taken else "",
    ])

    when = _fr_when(when_ts)
    entete = (f"📡 <b>2/2 — le détail du même signal</b> ({s.symbol} · {when})\n"
              f"SIGNAL D'ÉTUDE — suite du message 1/2\n"
              f"{_score_line(score)}\n"
              f"{_grade_line(s, m)}")
    blocs = [entete, plan, paliers, confluences, contexte, mesure, TAG]
    return "\n\n".join(b for b in blocs if b)


def format_signal(s: Setup, auto_taken: bool = False, when_ts: float | None = None,
                  others: dict | None = None) -> str:
    """Compatibilité : le message unique historique = le message DÉTAILLÉ. Le runner envoie
    désormais court PUIS détail (contrat K2) ; ce point d'entrée reste pour les appelants existants."""
    return format_signal_detail(s, auto_taken=auto_taken, when_ts=when_ts, others=others)


def format_trade(row: dict, pivots: dict | None = None, scenarios: list | None = None,
                 pivots_period: str = "") -> str:
    d = (row.get("dir") or "").upper()
    arrow = "🟢 ACHAT" if d in ("BUY", "1", "LONG") else ("🔴 VENTE" if d in ("SELL", "-1", "SHORT") else d)
    dg = _digits_for_symbol(row.get("symbol"))
    return (
        f"✅ <b>TRADE EXÉCUTÉ sur la DÉMO · {row.get('symbol')}</b>\n{arrow}\n"
        f"   • Entrée : {_fmt(row.get('entry'), dg)}\n"
        f"   • Stop de protection (SL) : {_fmt(row.get('sl'), dg)}\n"
        f"{_tp_block(scenarios, row.get('tp'), dg)}\n"
        f"{_pivots_block(pivots, dg, pivots_period)}\n"
        f"   • Taille (lot) : {_fmt(row.get('lot'))} · risque {_fmt(row.get('risk_pct'))}%\n"
        f"🧪 Démo uniquement — exécution mesurée.")


def format_news_hold(symbol: str, direction: str, news_label: str) -> str:
    """AVERTISSEMENT : un setup armé est RETENU par le kill-switch news (on ne cache pas l'info)."""
    arrow = "achat" if direction == "long" else "vente"
    return (f"⏸️ <b>TRADE EN ATTENTE (news) · {symbol}</b> ({arrow})\n"
            f"{news_label}\n"
            f"OMNI v2 ne pose PAS d'ordre dans la fenêtre d'une news majeure (protection volatilité). "
            f"Le scénario sera réévalué après l'annonce ; il ne sera exécuté que s'il reste valide.")


def format_news_resume(symbol: str) -> str:
    return (f"▶️ <b>{symbol}</b> — fenêtre news passée. OMNI v2 peut reprendre l'exécution sur ce symbole.")


def format_update(symbol: str, detail: str) -> str:
    """MISE À JOUR d'un signal DÉJÀ envoyé (pas un nouveau signal) — suivi du cycle de vie."""
    return (f"🔄 <b>MISE À JOUR · {symbol}</b>\n{detail}\n"
            f"ℹ️ Suivi du signal en cours — ce n'est PAS un nouveau signal.")


_CLOSE_REASON = {
    "terminated": ("🏁", "✅ objectif (TP) atteint — opportunité menée à son terme"),
    "invalidated": ("🚫", "❌ setup invalidé — stop/zone cassé, l'idée n'est plus valable"),
    "expired": ("⌛", "⌛ signal expiré — la fenêtre de validité s'est écoulée sans déclenchement"),
}


def format_close(symbol: str, info: dict) -> str:
    """CLÔTURE d'un signal avec la BONNE raison (terminé / invalidé / expiré). Fin de suivi."""
    d = info.get("dir")
    arrow = "achat" if d == "long" else "vente"
    icon, txt = _CLOSE_REASON.get(info.get("reason", ""), ("🏁", "fin de suivi"))
    horizon = f" · {info['horizon']}" if info.get("horizon") else ""
    return (f"{icon} <b>SIGNAL CLÔTURÉ · {symbol}</b> ({arrow}{horizon})\n{txt}\n"
            f"ℹ️ Fin de suivi. Un nouveau signal ne partira que si un NOUVEAU setup apparaît.")


def format_window_summary(counts: dict, others: dict | None = None,
                          when_ts: float | None = None) -> str:
    """RÉSUMÉ DE FENÊTRE : UN message qui dit ce qui n'a PAS fait l'objet d'un message unitaire.

    POURQUOI : l'utilisateur recevait des signaux et des invalidations en continu, souvent les deux
    en même temps — impossible d'étudier quoi que ce soit. Les setups mineurs et les fins de vie ne
    méritent pas un message chacun ; ils méritent un COMPTE EXACT, une fois par rendez-vous.
    Rien n'est inventé : chaque nombre vient d'un compteur du cerveau. Si tous les compteurs sont à
    zéro, on ne dit RIEN (un « rien à signaler » toutes les 4 h serait du bruit de plus).
    `others` = photo de biais des symboles → la ligne factuelle sur les instruments muets."""
    mineurs = int(counts.get("minor") or 0)
    invalides = int(counts.get("invalidated") or 0)
    expires = int(counts.get("expired") or 0)
    termines = int(counts.get("terminated") or 0)
    if not (mineurs or invalides or expires or termines):
        return ""
    lignes = [f"🗓️ <b>POINT DE {_fr_when(when_ts)}</b> — ce qui n'a pas été envoyé un par un"]
    if mineurs:
        lignes.append(f"   • 🗺️ <b>{mineurs}</b> setup(s) cartographié(s) mais NON envoyé(s) "
                      "(sous le seuil de qualité, ou hors des meilleurs du rendez-vous) — "
                      "enregistrés et mesurés, consultables dans /signaux.")
    if invalides:
        lignes.append(f"   • 🚫 <b>{invalides}</b> idée(s) invalidée(s) depuis le dernier point "
                      "(stop/zone cassé, ou zone disparue de la carte).")
    if expires:
        lignes.append(f"   • ⌛ <b>{expires}</b> idée(s) expirée(s) (fenêtre de validité écoulée).")
    if termines:
        lignes.append(f"   • 🏁 <b>{termines}</b> idée(s) menée(s) à l'objectif.")
    muets = format_others_line(others)
    if muets:
        lignes.append(muets)
    lignes.append("ℹ️ Les signaux à étudier partent aux rendez-vous fixes. Les TRADES (ordre placé, "
                  "exécuté, clôturé) restent notifiés immédiatement.")
    return "\n".join(lignes)


_OTYPE_FR = {
    "BUY_LIMIT":  "🟢 ordre LIMITE d'achat (on attend un repli du prix)",
    "BUY_STOP":   "🟢 ordre STOP d'achat (on attend une cassure haussière)",
    "SELL_LIMIT": "🔴 ordre LIMITE de vente (on attend un repli du prix)",
    "SELL_STOP":  "🔴 ordre STOP de vente (on attend une cassure baissière)",
}


def format_order_placed(row: dict, otype: str) -> str:
    """FLUX EXÉCUTÉ : un vrai ordre (LIMITE ou STOP) vient d'être posé sur la démo. Notifié 1× à la pose."""
    label = _OTYPE_FR.get(otype, f"ordre {otype}")
    dg = _digits_for_symbol(row.get("symbol"))
    return (f"📌 <b>ORDRE PLACÉ sur la DÉMO · {row.get('symbol')}</b>\n"
            f"{label}\n"
            f"   • En attente à : <b>{_fmt(row.get('entry'), dg)}</b>\n"
            f"   • Stop (SL) : {_fmt(row.get('sl'), dg)} · Objectif (TP) : {_fmt(row.get('tp'), dg)}"
            f" · lot {_fmt(row.get('lot'))}\n"
            f"⏳ Il se déclenchera quand le prix vient toucher {_fmt(row.get('entry'), dg)}. "
            f"Tu recevras « ✅ TRADE EXÉCUTÉ » au remplissage.")


def format_order_unsized(symbol: str) -> str:
    """TRANSPARENCE : setup valide mais NON tradé car le lot calculé < lot minimum (risque trop petit pour la
    distance de stop sur ce capital). On le DIT au lieu d'un silence. Notifié 1× par setup."""
    return (f"⚠️ <b>ORDRE NON PLACÉ · {symbol}</b> (taille trop petite)\n"
            f"Le setup est valide, mais la taille calculée au risque voulu tombe SOUS le lot minimum du broker "
            f"(le stop est trop proche pour ce capital). OMNI v2 ne prend donc PAS le trade — par sécurité, "
            f"jamais de sur-risque au lot minimum. Tu peux l'étudier à la main.")


def format_trade_closed(symbol: str, direction, result_r, profit=None) -> str:
    """FLUX EXÉCUTÉ : un trade zone de DÉMO s'est clôturé (TP/SL) — résultat mesuré en R."""
    won = result_r is not None and result_r > 0
    head = "✅ GAGNÉ" if won else ("❌ PERDU" if result_r is not None else "➖ clôturé")
    arrow = "achat" if str(direction) in ("long", "1", "BUY", "LONG") else "vente"
    r_txt = f"{result_r:+.2f}R" if result_r is not None else "?"
    try:
        p_txt = f" ({float(profit):+.2f} $)" if profit is not None else ""
    except (ValueError, TypeError):
        p_txt = ""
    return (f"🏁 <b>TRADE CLÔTURÉ (démo exécutée) · {symbol}</b> ({arrow}) — {head}\n"
            f"   • Résultat : <b>{r_txt}</b>{p_txt}\n"
            f"🧪 Démo — flux exécuté et mesuré.")


def format_digest(st: dict, days: int) -> str:
    """Digest MESURÉ des trades zone RÉELS clôturés (flux mesure honnête). `st` = storage.digest_stats()."""
    # B11 : schema dégradé -> digest_stats renvoie {'schema_error': True}. On ALERTE au lieu de publier un
    # digest « aucune activité » rassurant qui masquerait une mesure cassée (couvre digest.py ET runner.py).
    if st.get("schema_error"):
        return ("[ALERTE] Digest OMNI v2 SUSPENDU - schema Postgres DEGRADE (schema_ok=False), "
                "mesure NON FIABLE, ne pas se fier aux chiffres tant que non corrige (B11).")
    n = int(st.get("n") or 0)
    if n == 0:
        return (f"📊 <b>Digest OMNI v2 ({days}j)</b>\n"
                f"Aucun trade zone clôturé sur la période — les ordres attendent que le prix vienne à leur zone. "
                f"(Pas d'activité ≠ problème : la méthode est patiente.)")
    wins = int(st.get("wins") or 0)
    # Le win% porte sur l'échantillon MESURABLE (result_r non NULL), pas sur tous les CLOSED : le chemin
    # auto-heal insère des trades clôturés sans entry/sl donc sans R. Les compter au dénominateur (alors que
    # wins/avg_r/PF les excluent) sous-estimait le win%. Repli sur n si le champ n'est pas encore publié.
    n_measured = int(st.get("n_measured") or 0) or n
    unmeasured = max(0, n - n_measured)
    win_pct = round(100 * wins / n_measured, 1) if n_measured else 0.0
    avg_r = float(st.get("avg_r") or 0.0)
    total_r = float(st.get("total_r") or 0.0)
    gl = float(st.get("gross_loss") or 0.0)
    pf = round(float(st.get("gross_win") or 0.0) / gl, 2) if gl > 0 else "∞"
    profit = float(st.get("profit") or 0.0)
    # LE CHIFFRE QUI COMPTE (21/07) : le R par IDÉE. Une idée jouée en deux jambes risque la moitié
    # sur chacune mais produit deux lignes à ±1,00R — le cumul par ligne la compte donc DOUBLE.
    # C'est ce qui a fait lire « −2R » là où une seule unité de risque avait été perdue. On affiche
    # le R par idée en PREMIER, et le cumul par ligne juste à côté quand les deux diffèrent.
    idees = int(st.get("idees") or 0)
    multi = int(st.get("idees_multi_jambes") or 0)
    r_idee = st.get("total_r_idee")
    pf_idee = st.get("pf_idee")
    bloc_idee = ""
    if idees and r_idee is not None:
        pf_i = f"{float(pf_idee):.2f}" if pf_idee is not None else "∞"
        bloc_idee = (f"   • <b>Par idée</b> : {idees} idée(s) → cumul <b>{float(r_idee):+.2f}R</b> "
                     f"· PF <b>{pf_i}</b>\n")
        if multi > 0:
            bloc_idee += (f"     <i>({multi} position(s) de plus que d'idées : une idée jouée en deux "
                          f"jambes risque la moitié sur chacune — la compter deux fois gonfle le R.)</i>\n")
    return (f"📊 <b>Digest OMNI v2 ({days}j) — mesure honnête</b>\n"
            # FUSION 21/07 : les deux branches amélioraient cette ligne pour la même raison — dire
            # la vérité sur ce qui est mesuré. On garde LES DEUX apports : le dénominateur honnête
            # (trades non mesurables signalés) ET le R par idée (une idée à deux jambes ne compte
            # pas double). Les retirer l'un ou l'autre rendrait un chiffre de nouveau trompeur.
            f"   • Trades clôturés : <b>{n}</b> · gagnés {wins}/{n_measured} (<b>{win_pct}%</b>)"
            f"{f' · {unmeasured} non mesurable(s)' if unmeasured else ''}\n"
            + bloc_idee +
            f"   • Par ligne : {avg_r:+.3f}R/trade · cumul {total_r:+.2f}R · PF {pf}\n"
            f"   • P&L démo : <b>{profit:+.2f}$</b>\n"
            f"🧪 Flux exécuté ZONE uniquement (indépendant du legacy).")


def format_longterm(lt: dict) -> str:
    """Bloc LONG TERME du digest (audit COOL #3/#6) : drawdown mesuré + répartition des clôtures.
    `lt` = longterm_stats.digest_longterm(). Retourne '' si rien à dire (rétro-compatible)."""
    if not lt or int(lt.get("n") or 0) == 0:
        return ""
    dd_r = lt.get("max_dd_r")
    n_t = int(lt.get("n_target") or 0)
    n_s = int(lt.get("n_stop") or 0)
    n_o = int(lt.get("n_other") or 0)
    dd_txt = f"   • Drawdown max : <b>{float(dd_r):.2f}R</b> (pic→creux, en R)\n" if dd_r is not None else ""
    return ("📉 <b>Risque & discipline (mesuré)</b>\n"
            f"{dd_txt}"
            f"   • Clôtures : 🎯 {n_t} au TP · 🛑 {n_s} au SL · ✋ {n_o} autre\n"
            "🧪 close_type dérivé des données (exit vs TP/SL) — observation, aucune décision.")


def format_calendar(rows: list[dict]) -> str:
    """Bloc PERF MENSUELLE (audit COOL #6). `rows` = longterm_stats.digest_calendar(). '' si vide."""
    if not rows:
        return ""
    lines = ["📅 <b>Perf mensuelle (mesure honnête)</b>"]
    for r in rows:
        n = int(r.get("n") or 0)
        wins = int(r.get("wins") or 0)
        wp = round(100 * wins / n) if n else 0
        tr = float(r.get("total_r") or 0.0)
        pr = float(r.get("profit") or 0.0)
        lines.append(f"   • {r.get('mois')} : {n} trades ({wp}%) · <b>{tr:+.1f}R</b> · {pr:+.2f}$")
    return "\n".join(lines)


async def _post(text: str, reply_markup: dict | None = None) -> bool:
    """ENVOI RÉEL d'UN message (le réseau, rien d'autre). Retourne True si AU MOINS un destinataire
    a accepté : un signal = UNE opportunité, l'appelant ne consomme l'annonce que sur True."""
    token = settings.strategy_telegram_bot_token
    chats = settings.strategy_telegram_chat_ids
    if not token or not chats:
        log.warning("Telegram non configure (token/chats vides) : message non envoye.")
        return False
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    delivered = False
    async with httpx.AsyncClient(timeout=15) as c:
        for chat in chats.replace(";", ",").split(","):
            chat = chat.strip()
            if not chat:
                continue
            payload = {"chat_id": chat, "text": text, "parse_mode": "HTML"}
            if reply_markup:
                payload["reply_markup"] = json.dumps(reply_markup)
            try:
                response = await c.post(url, data=payload)
                if response.status_code == 400:
                    log.warning("Telegram refuse le HTML; nouvel essai en texte brut.")
                    plain = dict(payload)
                    plain.pop("parse_mode", None)
                    response = await c.post(url, data=plain)
                response.raise_for_status()
                delivered = True
            except httpx.HTTPError as e:
                r = getattr(e, "response", None)
                detail = f" HTTP {r.status_code} {r.text[:200]}" if r is not None else ""
                log.warning("Telegram envoi echoue chat=%s: %s%s", chat, type(e).__name__, detail)
    return delivered


# ─────────────────────────── FILE D'ATTENTE D'ENVOI (ordre garanti) ───────────────────────────
# POURQUOI : les envois partent de plusieurs endroits en concurrence (boucle principale, tâches IA
# fire-and-forget, événements d'ordres de l'EA). Chacun ouvrait sa propre connexion HTTP : l'ordre
# d'ARRIVÉE dans Telegram n'était alors garanti par personne, d'où l'entrelacement constaté (le
# détail « 2/2 » d'un signal arrivant après le court « 1/2 » d'un autre symbole). Ici, TOUT passe
# par UNE file et UN worker qui envoie en SÉRIE, dans l'ordre d'arrivée.
_queue: "asyncio.Queue | None" = None      # file unique (None = pas de worker → envoi direct)
_worker: "asyncio.Task | None" = None      # le worker qui vide la file
_worker_loop = None                        # boucle asyncio propriétaire du worker (fail-safe tests)


def _normalize(message) -> tuple[str, dict | None]:
    """Accepte « texte », (texte, clavier) ou {"text":…, "reply_markup":…}."""
    if isinstance(message, str):
        return message, None
    if isinstance(message, dict):
        return str(message.get("text") or ""), message.get("reply_markup")
    seq = list(message)
    return str(seq[0] if seq else ""), (seq[1] if len(seq) > 1 else None)


async def _pump(queue: "asyncio.Queue") -> None:
    """UN seul worker : il prend les lots dans l'ordre et les envoie en SÉRIE. Un lot (send_many)
    est envoyé d'un bloc — rien ne peut s'intercaler entre le « 1/2 » et le « 2/2 » d'un signal.
    Le worker ne meurt JAMAIS d'une erreur d'envoi : il répond False à l'appelant et continue."""
    while True:
        msgs, fut = await queue.get()
        results: list[bool] = []
        try:
            for text, markup in msgs:
                results.append(await _post(text, markup))
        except asyncio.CancelledError:
            results += [False] * (len(msgs) - len(results))
            if not fut.done():
                fut.set_result(results)          # jamais d'appelant abandonné en attente
            queue.task_done()
            raise
        except Exception as e:  # noqa: BLE001 — un message cassé ne doit pas figer toute la file
            log.warning("file d'envoi Telegram : lot abandonne (%s)", type(e).__name__)
            results += [False] * (len(msgs) - len(results))
        if not fut.done():
            fut.set_result(results)
        queue.task_done()


def start_worker() -> None:
    """Démarre le worker d'envoi (à appeler UNE fois depuis la boucle du cerveau).
    Idempotent : rappelé sur la même boucle, il ne crée pas un second worker."""
    global _queue, _worker, _worker_loop
    loop = asyncio.get_running_loop()
    if _worker is not None and not _worker.done() and _worker_loop is loop:
        return
    _queue = asyncio.Queue()
    _worker_loop = loop
    _worker = loop.create_task(_pump(_queue))
    log.info("file d'envoi Telegram demarree (ordre d'arrivee garanti)")


async def stop_worker(drain: bool = True) -> None:
    """Arrête le worker. `drain` : on attend que la file soit VIDE avant de couper — un message
    déjà accepté ne doit pas disparaître avec le worker."""
    global _queue, _worker, _worker_loop
    worker, queue = _worker, _queue
    _worker = _queue = _worker_loop = None
    if worker is None:
        return
    if drain and queue is not None and not worker.done():
        await queue.join()
    worker.cancel()
    try:
        await worker
    except asyncio.CancelledError:
        pass
    except Exception:  # noqa: BLE001 — l'arrêt ne doit jamais lever
        pass


async def _enqueue(msgs: list[tuple[str, dict | None]]) -> list[bool]:
    """Pousse un lot dans la file et attend son verdict d'envoi.
    FAIL-SAFE : sans worker (tests, scripts, worker mort) ou depuis une AUTRE boucle asyncio,
    on envoie en direct exactement comme avant — aucun message perdu, aucun dupliqué."""
    queue, worker = _queue, _worker
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:                       # pragma: no cover — send() est toujours awaité
        loop = None
    if queue is None or worker is None or worker.done() or loop is None or loop is not _worker_loop:
        return [await _post(text, markup) for text, markup in msgs]
    fut = loop.create_future()
    queue.put_nowait((msgs, fut))
    return await fut


async def send(text: str, reply_markup: dict | None = None) -> bool:
    """reply_markup : clavier inline optionnel (JSON Telegram). Les signaux portent un bouton
    « prendre ce plan » — le callback est traité par le bot interactif (MÊME token, il polle).
    Retourne True si AU MOINS un destinataire a accepté le message : un signal = UNE
    opportunité, l'appelant ne doit consommer l'annonce que sur True. (Contrat inchangé : seul
    le CHEMIN change — le message passe désormais par la file d'attente quand elle tourne.)"""
    results = await _enqueue([(text, reply_markup)])
    return bool(results and results[0])


async def send_many(messages: list) -> list[bool]:
    """Envoie plusieurs messages COLLÉS ET ORDONNÉS (le court « 1/2 » puis le détail « 2/2 » d'un
    même signal) : le lot est traité d'un bloc par le worker, donc rien ne s'intercale entre eux.
    Retourne la liste des verdicts de livraison, dans l'ordre des messages fournis."""
    msgs = [_normalize(m) for m in (messages or [])]
    if not msgs:
        return []
    return await _enqueue(msgs)


def signal_keyboard(s) -> dict | None:
    """Clavier du SIGNAL D'ÉTUDE : prendre tel quel / modifier / ignorer.

    Le callback ne transporte QUE le token (sha1[:10] du zone_id) : le plan exact vit dans
    SIGNALS_INDEX.json que le bot lit. On tient donc très largement les 64 octets de Telegram,
    même pour un symbole long — l'ancien format « tgs:SYMBOLE:sens:prix:prix » était à la limite.
    Toute décision prise ici revient au cerveau par HUMAN_DECISIONS.jsonl (mesure)."""
    token = build_token(s.zone_id)
    rows = [("✋ Prendre tel quel", "take"), ("✏️ Modifier & prendre", "edit"), ("🚫 Ignorer", "skip")]
    keyboard = []
    for text, action in rows:
        data = f"sg:{token}:{action}"
        if len(data.encode()) > 64:            # garde-fou : jamais de bouton que Telegram refusera
            return None
        keyboard.append([{"text": text, "callback_data": data}])
    return {"inline_keyboard": keyboard}
