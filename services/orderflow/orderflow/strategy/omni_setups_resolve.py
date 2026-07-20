"""Résolveur des setups OMNI v2 — FERME la boucle de mesure (la brique qui manquait).

Constat : `omni_setups` était write-only. `storage.load_pending_setups()` / `resolve_setup_row()` /
`resolved_outcomes_by_tag()` existaient, et `gate.gate_map()` (runner) attend ces issues par TAG pour
décider qu'une brique reste active ou passe en shadow — mais AUCUN module ne résolvait les setups.
Résultat : la mesure ne gouvernait jamais. Ce module fournit la pièce manquante.

Méthode (honnête, conservatrice) : on rejoue les bougies H4 exportées par l'EA POSTÉRIEURES au signal.
Ordre LIMITE → on attend que le prix vienne toucher l'entrée (fill), puis on regarde qui est touché en
premier, SL ou TP. Si les DEUX sont touchés dans la même bougie, on tranche en SL (pessimiste : on ne
peut pas savoir l'ordre intra-bougie). Jamais rempli avant l'horizon → EXPIRED (0R : aucun trade pris).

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
                    horizon: int = DEFAULT_HORIZON) -> dict:
    """Résout UN setup à ordre limite sur les bougies POSTÉRIEURES au signal.

    Retourne {status, result_r, fill_ts, mfe_r, mae_r, post_sl_mfe_r} :
      - EXPIRED            : jamais rempli dans l'horizon → result_r 0.0 (aucun trade pris, pas une perte)
      - TP_HIT / SL_HIT    : ±R réel (result_r = (sortie−entrée)/risque, signe-correct long ET short)
      - BOTH_HIT_SAME_BAR  : SL et TP dans la même bougie → tranché en perte (conservateur)
      - PENDING_MORE_BARS  : rempli mais pas encore sorti (on re-résoudra avec plus de bougies)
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
    filled = False
    mfe = mae = 0.0
    window = bars[:horizon]
    stop_idx: int | None = None
    for bar_i, b in enumerate(window):
        if not filled:
            touched = (b.low <= entry) if long else (b.high >= entry)
            if not touched:
                continue
            filled = True
            out["fill_ts"] = b.ts
        # excursions (en R) depuis l'entrée, une fois rempli
        fav = (b.high - entry) if long else (entry - b.low)
        adv = (b.low - entry) if long else (entry - b.high)
        mfe = max(mfe, fav / risk)
        mae = min(mae, adv / risk)
        hit_sl = (b.low <= sl) if long else (b.high >= sl)
        hit_tp = (b.high >= tp) if long else (b.low <= tp)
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
        # l'horizon est écoulé sans que le prix vienne chercher l'entrée → opportunité non prise (0R honnête)
        if len(bars) >= horizon:
            out.update(status="EXPIRED", result_r=0.0)
        return out
    out["mfe_r"] = round(mfe, 4)
    out["mae_r"] = round(mae, 4)
    if stop_idx is not None:
        # AUDIT DES STOPS (cours) : ce que le prix a fait APRÈS le stop. On mesure sur les bougies
        # qui SUIVENT celle du stop, dans le même horizon. Aucune bougie après → None (rien mesuré,
        # surtout pas 0 : un 0 se lirait « le prix n'est jamais reparti », ce qu'on ignore).
        after = window[stop_idx + 1:]
        if after:
            best = max((b.high - entry) if long else (entry - b.low) for b in after)
            out["post_sl_mfe_r"] = round(best / risk, 4)
    return out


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
        future = [b for b in allbars if b.ts > sig_ms]      # STRICTEMENT après le signal (pas de look-ahead)
        if not future:
            continue
        r = resolve_on_bars(row["dir"], float(row["entry"]), float(row["sl"]), float(row["tp"]),
                            future, horizon=horizon)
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


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    asyncio.run(run())
