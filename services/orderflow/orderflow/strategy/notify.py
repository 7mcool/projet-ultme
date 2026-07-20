"""Notification Telegram via le bot OMNI (toi + oncle). DEUX flux clairs, données COMPLÈTES + utiles,
jargon gardé mais expliqué en FRANÇAIS SIMPLE pour étudier soi-même :
- ✅ TRADE EXÉCUTÉ (démo) : ce qui a été pris sur la démo + scénarios multi-TP (pivots S/R, style Exness).
- 📡 SIGNAL À ÉTUDIER : note ⭐ graduée + contexte ACTUEL (prix/distance/statut) + pivots + synergie TC/TV
  + scénarios multi-TP → décision humaine. (+ commentaire IA en message séparé.)
Ancrage honnête : tag obligatoire, pas un conseil.
"""
from __future__ import annotations

import json
import logging

import httpx

from ..config import settings
from .types import Setup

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


def _fr_zone(kind: str, pd_side: str) -> str:
    z = "Order Block (zone d'achat/vente institutionnelle)" if kind == "OB" else "FVG (déséquilibre de prix, zone fraîche)"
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


def _guard_label(reason: str) -> str:
    if not reason:
        return ""
    if reason == "BLOCK_MARKET_CLOSED":
        return "marché fermé"
    if reason.startswith("BLOCK_NEWS"):
        return "annonce importante ou données news indisponibles"
    return {
        "BLOCK_DAILY_LOSS": "limite de perte quotidienne atteinte",
        "BLOCK_DAILY_TARGET": "objectif quotidien atteint",
        "BLOCK_LOSS_STREAK": "série de pertes maximale atteinte",
        "BLOCK_CLUSTER": "trop d'expositions simultanées",
        "BLOCK_EXPOSURE": "plafond de risque total atteint",
        "BLOCK_ACCOUNT_EXPOSURE": "risque total du compte trop élevé ou position sans stop",
        "BLOCK_OF_MISSING": "order flow crypto absent",
        "BLOCK_OF_STALE": "order flow crypto périmé",
        "BLOCK_LTF_MISSING": "bougies courtes absentes",
        "BLOCK_LTF_STALE": "bougies courtes périmées",
        "BLOCK_LTF_INVALID": "bougies courtes invalides",
        "BLOCK_EXPIRY_TOO_SOON": "signal presque expiré",
        "BLOCK_EXPIRY_UNSUPPORTED": "expiration d'ordre non prise en charge par le courtier",
    }.get(reason, reason)


def _order_label(kind: str) -> str:
    if kind == "stop":
        return "Entrée théorique (ordre stop, après cassure)"
    return "Entrée théorique (ordre limite, sur repli)"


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


def format_signal(s: Setup) -> str:
    """Format COURT (décision utilisateur 19/07) : score, plan, objectifs, biais — l'essentiel.
    Le contexte verbeux (pivots complets, sources, fusion) sort du message ; le commentaire IA
    séparé reste là pour creuser."""
    m = s.meta or {}
    score = int(m.get("score100", 0) or 0)
    n_stars = int(m.get("stars", 0) or 0)
    guard = s.guard_reason or m.get("guard_reason", "")
    mode = m.get("execution_mode", "shadow_only")

    # Objectifs techniques compacts : "TP1 29098.29 (R1) · TP2 ... " + meilleur R:R en info
    sc = m.get("tp_scenarios") or []
    if sc:
        tp_txt = "🎯 " + " · ".join(
            f"<b>{t['name']}</b> {_fmt(t['price'])} ({t.get('kind', '')})" for t in sc[:3])
        best_r = max((t.get("r") or 0) for t in sc[:3])
        rr_txt = f"⚖️ TP de l'ordre : <b>1R fixe</b> (règle mesurée) · meilleur objectif ≈ {best_r}R (info)"
    else:
        tp_txt = f"🎯 TP : {_fmt(s.tp)}"
        rr_txt = "⚖️ TP de l'ordre : <b>1R fixe</b> (règle mesurée)"

    d1_ok = " ✅" if s.bias_d1 == s.direction else ""
    bias_txt = f"🌍 Biais : Jour {_fr_bias(s.bias_d1)}{d1_ok} · 4h {_fr_bias(s.bias_h4)}"

    cur, dist, status = m.get("cur_price"), m.get("dist_atr"), m.get("status", "")
    ctx_now = (f"📍 Prix : {_fmt(cur)} → <b>{status}</b> (entrée à {dist}·ATR)"
               if cur is not None else "")

    news = m.get("news") or {}
    news_txt = f"\n🗞️ {news['label']}" if news.get("label") else ""
    warn = []
    if m.get("abnormal_candle"):
        warn.append("⚠️ bougie anormale (gros pic = piège possible)")
    if m.get("adr_tp_ok") is False:
        warn.append("⚠️ objectif au-delà de l'amplitude moyenne du jour")
    warn_txt = ("\n" + "\n".join(warn)) if warn else ""
    if guard:
        execution = (f"🚫 Exécution bloquée : <b>{_guard_label(guard)}</b>. "
                     "Le scénario reste enregistré et mesuré en Shadow.")
    elif mode == "demo_requested":
        execution = ("🧪 Exécution démo autorisée : l'EA vérifiera encore toutes ses limites "
                     "avant de poser un ordre.")
    else:
        execution = "👁 Mode Shadow : <b>aucun ordre demandé</b>, scénario observé uniquement."
    order_kind = "ordre limite (repli)" if m.get("order_kind", "limit") == "limit" else "ordre stop (cassure)"
    return (
        f"{_banner(n_stars)}"
        f"📡 <b>IDÉE DE TRADE TELEGRAM À ÉTUDIER</b>\n"
        f"Ce message n'est pas un trade exécuté par EA_OMNI.\n"
        f"{_score_line(score)}\n"
        f"📈 <b>{s.symbol}</b> · {_fr_dir(s.direction)} · {s.tf}\n"
        f"💰 Entrée : <b>{_fmt(s.entry)}</b> — {order_kind}\n"
        f"🛑 Stop : <b>{_fmt(s.sl)}</b>\n"
        f"{tp_txt}\n"
        f"{rr_txt}\n"
        f"{bias_txt}\n"
        f"{ctx_now}"
        f"{news_txt}{warn_txt}\n"
        f"{execution}\n"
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
    """Bouton « prendre CE plan » sous un signal : le callback embarque le plan exact
    (symbole, sens, entrée, SL) — le bot interactif le transforme en ordre LIMITE après
    confirmation + re-validation EA. None si le callback dépasserait 64 octets."""
    data = f"tgs:{s.symbol}:{s.direction}:{round(s.entry, 5)}:{round(s.sl, 5)}"
    if len(data.encode()) > 64:
        return None
    return {"inline_keyboard": [[
        {"text": "✋ Prendre CE plan (limite/stop auto)", "callback_data": data},
    ]]}
