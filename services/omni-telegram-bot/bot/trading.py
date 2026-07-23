"""Lecture SEULE de la base de trading OMNI (forward_trades) pour le tableau de bord.

Aucune ecriture, aucune action : on lit et on presente. Les vraies actions (fermer une
position, changer le risque) viendront plus tard, via un pont de commande vers l'EA + confirmation.
"""
from __future__ import annotations

import os
import time

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from .config import settings

_engine: AsyncEngine | None = None

# Cache court du snapshot live (evite un aller-retour DB a CHAQUE message de chat).
_SNAPSHOT_TTL_S = 45.0
_snapshot_cache: tuple[float, str] | None = None

REASON_FR = {
    "NO_SIGNAL": "aucune configuration valable",
    "OBS_SIGNAL": "signal observé (shadow, pas d'ordre)",
    "DIAG_NO_ORDER": "diagnostic, pas d'ordre",
    "OBS_LOT_OR_MARGIN": "shadow : lot/marge insuffisants",
    "ENTER_BUY": "ACHAT ouvert",
    "ENTER_SELL": "VENTE ouverte",
    "CLOSE": "position fermée",
    "BLOCK_MTF_CONTRA": "contre-tendance des unités de temps",
    "BLOCK_NO_OB": "pas de zone validée (achat/vente)",
    "BLOCK_DAILY_LOSS": "sécurité : perte du jour atteinte",
    "BLOCK_DRAWDOWN": "sécurité : baisse maximale atteinte",
    "BLOCK_LOSS_STREAK": "sécurité : trop de pertes de suite",
    "BLOCK_MAX_TRADES": "sécurité : nombre max de trades atteint",
    "BLOCK_EXPOSURE": "sécurité : exposition maximale",
    "BLOCK_POSITION_OPEN": "déjà une position ouverte sur la paire",
    "SPREAD_TOO_HIGH": "spread trop élevé",
    "REGIME_PAUSE": "marché en pause",
    "LOT_OR_MARGIN": "lot trop petit ou marge insuffisante",
    "GLOBAL_SL_HALT": "arrêt global de sécurité",
}


def reason_fr(code: str) -> str:
    return REASON_FR.get(code or "", (code or "").lower())


def available() -> bool:
    return bool(settings.trading_database_url)


def _get_engine() -> AsyncEngine | None:
    global _engine
    if not settings.trading_database_url:
        return None
    if _engine is None:
        # command_timeout borne chaque requete (asyncpg) : une DB lente/bloquee leve une erreur
        # au lieu de figer le chat sur le chemin critique du snapshot live.
        connect_args = {"command_timeout": 8} if "asyncpg" in settings.trading_database_url else {}
        _engine = create_async_engine(
            settings.trading_database_url, echo=False, pool_pre_ping=True, connect_args=connect_args
        )
    return _engine


async def _rows(sql: str, params: dict | None = None) -> list[dict]:
    eng = _get_engine()
    if eng is None:
        return []
    async with eng.connect() as c:
        res = await c.execute(text(sql), params or {})
        return [dict(r) for r in res.mappings().all()]


async def dashboard() -> dict | None:
    if not available():
        return None
    # 23/07 : repointé du flux LEGACY forward_trades (périmé, arrêté au 28/06) vers les VRAIS trades
    # v2 exécutés (omni_trades) + les events v2 (omni_execution_events). C'est ce qui rendait le
    # tableau de bord / historique / signaux « faux ».
    agg = await _rows(
        """
        SELECT
          (SELECT count(*) FROM omni_execution_events
             WHERE ingested_at >= now()-interval '24 hours'
               AND (reason LIKE 'ENTER%' OR reason LIKE 'ZONE_PENDING%'))              AS entered,
          count(*) FILTER (WHERE closed_at >= now()-interval '24 hours')               AS closed,
          count(*) FILTER (WHERE closed_at >= now()-interval '24 hours' AND profit>0)  AS wins,
          coalesce(round(sum(profit) FILTER (WHERE closed_at >= now()-interval '24 hours')::numeric,2),0) AS pnl24
        FROM omni_trades
        """
    )
    alltime = await _rows(
        "SELECT coalesce(round(sum(profit)::numeric,2),0) AS cum FROM omni_trades WHERE closed_at IS NOT NULL"
    )
    last = await _rows("SELECT max(ingested_at) AS last_ingest FROM omni_execution_events")
    a = agg[0] if agg else {}
    b = alltime[0] if alltime else {}
    return {
        "entered": a.get("entered", 0),
        "closed": a.get("closed", 0),
        "wins": a.get("wins", 0),
        "pnl24": a.get("pnl24", 0),
        "cumulative": b.get("cum", 0),
        "last_ingest": last[0].get("last_ingest") if last else None,
    }


async def recent_entries(limit: int = 8) -> list[dict]:
    # v2 : ordres posés/entrées, depuis les events omni_execution_events (dir est un entier signé).
    return await _rows(
        """
        SELECT event_dt AS dt, symbol,
               CASE WHEN dir >= 0 THEN 'BUY' ELSE 'SELL' END AS dir,
               entry, sl, tp, lot, risk_pct, reason
        FROM omni_execution_events
        WHERE reason LIKE 'ZONE_PENDING%' OR reason LIKE 'ENTER%'
        ORDER BY event_ms DESC LIMIT :lim
        """,
        {"lim": limit},
    )


async def recent_closes(limit: int = 8) -> list[dict]:
    # v2 : vrais trades fermés (profit réel) depuis omni_trades, pas le journal legacy.
    return await _rows(
        """
        SELECT to_char(closed_at, 'YYYY.MM.DD HH24:MI') AS dt, symbol,
               status AS exit_reason, profit, exit_price
        FROM omni_trades
        WHERE closed_at IS NOT NULL
        ORDER BY closed_at DESC LIMIT :lim
        """,
        {"lim": limit},
    )


async def day_realized() -> dict | None:
    """Réalisé du JOUR (vrais trades v2 fermés) : nombre + somme des P&L. Sert le rappel matinal.

    23/07 : repointé du journal LEGACY forward_trades (arrêté au 28/06) vers omni_trades. On compte
    les trades RÉELLEMENT fermés aujourd'hui (closed_at, timestamptz — plus de bidouille texte). Base
    absente/lente → None, et le message se rabat sur ce que l'EA sait dire (mieux qu'un chiffre inventé)."""
    if not available():
        return None
    try:
        rows = await _rows(
            "SELECT count(*) AS n, "
            "coalesce(round(sum(profit)::numeric,2),0) AS pnl "
            "FROM omni_trades "
            "WHERE closed_at IS NOT NULL "
            "AND closed_at >= date_trunc('day', now() AT TIME ZONE 'UTC')"
        )
    except Exception:
        return None
    return dict(rows[0]) if rows else None


async def signals(limit: int = 10) -> list[dict]:
    # v2 : événements récents du moteur zone (omni_execution_events), pas le journal legacy.
    return await _rows(
        """
        SELECT event_dt AS dt, symbol,
               CASE WHEN dir >= 0 THEN 'BUY' ELSE 'SELL' END AS dir,
               reason, NULL AS ai_verdict, NULL AS ai_note
        FROM omni_execution_events
        ORDER BY event_ms DESC LIMIT :lim
        """,
        {"lim": limit},
    )


async def system() -> dict | None:
    if not available():
        return None
    # v2 : comptes par motif sur les events du moteur zone (24 h), pas le journal legacy.
    counts = await _rows(
        """
        SELECT reason, count(*) AS n
        FROM omni_execution_events
        WHERE ingested_at >= now()-interval '24 hours'
        GROUP BY reason ORDER BY n DESC LIMIT 8
        """
    )
    last = await _rows("SELECT max(ingested_at) AS last_ingest FROM omni_execution_events")
    return {"last_ingest": last[0]["last_ingest"] if last else None, "counts": counts}


async def shadow_snapshot() -> dict | None:
    """Photo COMPLÈTE de la mesure Shadow du moteur zone + PF historique legacy.

    Tous les statuts sont exposés (y compris CANCELLED et AMBIGUOUS, exclus des
    stats mais qui doivent rester VISIBLES — mesure honnête)."""
    if not available():
        return None
    try:
        rows = await _rows(
            """
            SELECT
              count(*) AS total,
              count(*) FILTER (WHERE created_at >= now()-interval '24 hours') AS new_24h,
              count(*) FILTER (WHERE status IN ('TP_HIT','SL_HIT','EXPIRED')) AS final,
              count(*) FILTER (WHERE status='TP_HIT') AS tp_hit,
              count(*) FILTER (WHERE status='SL_HIT') AS sl_hit,
              count(*) FILTER (WHERE status='EXPIRED') AS expired,
              count(*) FILTER (WHERE status='CANCELLED') AS cancelled,
              count(*) FILTER (WHERE status='AMBIGUOUS_FILL_BAR') AS ambiguous,
              count(*) FILTER (WHERE status='PENDING_FILL') AS waiting_entry,
              count(*) FILTER (WHERE status='PENDING_MORE_BARS') AS observing,
              count(*) FILTER (WHERE fill_dt IS NOT NULL) AS filled,
              count(*) FILTER (WHERE resolved_at >= now()-interval '24 hours') AS resolved_24h,
              coalesce(round(sum(result_r) FILTER (
                WHERE status IN ('TP_HIT','SL_HIT','EXPIRED'))::numeric, 2), 0) AS sum_r,
              count(*) FILTER (WHERE ai_completed_at IS NOT NULL) AS ai_reviewed,
              max(created_at) AS latest,
              max(resolved_at) AS last_resolved
            FROM omni_setups
            """
        )
        legacy = await _rows(
            """
            SELECT
              count(*) FILTER (
                WHERE status IN ('TP_HIT','SL_HIT','EXPIRED') AND result_r IS NOT NULL
              ) AS resolved,
              round(
                (sum(result_r) FILTER (
                  WHERE status IN ('TP_HIT','SL_HIT','EXPIRED') AND result_r>0
                ))
                / nullif(-sum(result_r) FILTER (
                  WHERE status IN ('TP_HIT','SL_HIT','EXPIRED') AND result_r<0
                ),0),
                2
              ) AS profit_factor
            FROM shadow_outcomes
            """
        )
    except Exception:
        return None
    current = rows[0] if rows else {}
    historical = legacy[0] if legacy else {}
    return {**current, **historical}


def _freshness(last_ingest) -> str:
    """Age de la derniere donnee, en clair, pour que l'IA sache si l'etat live est frais ou perime."""
    if not last_ingest:
        return "aucune donnee recue pour l'instant"
    try:
        from datetime import datetime, timezone

        age = datetime.now(timezone.utc) - last_ingest
        mins = int(age.total_seconds() // 60)
    except Exception:
        return f"derniere donnee: {last_ingest}"
    if mins < 2:
        return "flux a jour (< 2 min)"
    if mins < 90:
        return f"derniere donnee il y a {mins} min"
    hrs = mins // 60
    if hrs < 48:
        return f"derniere donnee il y a {hrs} h (flux peut-etre en retard)"
    return f"derniere donnee il y a {hrs // 24} j (flux probablement arrete)"


async def _build_snapshot() -> str:
    """Assemble un bloc texte compact de l'etat live OMNI, injecte dans le prompt IA.

    Objectif : que l'IA reponde EN CONNAISSANT le compte, les trades et les garde-fous, au lieu de
    parler comme une IA externe. On reste factuel et compact (limite tokens/latence).
    """
    env = (settings.environment or "demo").upper()
    if not available():
        return (
            "ETAT LIVE OMNI : base de trading non connectee. "
            f"Compte cible = {env}. Je peux expliquer la methode, la charte et le fonctionnement du "
            "systeme, mais je n'ai PAS l'etat live (compte, positions, trades). Dis-le honnetement si "
            "on te demande un chiffre live, et ne l'invente pas."
        )

    d = await dashboard()
    sysd = await system()
    zone = await shadow_snapshot()
    # Bornes 48h : on ne veut pas presenter une entree vieille d'une semaine comme etat "live".
    entries = await _rows(
        "SELECT dt, symbol, dir, entry, sl, tp, risk_pct FROM forward_trades "
        "WHERE reason LIKE 'ENTER%' AND ingest_at >= now()-interval '48 hours' "
        "ORDER BY dt DESC LIMIT 5"
    )
    closes = await _rows(
        "SELECT dt, symbol, exit_reason, profit FROM forward_trades "
        "WHERE reason='CLOSE' AND ingest_at >= now()-interval '48 hours' "
        "ORDER BY dt DESC LIMIT 5"
    )
    sigs = await signals(8)

    lines: list[str] = [f"ETAT LIVE OMNI (compte {env}, lecture seule) :"]

    # COMPTE EN DIRECT : ACCT.txt est ecrit par l'EA en continu et monte en lecture seule
    # dans ce conteneur — c'est le canal LE PLUS FRAIS, il fait foi sur l'etat du compte.
    from . import market_context  # import local : aucun cycle au chargement du module
    acct_path = os.path.join(settings.mt5_files_dir, "ACCT.txt")
    acct = market_context.parse_acct(market_context.read_file(acct_path))
    if acct.get("equity"):
        try:
            age_min = max(0, int((time.time() - os.path.getmtime(acct_path)) // 60))
            age_txt = f"il y a {age_min} min" if age_min < 90 else f"il y a {age_min // 60} h"
        except OSError:
            age_txt = "age inconnu"
        lines.append(
            f"- COMPTE EN DIRECT (source EA, {age_txt} — CE canal fait foi) : "
            f"equite {acct.get('equity')}$, solde {acct.get('balance')}$, "
            f"positions zone ouvertes {acct.get('zpos', '0')}, ordres zone en attente "
            f"{acct.get('zpending', '0')}, risque engage {acct.get('zrisk', '0')}%, "
            f"resultat du jour {acct.get('zday_profit', '0')}%/-{acct.get('zday_loss', '0')}%."
        )

    if d:
        wr = f"{round(100 * d['wins'] / d['closed'])}%" if d.get("closed") else "n/a"
        lines.append(
            f"- 24h : {d['entered']} ouverts, {d['closed']} fermes ({wr} gagnes), P&L 24h {d['pnl24']}$ ; "
            f"resultat cumule (toutes strategies) {d['cumulative']}$."
        )
    if sysd:
        lines.append(
            f"- Fraicheur du JOURNAL LEGACY forward_trades (pas du systeme entier) : "
            f"{_freshness(sysd.get('last_ingest'))}. Un journal legacy en retard est NORMAL "
            f"le week-end ou depuis la refonte zone — ne dis pas que tu n'as pas d'acces live "
            f"tant que le COMPTE EN DIRECT ci-dessus est frais."
        )
    if zone and zone.get("latest"):
        lines.append(f"- Dernier scenario zone cree : {zone['latest']:%d/%m %H:%M} UTC.")
    if zone:
        lines.append(
            "- Moteur ZONE (mesure shadow) : "
            f"{zone.get('waiting_entry', 0)} setups attendent leur prix, "
            f"{zone.get('observing', 0)} trades remplis en observation, "
            f"{zone.get('final', 0)} resultats definitifs "
            f"(TP {zone.get('tp_hit', 0)} / SL {zone.get('sl_hit', 0)} / expires {zone.get('expired', 0)}), "
            f"{zone.get('cancelled', 0)} jamais remplis, {zone.get('ambiguous', 0)} ambigus exclus."
        )

    # Garde-fou charte : le pont MT5 n'est pas encore la, donc on n'a PAS l'etat des positions
    # reellement ouvertes en direct. Les lignes ci-dessous sont du JOURNAL, pas des positions confirmees.
    lines.append(
        "- Positions ouvertes en DIRECT : non disponibles (pont MT5 a venir). Ne presente jamais une "
        "entree du journal comme une position ouverte confirmee ; certaines peuvent etre deja cloturees."
    )

    if entries:
        parts = []
        for r in entries:
            snd = "ACHAT" if (r.get("dir") or "").upper() == "BUY" else "VENTE"
            parts.append(
                f"{r['symbol']} {snd} @ {r['entry']} (SL {r['sl']} / TP {r['tp']}, {r.get('risk_pct')}% risque)"
            )
        lines.append("- Entrees postees (journal, 48h) : " + " ; ".join(parts) + ".")
    else:
        lines.append("- Entrees postees (journal, 48h) : aucune.")

    if closes:
        parts = []
        for r in closes:
            pnl = r.get("profit")
            tag = "gain" if (pnl or 0) > 0 else ("perte" if (pnl or 0) < 0 else "flat")
            parts.append(f"{r['symbol']} {pnl}$ ({tag}, {r.get('exit_reason') or '—'})")
        lines.append("- Trades fermes (journal, 48h) : " + " ; ".join(parts) + ".")

    # Garde-fous / rejets : ce qui a BLOQUE des entrees dit l'etat de prudence du systeme.
    if sysd and sysd.get("counts"):
        blocks = [c for c in sysd["counts"] if (c.get("reason") or "").startswith("BLOCK_")]
        if blocks:
            lines.append(
                "- Garde-fous / rejets 24h : "
                + " ; ".join(f"{reason_fr(c['reason'])} x{c['n']}" for c in blocks)
                + "."
            )

    # Signaux avec verdict IA de sizing (le SEUL role IA sur l'entree, cf. charte).
    verdicts = [s for s in sigs if s.get("ai_verdict")]
    if verdicts:
        v = verdicts[0]
        lines.append(
            f"- Dernier verdict IA de sizing : {v['symbol']} -> {v['ai_verdict']} (note {v.get('ai_note')})."
        )

    lines.append(
        "Sers-toi de ces chiffres quand on te parle du compte ou des trades ; ne les depasse pas et "
        "n'en invente pas d'autres."
    )
    return "\n".join(lines)


async def live_snapshot() -> str:
    """Snapshot live OMNI, avec cache court pour ne pas taper la DB a chaque message.

    On ne met en cache QUE les snapshots reussis : un echec transitoire ne doit pas priver l'IA de
    contexte pendant tout le TTL (la DB peut recuperer des le tour suivant). En cas d'echec on
    journalise et on ressert le dernier snapshot connu (meme perime) plutot qu'un message vide.
    """
    global _snapshot_cache
    now = time.monotonic()
    if _snapshot_cache and (now - _snapshot_cache[0]) < _SNAPSHOT_TTL_S:
        return _snapshot_cache[1]
    try:
        snap = await _build_snapshot()
    except Exception as e:
        try:
            from . import db

            await db.log_error("trading.snapshot", type(e).__name__)
        except Exception:
            pass
        if _snapshot_cache:
            return (
                _snapshot_cache[1]
                + "\n(NB: rafraichissement du live en echec a l'instant ; chiffres possiblement un peu dates.)"
            )
        return (
            "ETAT LIVE OMNI : etat live temporairement indisponible (erreur de lecture). "
            "Reponds sur la methode et le systeme, et dis que le live n'est pas joignable la maintenant."
        )
    _snapshot_cache = (now, snap)
    return snap


def cached_snapshot() -> str | None:
    """Dernier snapshot connu (meme perime), pour degrader proprement en cas de lenteur/timeout."""
    return _snapshot_cache[1] if _snapshot_cache else None


_FINAL = "status IN ('TP_HIT','SL_HIT','EXPIRED','BOTH_HIT_SAME_BAR') AND result_r IS NOT NULL"

# Confluences annotées dans le JSON shadow (clés VÉRIFIÉES en base le 20/07) : pour chacune,
# l'espérance des setups résolus qui la portaient — la mesure dira si elle mérite du poids.
_CONFLUENCES = [
    ("OTE (retracement 62-79 %)", "(shadow->'fusion'->'ote'->>'in_ote')::boolean"),
    ("Filtre hebdo W1 aligné", "(shadow->'fusion'->>'weekly_aligned')::boolean"),
    ("Régime EMA50 aligné", "(shadow->'fusion'->'ma_regime'->>'aligned')::boolean"),
    ("Niveau rond proche", "(shadow->'fusion'->'round'->>'near')::boolean"),
    ("TP atteignable dans l'ADR", "(shadow->>'adr_tp_ok')::boolean"),
    ("Bougie anormale (garde-fou)", "(shadow->>'abnormal_candle')::boolean"),
]


async def modules_snapshot(days: int = 90) -> dict | None:
    """Photo de TOUS les procès de mesure en cours (moteurs, variantes, confluences, gate).

    Chaque section est indépendante et fail-safe : une requête qui échoue (colonne/vue absente)
    rend simplement sa section vide — jamais d'erreur utilisateur."""
    if not available():
        return None
    out: dict = {"days": days, "engines": [], "variants": [], "confluences": [], "gate": []}
    try:
        out["engines"] = await _rows(
            f"""
            SELECT CASE WHEN tag='RANGE_SHADOW' THEN 'range'
                        WHEN tag='D1_ZONE_SHADOW' THEN 'd1'
                        ELSE 'trend' END AS moteur,
              count(*) FILTER (WHERE {_FINAL}) AS n,
              count(*) FILTER (WHERE {_FINAL} AND result_r>0) AS wins,
              coalesce(round(sum(result_r) FILTER (WHERE {_FINAL})::numeric,2),0) AS sum_r,
              count(*) FILTER (WHERE status IN ('PENDING_FILL','PENDING_MORE_BARS')) AS pending
            FROM omni_setups
            WHERE created_at > now() - make_interval(days => :d)
            GROUP BY 1 ORDER BY 1
            """, {"d": days})
    except Exception:
        pass
    try:
        out["variants"] = await _rows("SELECT * FROM v_omni_variant_kpi ORDER BY variant_name")
    except Exception:
        pass
    for label, expr in _CONFLUENCES:
        try:
            rows = await _rows(
                f"""
                SELECT count(*) AS n, count(*) FILTER (WHERE result_r>0) AS wins,
                       coalesce(round(sum(result_r)::numeric,2),0) AS sum_r
                FROM omni_setups
                WHERE {_FINAL} AND {expr}
                  AND created_at > now() - make_interval(days => :d)
                """, {"d": days})
            if rows:
                out["confluences"].append({"label": label, **rows[0]})
        except Exception:
            continue
    try:
        out["gate"] = await _rows(
            f"""
            SELECT coalesce(tag,'?') AS tag, count(*) AS n,
                   count(*) FILTER (WHERE result_r>0) AS wins,
                   round(sum(result_r)::numeric,2) AS sum_r,
                   round(coalesce(sum(result_r) FILTER (WHERE result_r>0)
                         / nullif(-sum(result_r) FILTER (WHERE result_r<0),0), 999)::numeric,2) AS pf
            FROM omni_setups
            WHERE {_FINAL} AND coalesce(resolved_at,updated_at) > now()-interval '90 days'
            GROUP BY 1 ORDER BY 2 DESC
            """)
    except Exception:
        pass
    return out


async def recent_headlines(limit: int = 6) -> list[dict]:
    """Derniers titres d'actualité (flux Finnhub observé, table fh_news) pour le brief.

    Titres souvent en anglais : c'est l'IA du brief qui traduit/résume en français."""
    try:
        return await _rows(
            "SELECT dt, category, headline, source FROM fh_news "
            "WHERE dt >= now()-interval '24 hours' ORDER BY dt DESC LIMIT :lim",
            {"lim": limit},
        )
    except Exception:
        return []


async def source_health(limit: int = 8) -> list[dict]:
    """REPLI de /sources : dernier `source_status` capturé avec un setup Shadow (24 h).

    La source de vérité est désormais le fichier SOURCES_STATUS.json du cerveau
    (`bot.sources_index`) : lui est frais MÊME sans signal. Cette requête ne sert que
    lorsque le fichier manque.

    Trois bugs corrigés le 20/07 (la vue était TOUJOURS vide) :
      1. le chemin JSON était `{synergy,source_status}` alors que le cerveau écrit
         `source_status` au PREMIER niveau de `shadow` → aucune ligne ne remontait ;
      2. aucune fenêtre temporelle : un relevé d'il y a trois semaines passait pour l'état du jour ;
      3. `DISTINCT ON (symbol) … LIMIT` gardait les symboles par ordre ALPHABÉTIQUE — on veut
         les plus RÉCENTS, d'où le tri final sur created_at (le DISTINCT ON impose son propre
         ORDER BY, il faut donc re-trier dans la requête englobante).
    NB : `shadow->'source_status' IS NOT NULL` est l'équivalent portable de
    `shadow ? 'source_status'` (fonctionne aussi si la colonne est en `json` et non `jsonb`).
    """
    try:
        return await _rows(
            """
            SELECT symbol, created_at, sources FROM (
              SELECT DISTINCT ON (symbol)
                symbol,
                created_at,
                shadow->'source_status' AS sources
              FROM omni_setups
              WHERE shadow->'source_status' IS NOT NULL
                AND created_at >= now() - interval '24 hours'
              ORDER BY symbol, created_at DESC
            ) t
            ORDER BY created_at DESC
            LIMIT :lim
            """,
            {"lim": limit},
        )
    except Exception:
        return []
