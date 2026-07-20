"""Notification Telegram via le bot OMNI (toi + oncle). DEUX flux clairs, données COMPLÈTES + utiles,
jargon gardé mais expliqué en FRANÇAIS SIMPLE pour étudier soi-même :
- ✅ TRADE EXÉCUTÉ (démo) : ce qui a été pris sur la démo + scénarios multi-TP (pivots S/R, style Exness).
- 📡 SIGNAL À ÉTUDIER : note ⭐ graduée + contexte ACTUEL (prix/distance/statut) + pivots + synergie TC/TV
  + scénarios multi-TP → décision humaine. (+ commentaire IA en message séparé.)
Ancrage honnête : tag obligatoire, pas un conseil.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import time

import httpx

from ..config import settings
from .signals_index import build_token
from .types import Setup

# Heure LOCALE de l'utilisateur (Bénin, UTC+1, pas de changement d'heure) : le signal doit être
# lisible tel quel, sans conversion mentale depuis UTC.
LOCAL_UTC_OFFSET_H = 1

log = logging.getLogger("orderflow.strategy.notify")

TAG = "🧪 OMNI v2 · signal expérimental, pas un conseil. Son résultat sera mesuré automatiquement."


# Paliers de qualité. 0 = SANS étoile (la majorité) → les étoiles restent rares et lisibles.
_QUAL = {
    0: "◽ Signal standard — à surveiller (sans étoile)",
    1: "⭐ Signal correct (1/5)",
    2: "⭐⭐ Signal intéressant (2/5)",
    3: "⭐⭐⭐ Bon signal (3/5)",
    4: "⭐⭐⭐⭐ Très bon signal (4/5)",
    5: "💎 ⭐⭐⭐⭐⭐ SIGNAL RARE — confluence maximale (5/5)",
}


def _quality_line(n: int) -> str:
    return _QUAL.get(max(0, min(5, int(n or 0))), _QUAL[0])


def _banner(n: int) -> str:
    """Bannière visible seulement pour les setups rares → l'œil les repère tout de suite."""
    n = int(n or 0)
    if n >= 5:
        return "💎 Confluence maximale à observer\n"
    if n == 4:
        return "🔥 Setup de haute qualité\n"
    return ""


def _fmt(v) -> str:
    return "?" if v is None else (f"{v:g}" if isinstance(v, (int, float)) else str(v))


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


def _pivots_block(pv: dict | None) -> str:
    if not pv:
        return ""
    return ("📐 Pivots du jour (repères support/résistance) :\n"
            f"   Résistances : R1 {_fmt(pv.get('R1'))} · R2 {_fmt(pv.get('R2'))} · R3 {_fmt(pv.get('R3'))}\n"
            f"   Pivot central : PP {_fmt(pv.get('PP'))}\n"
            f"   Supports : S1 {_fmt(pv.get('S1'))} · S2 {_fmt(pv.get('S2'))} · S3 {_fmt(pv.get('S3'))}")


def _tp_block(scenarios: list | None, fallback_tp) -> str:
    """Objectifs TECHNIQUES (achat → R1/R2/R3, vente → S1/S2/S3) + le TP réel de l'ordre à part.

    Le ratio R n'est plus un objectif : c'est une INFO de contrôle sur chaque niveau technique
    (décision utilisateur 2026-07-19)."""
    order_line = f"   • TP de l'ordre exécuté : <b>{_fmt(fallback_tp)}</b> (1R fixe — règle mesurée)"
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
        lines.append(f"   • <b>{s['name']}</b> : {_fmt(s['price'])}  ({note}){r_txt}")
    lines.append(order_line)
    return "\n".join(lines)


def _score_line(score: int) -> str:
    """Bandeau de qualité /100 (note de CONFLUENCE mesurable, pas une promesse de gain)."""
    if score >= 90:
        return f"🟢 <b>{score}/100 — Signal A+</b> (étude prioritaire)"
    if score >= 75:
        return f"🟡 <b>{score}/100 — Bon scénario à étudier</b>"
    if score >= 60:
        return f"🟠 <b>{score}/100 — Prudence</b>"
    return f"🔴 <b>{score}/100 — Pas de trade proposé</b> (observation seulement)"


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
        out.append(f"   • Amplitude moyenne du jour (ADR) : {_fmt(adr)}"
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
        out.append(f"   • Liquidité : {liq['pools']} {cible}, le plus proche {_fmt(liq.get('nearest'))}{beyond}")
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


def format_signal(s: Setup, auto_taken: bool = False) -> str:
    """SIGNAL D'ÉTUDE : tout ce qu'il faut pour ÉTUDIER le plan soi-même (date, étoiles, zone, plan,
    confluences, état des sources) — et RIEN sur l'exécution de l'EA. Une seule ligne discrète
    signale que le robot a lui aussi un ordre sur cette zone (`auto_taken`, fourni par le runner)."""
    m = s.meta or {}
    score = int(m.get("score100", 0) or 0)
    n_stars = int(m.get("stars", 0) or 0)

    # Objectifs techniques compacts : "TP1 29098.29 (R1) · TP2 ... " + meilleur R:R en info
    sc = m.get("tp_scenarios") or []
    if sc:
        tp_txt = "🎯 " + " · ".join(
            f"<b>{t['name']}</b> {_fmt(t['price'])} ({t.get('kind', '')})" for t in sc[:3])
        best_r = max((t.get("r") or 0) for t in sc[:3])
        rr_txt = f"⚖️ Objectif de référence : <b>1R</b> ({_fmt(s.tp)}, règle mesurée) · le plus loin ≈ {best_r}R (info)"
    else:
        tp_txt = f"🎯 Objectif : {_fmt(s.tp)}"
        rr_txt = "⚖️ Objectif de référence : <b>1R</b> (règle mesurée)"

    d1_ok = " ✅" if s.bias_d1 == s.direction else ""
    bias_txt = f"🌍 Biais : Jour {_fr_bias(s.bias_d1)}{d1_ok} · 4h {_fr_bias(s.bias_h4)}"

    cur, dist, status = m.get("cur_price"), m.get("dist_atr"), m.get("status", "")
    ctx_now = (f"📍 Prix : {_fmt(cur)} → <b>{status}</b> (entrée à {dist}·ATR)\n"
               if cur is not None else "")

    news = m.get("news") or {}
    news_txt = f"{_news_line(news)}\n" if news else ""
    warn = []
    if m.get("abnormal_candle"):
        warn.append("⚠️ bougie anormale (gros pic = piège possible)")
    if m.get("adr_tp_ok") is False:
        warn.append("⚠️ objectif au-delà de l'amplitude moyenne du jour")
    warn_txt = ("\n".join(warn) + "\n") if warn else ""

    horizon = m.get("horizon")
    horizon_txt = f" · {horizon}" if horizon else ""
    order_kind = "ordre limite (repli)" if m.get("order_kind", "limit") == "limit" else "ordre stop (cassure)"
    conf = _confluence_lines(s)
    conf_txt = ("\n".join(conf) + "\n") if conf else ""
    # UNE ligne discrète, et seulement si l'EA travaille aussi cette zone. Aucun discours d'exécution.
    auto_txt = "🤖 OMNI a aussi un ordre sur cette zone.\n" if auto_taken else ""
    return (
        f"{_banner(n_stars)}"
        f"📡 <b>SIGNAL D'ÉTUDE</b> · {_fr_when()}\n"
        f"{_quality_line(n_stars)}\n"
        f"{_score_line(score)}\n"
        f"📈 <b>{s.symbol}</b> · {_fr_dir(s.direction)} · {s.tf}{horizon_txt}\n"
        f"🧱 Zone : {_fr_zone(s.kind, s.pd_side)}\n"
        f"💰 Entrée : <b>{_fmt(s.entry)}</b> — {order_kind}\n"
        f"🛑 Stop : <b>{_fmt(s.sl)}</b>\n"
        f"{tp_txt}\n"
        f"{rr_txt}\n"
        f"{bias_txt}\n"
        f"{ctx_now}"
        f"{conf_txt}"
        f"{news_txt}{warn_txt}"
        f"{_measure_line(s)}\n"
        f"{_sources_line(m.get('source_status'))}\n"
        f"{auto_txt}"
        f"{TAG}")


def format_trade(row: dict, pivots: dict | None = None, scenarios: list | None = None) -> str:
    d = (row.get("dir") or "").upper()
    arrow = "🟢 ACHAT" if d in ("BUY", "1", "LONG") else ("🔴 VENTE" if d in ("SELL", "-1", "SHORT") else d)
    return (
        f"✅ <b>TRADE EXÉCUTÉ sur la DÉMO · {row.get('symbol')}</b>\n{arrow}\n"
        f"   • Entrée : {_fmt(row.get('entry'))}\n"
        f"   • Stop de protection (SL) : {_fmt(row.get('sl'))}\n"
        f"{_tp_block(scenarios, row.get('tp'))}\n"
        f"{_pivots_block(pivots)}\n"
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


_OTYPE_FR = {
    "BUY_LIMIT":  "🟢 ordre LIMITE d'achat (on attend un repli du prix)",
    "BUY_STOP":   "🟢 ordre STOP d'achat (on attend une cassure haussière)",
    "SELL_LIMIT": "🔴 ordre LIMITE de vente (on attend un repli du prix)",
    "SELL_STOP":  "🔴 ordre STOP de vente (on attend une cassure baissière)",
}


def format_order_placed(row: dict, otype: str) -> str:
    """FLUX EXÉCUTÉ : un vrai ordre (LIMITE ou STOP) vient d'être posé sur la démo. Notifié 1× à la pose."""
    label = _OTYPE_FR.get(otype, f"ordre {otype}")
    return (f"📌 <b>ORDRE PLACÉ sur la DÉMO · {row.get('symbol')}</b>\n"
            f"{label}\n"
            f"   • En attente à : <b>{_fmt(row.get('entry'))}</b>\n"
            f"   • Stop (SL) : {_fmt(row.get('sl'))} · Objectif (TP) : {_fmt(row.get('tp'))} · lot {_fmt(row.get('lot'))}\n"
            f"⏳ Il se déclenchera quand le prix vient toucher {_fmt(row.get('entry'))}. "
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
    win_pct = round(100 * wins / n, 1)
    avg_r = float(st.get("avg_r") or 0.0)
    total_r = float(st.get("total_r") or 0.0)
    gl = float(st.get("gross_loss") or 0.0)
    pf = round(float(st.get("gross_win") or 0.0) / gl, 2) if gl > 0 else "∞"
    profit = float(st.get("profit") or 0.0)
    return (f"📊 <b>Digest OMNI v2 ({days}j) — mesure honnête</b>\n"
            f"   • Trades clôturés : <b>{n}</b> · gagnés {wins} (<b>{win_pct}%</b>)\n"
            f"   • Espérance : <b>{avg_r:+.3f}R</b>/trade · cumul <b>{total_r:+.2f}R</b>\n"
            f"   • Profit factor : <b>{pf}</b> · P&L démo {profit:+.2f}$\n"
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


async def send(text: str, reply_markup: dict | None = None) -> bool:
    """reply_markup : clavier inline optionnel (JSON Telegram). Les signaux portent un bouton
    « prendre ce plan » — le callback est traité par le bot interactif (MÊME token, il polle).
    Retourne True si AU MOINS un destinataire a accepté le message : un signal = UNE
    opportunité, l'appelant ne doit consommer l'annonce que sur True."""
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
