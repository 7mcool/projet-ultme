"""Garde-fous de compte — PUR. Consensus le plus unanime des cours (Alti), non câblé jusqu'ici.

Caps (protègent la LISIBILITÉ de la mesure même en démo) :
- stop journalier −2 %, objectif +1 %/jour → halt, arrêt après 3 pertes consécutives,
- cluster cap ~2 positions/2R par heure, news = kill-switch (rester dehors),
- réduire le risque après série gagnante (moduler à la HAUSSE sur conviction = mesuré PERDANT).
Codes alignés sur trading.REASON_FR (bot). L'EA ré-applique ces mêmes portes avant OrderSend (double garde).
"""
from __future__ import annotations

from dataclasses import dataclass


# ─── BLOCAGES SOUPLES vs DURS (LOT 2, 20/07) ────────────────────────────────────────────────────
# L'EA ANNULE tout ordre en attente dont la ligne de feed porte `block=<raison>`. Or certaines
# raisons ne disent PAS « ce plan est mort » : elles disent « le compte n'a pas la place d'en
# ouvrir un NOUVEAU maintenant » (plafond de positions par flux/horizon, cluster, exposition
# agrégée). Les mettre dans `block=` faisait annuler des ordres déjà posés — parfaitement valides —
# à chaque oscillation du compteur (chaises musicales, 20/07 09h34).
# Règle : ces raisons partent désormais dans `block_soft=` (informatif : l'EA ne pose pas de
# NOUVEL ordre mais NE TOUCHE PAS à l'existant). Tout le reste — perte du jour, objectif du jour,
# série de pertes, news, marché fermé, données périmées — reste un blocage DUR : là, l'idée elle-même
# ne doit plus vivre.
SOFT_BLOCKS = frozenset({
    "BLOCK_CLUSTER",             # trop de positions simultanées : capacité, pas invalidation
    "BLOCK_EXPOSURE",            # risque agrégé au plafond : capacité
    "BLOCK_HORIZON_CAP",         # plafond de positions de CET horizon : capacité
    "BLOCK_ACCOUNT_EXPOSURE",    # position legacy sans SL : annuler un pending zone n'y change rien
    # CAP « risque cumulé par ACTIF et par SENS » (activé 22/07). Empêche une 2e pose corrélée sur
    # le même actif+sens au-delà de 0,50 % — c'est de la CAPACITÉ (trop de risque concentré), pas
    # une invalidation : un ordre déjà posé garde sa place. Cours : « corrélation nulle » (SMC:540).
    "CAP_ACTIF_SENS",
    # RETIRÉ le 21/07 : « PAUSE_APRES_PERTE ». Cette porte était une INVENTION — jamais demandée,
    # et absente de tous les cours (aucune notion de pause « par actif » dans formations/ ; les cours
    # bornent par SÉANCE et par COMPTE, DEEP_ALTI_SUPPORTS.md:528, et encouragent la re-entrée après
    # une perte, DEEP_STRATEGIE_RENTABLE.md:208). Elle ne peut plus être une raison de blocage :
    # ce qui subsiste est une simple annotation d'observation (runner._apply_loss_pause).
})


def is_soft_block(reason: str | None) -> bool:
    """True si la raison retient une NOUVELLE pose sans invalider un ordre déjà en place."""
    return str(reason or "") in SOFT_BLOCKS


def split_block(account_reason: str | None, setup_reason: str | None = "") -> tuple[str, str]:
    """(block DUR, block SOUPLE) à écrire dans le feed. Le premier motif dur rencontré gagne ;
    à défaut, on transmet le premier motif souple pour que la raison reste VISIBLE (transparence)."""
    hard = ""
    soft = ""
    for r in (account_reason or "", setup_reason or ""):
        if not r:
            continue
        if is_soft_block(r):
            soft = soft or r
        elif not hard:
            hard = r
    return hard, soft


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


def evaluate_horizon(tf: str, open_count: int, caps: dict[str, int] | None) -> tuple[bool, str]:
    """Plafond de signaux SUIVIS par horizon (swing H4 / day H1 / intraday M15). (bloqué, raison).

    POURQUOI : les trois flux partagent UN seul compte. Sans plafond propre, l'intraday — qui produit
    mécaniquement le plus de setups — occuperait toute l'exposition et rendrait la mesure du swing
    illisible. Le plafond ne SUPPRIME rien : le setup reste cartographié, persisté et mesuré ; seule
    la pose d'un ordre est retenue (même doctrine que les autres portes compte).
    Cap absent ou <= 0 = OBSERVATION seule (aucune porte), fidèle à la règle d'or."""
    cap = int((caps or {}).get(str(tf).upper(), 0) or 0)
    if cap > 0 and open_count >= cap:
        return True, "BLOCK_HORIZON_CAP"
    return False, ""


def horizon_risk_pct(base_pct: float, tf: str, mults: dict[str, float] | None) -> float:
    """Risque final d'un setup selon son horizon (H4 plein, H1/M15 réduits).

    Un horizon inconnu garde le risque de base : on ne devine pas un multiplicateur, et on ne
    fabrique pas non plus un sur-risque silencieux. Le multiplicateur est borné à 1.0 — moduler
    le risque À LA HAUSSE est mesuré perdant (charte)."""
    try:
        m = float((mults or {}).get(str(tf).upper(), 1.0))
    except (TypeError, ValueError):
        m = 1.0
    m = max(0.0, min(1.0, m))
    return round(base_pct * m, 4)


def suggested_risk_pct(base_pct: float, winstreak: int) -> float:
    """Réduit le risque après une série gagnante (0.85→0.5→0.25). Jamais à la hausse sur conviction."""
    if winstreak >= 4:
        return round(base_pct * 0.25, 3)
    if winstreak >= 2:
        return round(base_pct * 0.5, 3)
    return base_pct
