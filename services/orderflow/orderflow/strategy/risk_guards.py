"""Garde-fous de compte — PUR. Consensus le plus unanime des cours (Alti), non câblé jusqu'ici.

Caps (protègent la LISIBILITÉ de la mesure même en démo) :
- stop journalier −2 %, objectif +1 %/jour → halt, arrêt après 3 pertes consécutives,
- cluster cap ~2 positions/2R par heure, news = kill-switch (rester dehors),
- réduire le risque après série gagnante (moduler à la HAUSSE sur conviction = mesuré PERDANT).
Codes alignés sur trading.REASON_FR (bot). L'EA ré-applique ces mêmes portes avant OrderSend (double garde).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class AcctState:
    equity: float
    day_start_equity: float
    consec_losses: int = 0
    open_positions: int = 0
    cluster_positions_hour: int = 0
    news_active: bool = False


def evaluate(s: AcctState, daily_stop_pct: float = 2.0, daily_target_pct: float = 1.0,
             loss_streak_max: int = 3, cluster_cap: int = 2) -> tuple[bool, str]:
    """(bloqué, raison). Raison vide si tout va bien."""
    if s.day_start_equity > 0:
        chg = (s.equity - s.day_start_equity) / s.day_start_equity * 100.0
        if chg <= -daily_stop_pct:
            return True, "BLOCK_DAILY_LOSS"
        if chg >= daily_target_pct:
            return True, "BLOCK_DAILY_TARGET"
    if s.consec_losses >= loss_streak_max:
        return True, "BLOCK_LOSS_STREAK"
    if s.news_active:
        return True, "BLOCK_NEWS"
    if s.cluster_positions_hour >= cluster_cap:
        return True, "BLOCK_CLUSTER"
    return False, ""


def evaluate_zone(zday_loss_pct: float | None, zday_profit_pct: float | None, zstreak: int | None,
                  open_positions: int = 0, aggregate_r: float = 0.0, *,
                  daily_stop_pct: float = 2.0, daily_target_pct: float = 1.0, loss_streak_max: int = 3,
                  cluster_max_positions: int = 0, max_aggregate_r: float = 0.0) -> tuple[bool, str]:
    """SOURCE UNIQUE des portes compte pour le chemin ZONE (métriques zone-only déjà écrites par l'EA
    dans ACCT.txt : zday_loss/zday_profit en %, zstreak, zpos, zrisk). (bloqué, raison), raison vide sinon.

    Ordre = perte-jour → target-jour → série de pertes → cluster (positions) → exposition (R agrégé).
    Les caps cluster/exposition ne s'appliquent que si > 0 (défaut 0 = OBSERVÉ, décision user 14/07 :
    "observer les clusters, pas les brider"). Un None = métrique absente → porte simplement SAUTÉE
    (le fail-safe news, lui, est géré côté runner)."""
    if zday_loss_pct is not None and zday_loss_pct >= daily_stop_pct:
        return True, "BLOCK_DAILY_LOSS"
    if zday_profit_pct is not None and zday_profit_pct >= daily_target_pct:
        return True, "BLOCK_DAILY_TARGET"
    if zstreak is not None and int(zstreak) >= loss_streak_max:
        return True, "BLOCK_LOSS_STREAK"
    if cluster_max_positions > 0 and open_positions >= cluster_max_positions:
        return True, "BLOCK_CLUSTER"
    if max_aggregate_r > 0 and aggregate_r >= max_aggregate_r:
        return True, "BLOCK_EXPOSURE"
    return False, ""


def suggested_risk_pct(base_pct: float, winstreak: int) -> float:
    """Réduit le risque après une série gagnante (0.85→0.5→0.25). Jamais à la hausse sur conviction."""
    if winstreak >= 4:
        return round(base_pct * 0.25, 3)
    if winstreak >= 2:
        return round(base_pct * 0.5, 3)
    return base_pct
