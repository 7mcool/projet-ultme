"""Résolveur des setups OMNI v2 — FERME la boucle de mesure (la brique qui manquait).

Constat : `omni_setups` était write-only. `storage.load_pending_setups()` / `resolve_setup_row()` /
`resolved_outcomes_by_tag()` existaient, et `gate.gate_map()` (runner) attend ces issues par TAG pour
décider qu'une brique reste active ou passe en shadow — mais AUCUN module ne résolvait les setups.
Résultat : la mesure ne gouvernait jamais. Ce module fournit la pièce manquante.

Méthode (honnête, conservatrice) : on rejoue les bougies H4 exportées par l'EA POSTÉRIEURES au signal,
SELON LE TYPE D'ORDRE (limit = le prix vient à l'entrée ; stop = le prix casse le déclencheur), en
honorant l'annulation de l'ordre (lifecycle_closed_at). Si SL et TP sont touchés dans la même bougie,
on tranche en SL (pessimiste : l'ordre intra-bougie est inconnu). Jamais rempli → CANCELLED, result_r
NULL (aucun trade : même convention que le résolveur M1 du VPS — un non-trade n'entre pas chez le juge).

Fonctions PURES (`resolve_on_bars`) → testables ; l'I/O (DB + lecture BARS) est isolé dans `run()`.
"""
from __future__ import annotations

import asyncio
import logging

from ..config import settings
from ..storage import Storage, is_final_resolution
from .bars import read_bars

log = logging.getLogger("orderflow.strategy.omni_setups_resolve")

DEFAULT_HORIZON = 24        # bougies H4 ≈ 4 jours (durée de vie « swing » d'un setup)


def resolve_on_bars(direction: str, entry: float, sl: float, tp: float, bars: list,
                    horizon: int = DEFAULT_HORIZON, post_bars: int | None = None,
                    order_kind: str = "limit", cancel_ms: int | None = None) -> dict:
    """Résout UN setup sur les bougies POSTÉRIEURES au signal, SELON SON TYPE D'ORDRE.

    `order_kind` (corrigé le 21/07) : « limit » = on attend que le prix VIENNE à l'entrée ;
    « stop » (scénario B, cassure) = on attend que le prix TRAVERSE le déclencheur dans le sens du
    trade. Avant cette correction, TOUT était simulé en limite : un BUY-stop posé AU-DESSUS du prix
    était « rempli » par la toute première bougie (son low est mécaniquement sous le déclencheur),
    puis un simple repli écrivait SL_HIT −1R pour un trade qui n'a jamais pu exister.

    `cancel_ms` = lifecycle_closed_at (l'EA a ANNULÉ l'ordre à cet instant) : un remplissage ne
    peut être crédité que sur une bougie OUVERTE avant l'annulation — c'est la promesse écrite
    dans storage.mark_setup_lifecycle_closed, qui n'était pas honorée ici.

    Retourne {status, result_r, fill_ts, mfe_r, mae_r, post_sl_mfe_r} :
      - CANCELLED          : jamais rempli (horizon écoulé ou ordre annulé) → result_r None :
                             AUCUN trade n'a eu lieu — même mot que le résolveur M1 du VPS.
                             (Avant : EXPIRED 0R ici, CANCELLED là-bas — le même statut avait deux
                             sens opposés dans la même table, et le juge comptait des non-trades.)
      - TP_HIT / SL_HIT    : ±R réel (result_r = (sortie−entrée)/risque, signe-correct long ET short)
      - BOTH_HIT_SAME_BAR  : SL et TP dans la même bougie → tranché en perte (conservateur)
      - PENDING_MORE_BARS  : rempli mais pas encore sorti (on re-résoudra avec plus de bougies)
    Sur la BOUGIE DE REMPLISSAGE, une sortie du CÔTÉ D'OÙ VIENT LE PRIX est indémontrable (l'ordre
    intra-bougie est inconnu : le TP d'une limite a pu être touché AVANT que l'entrée ne soit
    remplie ; le SL d'un stop a pu l'être AVANT la cassure) → on ne la crédite pas, la bougie
    suivante tranchera. Le côté OPPOSÉ, lui, exige d'avoir traversé l'entrée : il est prouvable.
    mfe_r/mae_r = excursions max favorable/adverse APRÈS remplissage, en R (mesure de la gestion).
    post_sl_mfe_r = meilleur gain atteint APRÈS que le stop ait été touché, en R (audit des stops :
    « bruit » si le prix repartait chercher l'objectif, « vraie invalidation » sinon). None si le
    stop n'a pas été touché, ou si aucune bougie ne suit le stop dans l'horizon (rien à mesurer).
    """
    risk = abs(entry - sl)
    out = {"status": "PENDING_MORE_BARS", "result_r": None, "fill_ts": None, "mfe_r": None,
           "mae_r": None, "post_sl_mfe_r": None}
    if risk <= 0 or not bars:
        return out
    long = str(direction).lower() in ("long", "1", "buy")
    is_stop = str(order_kind or "limit").lower() == "stop"
    filled = False
    fill_idx: int | None = None
    mfe = mae = 0.0
    window = bars[:horizon]
    stop_idx: int | None = None
    for bar_i, b in enumerate(window):
        if not filled:
            if cancel_ms is not None and b.ts > cancel_ms:
                # l'ordre n'existait plus quand cette bougie s'est ouverte → il ne sera JAMAIS rempli
                out.update(status="CANCELLED", result_r=None)
                return out
            if is_stop:
                touched = (b.high >= entry) if long else (b.low <= entry)   # cassure du déclencheur
            else:
                touched = (b.low <= entry) if long else (b.high >= entry)   # repli vers la limite
            if not touched:
                continue
            filled = True
            fill_idx = bar_i
            out["fill_ts"] = b.ts
        # excursions (en R) depuis l'entrée, une fois rempli
        fav = (b.high - entry) if long else (entry - b.low)
        adv = (b.low - entry) if long else (entry - b.high)
        mfe = max(mfe, fav / risk)
        mae = min(mae, adv / risk)
        hit_sl = (b.low <= sl) if long else (b.high >= sl)
        hit_tp = (b.high >= tp) if long else (b.low <= tp)
        if bar_i == fill_idx:
            # bougie de remplissage : le côté d'où VIENT le prix est indémontrable (voir docstring).
            # Limite : le prix arrive du côté du TP → un TP seul n'est pas crédité ici.
            # Stop : le prix arrive du côté du SL → un SL seul n'est pas crédité ici.
            if not is_stop and hit_tp and not hit_sl:
                continue
            if is_stop and hit_sl and not hit_tp:
                continue
        if hit_sl and hit_tp:
            out.update(status="BOTH_HIT_SAME_BAR", result_r=round(-abs(entry - sl) / risk, 4))
            stop_idx = bar_i
            break
        if hit_sl:
            out.update(status="SL_HIT", result_r=round((sl - entry) / risk if long else (entry - sl) / risk, 4))
            stop_idx = bar_i
            break
        if hit_tp:
            out.update(status="TP_HIT", result_r=round((tp - entry) / risk if long else (entry - tp) / risk, 4))
            break
    if not filled:
        # l'horizon est écoulé sans remplissage → l'ordre est mort sans trade : CANCELLED, pas de R
        if len(bars) >= horizon:
            out.update(status="CANCELLED", result_r=None)
        return out
    out["mfe_r"] = round(mfe, 4)
    out["mae_r"] = round(mae, 4)
    if stop_idx is not None:
        # AUDIT DES STOPS (cours) : ce que le prix a fait APRÈS le stop. On mesure sur les bougies
        # qui SUIVENT celle du stop, dans le même horizon. Aucune bougie après → None (rien mesuré,
        # surtout pas 0 : un 0 se lirait « le prix n'est jamais reparti », ce qu'on ignore).
        # FENÊTRE BORNÉE (corrigé le 21/07). Sans borne, on mesurait l'excursion maximale sur TOUTE
        # la série restante — jusqu'à 5 jours — et on obtenait des « +13,93R après le stop » qui ne
        # veulent rien dire. La question des cours est « le stop était-il mal placé ? », c'est-à-dire
        # « le prix est-il revenu chercher notre objectif PEU APRÈS ». Au-delà de quelques heures,
        # ce n'est plus notre trade, c'est un autre marché.
        after = window[stop_idx + 1:]
        if post_bars is not None and post_bars > 0:
            after = after[:post_bars]
        if after:
            best = max((b.high - entry) if long else (entry - b.low) for b in after)
            out["post_sl_mfe_r"] = round(best / risk, 4)
    return out


def _bar_step_ms(bars: list) -> int:
    """Durée d'une bougie de la série, inférée du pas entre les deux premières (0 si inconnue)."""
    return int(bars[1].ts - bars[0].ts) if len(bars) >= 2 else 0


async def run(storage: Storage | None = None, limit: int = 500, horizon: int = DEFAULT_HORIZON) -> dict:
    """Résout tous les setups en attente à partir des BARS H4 exportées. Retourne un compteur par statut.
    `storage` : réutilise le pool du runner si fourni (sinon en ouvre un — usage CLI/cron)."""
    if storage is None:
        storage = Storage()
        await storage.connect()
    if storage.pool is None:
        log.info("résolveur : Postgres désactivé — rien à faire.")
        return {}
    pending = await storage.load_pending_setups(limit)
    bars_cache: dict[str, list] = {}
    counts: dict[str, int] = {}
    for row in pending:
        sym = row.get("symbol")
        if not sym or row.get("entry") is None or row.get("sl") is None or row.get("tp") is None:
            continue
        # Le résolveur M1 du VPS voit l'intérieur des bougies : sa résolution fait FOI. Si la ligne
        # est déjà finale et chiffrée, on ne la retouche pas (même garde côté SQL dans storage).
        if is_final_resolution(row.get("status"), row.get("result_r")):
            counts["SKIPPED_M1"] = counts.get("SKIPPED_M1", 0) + 1
            continue
        if sym not in bars_cache:
            bars_cache[sym] = read_bars(settings.crypto_bridge_dir, sym, "H4")
        allbars = bars_cache[sym]
        sig = row.get("signal_dt")
        sig_ms = int(sig.timestamp() * 1000) if sig is not None else 0
        # COUVERTURE (21/07) : la série doit REMONTER jusqu'au signal (tolérance : un pas de
        # bougie — un signal tombé juste avant la 1re bougie n'a rien manqué). Si elle commence
        # bien après (export peu profond, vieux setup), « rejouer » depuis sa première bougie
        # créditerait un remplissage des jours après le vrai signal — on n'écrit rien plutôt
        # qu'un faux.
        if not allbars or allbars[0].ts - sig_ms > _bar_step_ms(allbars):
            counts["SANS_COUVERTURE"] = counts.get("SANS_COUVERTURE", 0) + 1
            continue
        future = [b for b in allbars if b.ts > sig_ms]      # STRICTEMENT après le signal (pas de look-ahead)
        if not future:
            continue
        lc = row.get("lifecycle_closed_at")
        cancel_ms = int(lc.timestamp() * 1000) if lc is not None else None
        r = resolve_on_bars(row["dir"], float(row["entry"]), float(row["sl"]), float(row["tp"]),
                            future, horizon=horizon,
                            order_kind=row.get("order_kind") or "limit", cancel_ms=cancel_ms)
        if r["status"] == "PENDING_MORE_BARS":
            counts["PENDING_MORE_BARS"] = counts.get("PENDING_MORE_BARS", 0) + 1
            continue                                        # on attend plus de bougies, rien à écrire
        fill_dt = None
        if r["fill_ts"]:
            import datetime as _dt
            fill_dt = _dt.datetime.fromtimestamp(r["fill_ts"] / 1000, _dt.timezone.utc)
        await storage.resolve_setup_row(int(row["id"]), r["status"], r["result_r"],
                                        fill_dt, r["mfe_r"], r["mae_r"],
                                        post_sl_mfe_r=r.get("post_sl_mfe_r"))
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    if counts:
        log.info("setups résolus : %s", counts)
    return counts


def _cf_horizon() -> int:
    """Fenêtre du contrefactuel = la VALIDITÉ de la zone (`strategy_zone_expiry_hours`), en bougies H4.

    « Si on avait laissé la limite travailler AUSSI LONGTEMPS QUE LA ZONE ÉTAIT VALIDE » — pas au-delà :
    passé l'expiration, l'ordre aurait été retiré de toute façon, et ce ne serait plus notre setup mais
    un autre marché. Repli 48 h si le réglage est illisible."""
    try:
        hours = int(settings.strategy_zone_expiry_hours)
    except (TypeError, ValueError):
        hours = 48
    return max(1, hours // 4)


async def run_counterfactual(storage: Storage | None = None, limit: int = 500,
                             horizon: int | None = None) -> dict:
    """CONTREFACTUEL DES ORDRES JAMAIS REMPLIS — « et si la limite ANNULÉE avait été laissée à
    travailler sur sa fenêtre de validité ? ».

    Répond à « nos limites sont-elles bien placées ou trop gourmandes ? » SANS polluer la mesure R :
    on n'écrit QUE cf_status/cf_result_r/cf_fill_dt, jamais status/result_r (un non-trade n'entre pas
    chez le juge PF/espérance — c'est la convention du résolveur). On rejoue la MÊME fonction pure
    `resolve_on_bars`, mais `cancel_ms=None` : on RETIRE l'annulation, c'est tout l'objet de la mesure.
      - NEVER_TOUCHED : le prix n'est jamais venu à l'entrée même en laissant vivre → patience justifiée.
      - TP_HIT        : la limite aurait GAGNÉ (gagnant manqué — annulation/limite peut-être trop prudente).
      - SL_HIT / BOTH_HIT_SAME_BAR : la limite aurait PERDU (perte évitée — tant mieux qu'elle n'ait pas pris).
    Write-once : une ligne déjà mesurée (cf_status non NULL) est ignorée. PENDING_MORE_BARS → on repassera.
    """
    if storage is None:
        storage = Storage()
        await storage.connect()
    if storage.pool is None:
        log.info("contrefactuel : Postgres désactivé — rien à faire.")
        return {}
    if horizon is None:
        horizon = _cf_horizon()
    import datetime as _dt
    rows = await storage.load_unfilled_setups(limit)
    bars_cache: dict[str, list] = {}
    counts: dict[str, int] = {}
    for row in rows:
        sym = row.get("symbol")
        if not sym or row.get("entry") is None or row.get("sl") is None or row.get("tp") is None:
            continue
        if sym not in bars_cache:
            bars_cache[sym] = read_bars(settings.crypto_bridge_dir, sym, "H4")
        allbars = bars_cache[sym]
        sig = row.get("signal_dt")
        sig_ms = int(sig.timestamp() * 1000) if sig is not None else 0
        # Même garde de couverture que `run()` : la série doit remonter jusqu'au signal, sinon rejouer
        # depuis sa première bougie créditerait un remplissage des jours après le vrai signal.
        if not allbars or allbars[0].ts - sig_ms > _bar_step_ms(allbars):
            counts["SANS_COUVERTURE"] = counts.get("SANS_COUVERTURE", 0) + 1
            continue
        future = [b for b in allbars if b.ts > sig_ms]      # STRICTEMENT après le signal (pas de look-ahead)
        if not future:
            continue
        # cancel_ms=None : on retire l'annulation — c'est CE qui distingue le contrefactuel du réel.
        r = resolve_on_bars(row["dir"], float(row["entry"]), float(row["sl"]), float(row["tp"]),
                            future, horizon=horizon,
                            order_kind=row.get("order_kind") or "limit", cancel_ms=None)
        if r["status"] == "PENDING_MORE_BARS":
            counts["PENDING_MORE_BARS"] = counts.get("PENDING_MORE_BARS", 0) + 1
            continue                                        # pas encore assez de bougies : on repassera
        # « CANCELLED » ici = jamais rempli en laissant vivre → NEVER_TOUCHED (ne pas confondre avec le
        # statut RÉEL de la ligne, qui reste CANCELLED : c'est bien l'ordre annulé qu'on contrefactualise).
        cf_status = "NEVER_TOUCHED" if r["status"] == "CANCELLED" else r["status"]
        cf_fill = _dt.datetime.fromtimestamp(r["fill_ts"] / 1000, _dt.timezone.utc) if r["fill_ts"] else None
        if await storage.set_counterfactual(int(row["id"]), cf_status, r["result_r"], cf_fill):
            counts[cf_status] = counts.get(cf_status, 0) + 1
    if counts:
        log.info("contrefactuel ordres non remplis : %s", counts)
    return counts


#: Unités de temps de l'AUDIT, de la plus FINE à la plus grossière.
#: MESURÉ le 21/07 : en H4, l'audit ne peut rien voir — un stop touché à 13h20 n'a pas de bougie H4
#: suivante avant 16h00, donc 0 mesure sur 22 stops (13 « pas encore », 9 sans bougies). Profondeurs
#: réelles des exports : M1 = 5 h (trop court pour l'historique), M15 = 123 h, H1 = 543 h, H4 = 2168 h.
#: M15 est le bon compromis : assez fin pour voir l'après-stop, assez profond pour rattraper 5 jours.
AUDIT_TFS = ("M15", "H1", "H4")

#: FENÊTRE d'observation après le stop, en heures. « Le stop était-il mal placé ? » se juge sur les
#: heures qui suivent, pas sur la semaine : sans borne, on mesurait des +13,93R qui ne disent rien.
AUDIT_POST_HOURS = 4.0

#: Durée d'une bougie, en minutes, par unité de temps (pour convertir la fenêtre en nombre de bougies).
_TF_MINUTES = {"M1": 1, "M5": 5, "M15": 15, "M30": 30, "H1": 60, "H4": 240, "D1": 1440}

#: Statuts pour lesquels une mesure d'après-stop a un sens (le stop a effectivement été touché).
_STATUTS_STOP = ("SL_HIT", "BOTH_HIT_SAME_BAR")


def post_bars_for(tf: str, hours: float = AUDIT_POST_HOURS) -> int:
    """Nombre de bougies couvrant `hours` sur cette unité de temps (au moins 1). PURE."""
    minutes = _TF_MINUTES.get(str(tf).upper(), 240)
    return max(1, int(round(hours * 60.0 / minutes)))


async def audit_stops(storage: Storage | None = None, limit: int = 500,
                      tfs: tuple = AUDIT_TFS) -> dict:
    """PASSE D'AUDIT DES STOPS — remplit `post_sl_mfe_r` sur les stops déjà résolus.

    C'est la boucle des cours : « Observez le déroulement des trades. Ont-ils touché le Stop Loss ?
    Si oui, sont-ils bien placés ? » (DEEP_ALTI_PLANS_ACTION.md:262). Elle répond à la question
    « notre stop a-t-il été chassé, ou était-ce une vraie invalidation ? » :
      - post_sl_mfe_r ÉLEVÉ  → le prix est reparti dans notre sens après nous avoir sortis ;
      - post_sl_mfe_r FAIBLE → le stop a protégé d'une poursuite du mouvement.

    Elle NE re-résout rien : elle rejoue les mêmes bougies avec la même fonction pure, et n'écrit
    qu'une seule colonne (`Storage.set_post_sl_mfe`). Un stop dont aucune bougie ne suit encore
    reste NULL et sera repris au passage suivant — l'absence de mesure n'est jamais écrite comme 0.
    """
    if storage is None:
        storage = Storage()
        await storage.connect()
    if storage.pool is None:
        return {}
    rows = await storage.pending_stop_audits(limit)
    if not rows:
        return {"a_auditer": 0}
    bars_cache: dict[tuple, list] = {}
    counts = {"a_auditer": len(rows), "mesures": 0, "pas_encore": 0,
              "sans_bougies": 0, "issue_differente": 0}
    for row in rows:
        sym = row.get("symbol")
        if not sym:
            continue
        sig = row.get("signal_dt")
        sig_ms = int(sig.timestamp() * 1000) if sig is not None else 0
        mesure = None
        vu_des_bougies = False
        rejeu_divergent = False
        for tf in tfs:                            # de la plus FINE à la plus grossière
            cle = (sym, tf)
            if cle not in bars_cache:
                bars_cache[cle] = read_bars(settings.crypto_bridge_dir, sym, tf)
            serie = bars_cache[cle]
            # COUVERTURE (21/07) : la série doit REMONTER jusqu'au signal (tolérance : un pas de
            # bougie). Un stop plus vieux que la profondeur M15 (~123 h) rejoué depuis la première
            # bougie disponible « remplissait » des jours après le vrai stop et écrivait un
            # après-stop qui ne mesure rien → on passe à l'UT plus profonde au lieu d'inventer.
            if not serie or serie[0].ts - sig_ms > _bar_step_ms(serie):
                continue
            future = [b for b in serie if b.ts > sig_ms]
            if not future:
                continue
            vu_des_bougies = True
            # Horizon = toute la série disponible : l'audit ne DÉCIDE rien, il mesure. Le tronquer
            # reviendrait à s'interdire de voir l'après-stop, qui est précisément l'objet.
            r = resolve_on_bars(row["dir"], float(row["entry"]), float(row["sl"]),
                                float(row["tp"]), future, horizon=len(future),
                                post_bars=post_bars_for(tf),
                                order_kind=row.get("order_kind") or "limit")
            if r.get("status") not in _STATUTS_STOP:
                # Le rejeu sur une UT plus fine ne retrouve pas le stop enregistré : on n'écrit
                # RIEN. Mesurer l'après-stop d'un stop qui n'a pas eu lieu n'aurait aucun sens.
                counts["issue_differente"] += 1
                rejeu_divergent = True
                break
            if r.get("post_sl_mfe_r") is not None:
                mesure = r["post_sl_mfe_r"]
                break
        if mesure is None:
            # `rejeu_divergent` est DÉJÀ compté : sans ce garde-fou la même ligne était comptée
            # deux fois (issue_differente ET pas_encore), et les totaux ne bouclaient plus.
            if not rejeu_divergent:
                counts["pas_encore" if vu_des_bougies else "sans_bougies"] += 1
            continue
        if await storage.set_post_sl_mfe(int(row["id"]), mesure):
            counts["mesures"] += 1
    log.info("audit des stops : %s", counts)
    return counts


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    async def _main() -> None:
        st = Storage()
        await st.connect()
        await run(st)
        await audit_stops(st)
        await run_counterfactual(st)      # « et si la limite non touchée avait été laissée à travailler ? »

    asyncio.run(_main())
