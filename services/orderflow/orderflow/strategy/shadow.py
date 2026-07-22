"""Plans contrefactuels du mode Shadow.

Chaque setup conserve plusieurs plans calculés au même instant afin de comparer les
entrées et objectifs sans modifier le signal original. Aucun de ces plans ne pilote
un ordre. Leur résultat est résolu plus tard sur les bougies du broker.
"""
from __future__ import annotations


def killzone_session(hour_utc: int) -> tuple[str, str]:
    """(killzone, session) approximés en UTC. Les cours disent les killzones inutiles en swing → on MESURE."""
    if 6 <= hour_utc < 9:
        kz = "london_kz"
    elif 12 <= hour_utc < 15:
        kz = "ny_kz"
    else:
        kz = "none"
    if 23 <= hour_utc or hour_utc < 7:
        sess = "asia"
    elif 7 <= hour_utc < 12:
        sess = "london"
    elif 12 <= hour_utc < 16:
        sess = "overlap"
    else:
        sess = "newyork"
    return kz, sess


def _order_kind(entry: float, current_price: float | None, direction: int) -> str:
    if current_price is None:
        return "limit"
    if direction > 0:
        return "limit" if entry <= current_price else "stop"
    return "limit" if entry >= current_price else "stop"


def _plan(entry: float, sl: float, reward_r: float, direction: int,
          order_kind: str) -> dict:
    risk = abs(entry - sl)
    return {
        "entry": round(entry, 8),
        "sl": round(sl, 8),
        "tp": round(entry + direction * reward_r * risk, 8),
        "planned_rr": round(reward_r, 4),
        "order_kind": order_kind,
    }


def plan_from_levels(entry: float, sl: float, tp: float,
                     current_price: float | None = None) -> dict:
    """Plan mesurable construit à partir de niveaux IMPOSÉS (ex : SL/TP modifiés à la main dans
    Telegram). RÉUTILISE `_plan` : la variante humaine a donc EXACTEMENT la même forme que les
    contrefactuels shadow, et le résolveur / la vue v_omni_variant_results n'ont rien de spécial
    à connaître. Le sens est déduit du stop (au-dessous de l'entrée = achat)."""
    risk = abs(entry - sl)
    d = 1 if entry >= sl else -1
    reward_r = (abs(tp - entry) / risk) if risk > 0 else 0.0
    plan = _plan(entry, sl, reward_r, d, _order_kind(entry, current_price, d))
    # Le TP de l'humain est repris TEL QUEL : si son objectif est du « mauvais » côté, on mesure sa
    # décision réelle, pas une version corrigée par nous (c'est tout l'intérêt de la variante).
    plan["tp"] = round(float(tp), 8)
    return plan


def build_variants(entry: float, sl: float, atr: float, direction: int, hour_utc: int,
                   news_flag: float = 0.0, current_price: float | None = None,
                   proximal: float | None = None) -> dict:
    """Construit les plans Shadow. ``direction`` vaut 1 (long) ou -1 (short).

    ``current_price`` doit être le prix broker capturé lors du signal. Sans lui, le
    plan ``entry_market_1r`` est marqué non mesurable au lieu de reconstruire un
    faux prix de marché.

    ``proximal`` = VRAI bord de zone (corrigé 21/07). Sans lui, on reconstruisait la proximal en
    supposant entry = proximal − 0.70·ATR — faux dès que build_entry CLAMPE l'entrée à zone_lo
    (zones étroites, cas fréquent) et pour le scénario B (entry = trigger de cassure, pas un
    repli). Le plan « entry_035_1r » mesurait alors autre chose qu'une entrée à −0.35 ATR dans
    la zone. La reconstruction ne reste que comme repli des appels anciens.
    """
    d = direction
    risk = abs(entry - sl)
    proximal_top = proximal if proximal is not None else entry + d * 0.70 * atr
    entry_035 = proximal_top - d * 0.35 * atr
    base_kind = _order_kind(entry, current_price, d)
    plans = {
        "baseline_1r": _plan(entry, sl, 1.0, d, base_kind),
        "baseline_2r": _plan(entry, sl, 2.0, d, base_kind),
        "baseline_3r": _plan(entry, sl, 3.0, d, base_kind),
        "entry_035_1r": _plan(
            entry_035, sl, 1.0, d, _order_kind(entry_035, current_price, d)),
    }
    unsupported = {}
    if current_price is not None:
        plans["entry_market_1r"] = _plan(current_price, sl, 1.0, d, "market")
    else:
        unsupported["entry_market_1r"] = "CURRENT_PRICE_NOT_CAPTURED"

    variants = {
        "schema_version": 2,
        "current_price": round(current_price, 8) if current_price is not None else None,
        "plans": plans,
        "unsupported": unsupported,
        # Champs plats conservés pour relire les anciennes observations et rapports.
        "tp_1r": round(entry + d * risk, 8),
        "tp_2r": round(entry + d * 2 * risk, 8),
        "tp_3r": round(entry + d * 3 * risk, 8),
        "entry_market": round(current_price, 8) if current_price is not None else None,
        "entry_035": round(entry_035, 8),
        "entry_070": round(entry, 8),
        # Ces gestions demandent un protocole intrabar explicite. Le résolveur les
        # signale comme non résolues tant que ce protocole n'est pas défini.
        "eval_be_1r": True,
        "eval_trailing": True,
        "eval_partial_1r": True,
        "killzone": killzone_session(hour_utc)[0],
        "session": killzone_session(hour_utc)[1],
        "news_flag": news_flag,
    }
    return variants
