"""Backtest offline de la méthode zone-based (cœur BACKTESTABLE).

Rejoue map_symbol bougie par bougie sur l'historique H4/D1 et RÉSOUT chaque setup (ordre limite → fill →
TP ou SL en premier) sur les bougies suivantes → PF, espérance R, win%, n, par instrument.

Ancrage honnête : ne mesure QUE le backtestable (biais D1→H4, OB/FVG, premium/discount, entrée −0.70 ATR,
SL distal, TP FIX 1R). L'ORDER FLOW crypto (veto) et la confirmation price-action LTF ne sont PAS
backtestables historiquement (pas d'archive tick/LTF fiable) → ici la zone valide s'arme (of_state=None →
modèle veto par défaut), ce qui teste la géométrie de la méthode, pas la couche de confirmation live.

Usage : python -m orderflow.strategy.backtest <bars_dir> [SYMBOLES...]
  <bars_dir> contient BARS_<SYM>_H4.csv et BARS_<SYM>_D1.csv (exportés par l'EA).
"""
from __future__ import annotations

import bisect
import sys

from ..config import settings
from .bars import read_bars
from .instruments import INSTRUMENTS, get
from .zone_registry import map_symbol


def resolve_setup(s, future_h4: list, horizon: int = 24, sl_slippage_r: float = 0.0,
                  fill_penetration_r: float = 0.0) -> tuple[bool, float | None]:
    """(filled, R). Résout un ordre LIMITE sur les `horizon` bougies suivantes.

    filled  : l'ordre a-t-il été rempli dans l'horizon (False = jamais touché → PAS un trade,
              exclu du PF mais compté comme non-fill : c'est la sélection adverse des limites, B4).
    R       : TP=+1 ; SL=-(1+sl_slippage_r) ; rempli-mais-non-résolu = mark-to-market close_r
              (AVANT : jeté via `return None if filled else None` → biais optimiste, corrigé) ;
              None seulement si jamais rempli.

    Réalisme des fills (B4 — la démo remplit trop parfaitement) :
      sl_slippage_r     : perte SUPPLÉMENTAIRE quand un gap traverse le SL (0.0 = ancien modèle
                          « fill parfait, SL = -1R pile » ; la réalité glisse au-delà).
      fill_penetration_r: le prix doit DÉPASSER le proximal de X·R pour valider le fill
                          (anti-effleurement : sur la démo une simple mèche remplit ; en réel non).
    """
    long = s.direction == "long"
    risk = abs(s.entry - s.sl) or 1e-9
    pen = fill_penetration_r * risk
    filled = False
    window = future_h4[:horizon]
    for b in window:
        if not filled:
            hit = (b.low <= s.entry - pen) if long else (b.high >= s.entry + pen)
            if hit:
                filled = True
            else:
                continue
        # après fill, dans la MÊME bougie ou les suivantes : SL prioritaire (conservateur)
        if long:
            if b.low <= s.sl:
                return True, -(1.0 + sl_slippage_r)
            if b.high >= s.tp:
                return True, 1.0
        else:
            if b.high >= s.sl:
                return True, -(1.0 + sl_slippage_r)
            if b.low <= s.tp:
                return True, 1.0
    if filled:
        # rempli mais ni TP ni SL dans l'horizon → mark-to-market (comme EXPIRED du résolveur live),
        # PLUS JAMAIS jeté (l'ancien code perdait ces trades, gonflant le PF).
        last = window[-1] if window else None
        if last is None:
            return True, 0.0
        close_r = (last.close - s.entry) / risk if long else (s.entry - last.close) / risk
        return True, close_r
    return False, None


def run(ins, d1: list, h4: list, warmup: int = 60, horizon: int = 24, cost_r: float = 0.05,
        sl_slippage_r: float = 0.0, fill_penetration_r: float = 0.0) -> dict:
    """cost_r = coût par trade (spread/slippage) en R, soustrait de chaque issue (honnête, non nul).
    sl_slippage_r / fill_penetration_r : réalisme des fills (voir resolve_setup, B4). Défauts 0.0 =
    comportement historique (rétro-compatible) → un sweep de ces paramètres montre la fragilité du PF."""
    seen: set[str] = set()
    outcomes: list[float] = []
    fills = 0
    unfilled = 0
    signals = 0
    d1_ts = [b.ts for b in d1]
    win_h4 = 300          # fenêtre glissante H4 (structure/zones récentes) → coût borné par itération
    for i in range(warmup, len(h4) - 1):
        # La décision n'existe qu'à la clôture de la bougie H4.
        cutoff = h4[i].ts + 4 * 3600 * 1000
        h4s = h4[max(0, i - win_h4): i + 1]
        # La D1 portant le timestamp du jour est encore ouverte jusqu'au jour suivant.
        j = max(0, bisect.bisect_right(d1_ts, cutoff) - 1)
        d1s = d1[max(0, j - 200): j]
        if len(d1s) < 6:
            continue
        # PARITÉ live : mêmes réglages de fidélité que le runner (sinon le backtest mesure une autre géométrie).
        _, _, setups = map_symbol(ins, d1s, h4s, of_state=None, ltf_bars=None,
                                  multi_ob=settings.strategy_multi_ob,
                                  choch_perime=settings.strategy_choch_perime,
                                  pd_dealing_range=settings.strategy_pd_dealing_range,
                                  equal_tol_atr=settings.strategy_equal_tol_atr,
                                  pilot_fvg_needs_sweep=settings.strategy_fvg_needs_sweep,
                                  abnormal_atr_k=settings.strategy_abnormal_atr_k,
                                  veto_abnormal=settings.strategy_veto_abnormal,
                                  synergy_veto=False, of_veto_enabled=False)
        for s in setups:
            if s.zone_id in seen:
                continue
            seen.add(s.zone_id)
            signals += 1
            filled, r = resolve_setup(s, h4[i + 1:], horizon, sl_slippage_r, fill_penetration_r)
            if not filled:
                unfilled += 1                # sélection adverse : la limite n'a jamais rempli
                continue
            fills += 1
            outcomes.append(r - cost_r)      # coût appliqué
    return _stats(ins.symbol, signals, fills, unfilled, outcomes)


def _pf(rs: list[float]) -> float:
    gw = sum(r for r in rs if r > 0)
    gl = -sum(r for r in rs if r < 0)
    return gw / gl if gl > 0 else (float("inf") if gw > 0 else 0.0)


def _stats(symbol: str, signals: int, fills: int, unfilled: int, outcomes: list[float]) -> dict:
    n = len(outcomes)
    wins = sum(1 for r in outcomes if r > 0)
    return {
        "symbol": symbol, "signals": signals, "resolved": n, "fills": fills, "unfilled": unfilled,
        "fill_rate": round(fills / (fills + unfilled), 3) if (fills + unfilled) else 0.0,
        "win_pct": round(100 * wins / n, 1) if n else 0.0,
        "expectancy_r": round(sum(outcomes) / n, 3) if n else 0.0,
        "pf": round(_pf(outcomes), 3),
        "total_r": round(sum(outcomes), 2),
        "outcomes": outcomes,      # série par trade → sert au bootstrap / walk-forward
    }


def bootstrap_pf(outcomes: list[float], n_boot: int = 10000, seed: int = 12345) -> dict:
    """Bootstrap (iid par trade) du PF (B3 : le 1.16 legacy n'a JAMAIS eu d'IC).
    Retourne l'IC 95 % du PF et P(PF<=1.0). Si la borne basse < 1.0, l'edge n'est PAS établi."""
    import random
    n = len(outcomes)
    if n < 10:
        return {"n": n, "pf": round(_pf(outcomes), 3), "ci95": None, "p_pf_le_1": None,
                "note": "échantillon trop petit pour un IC (n<10)"}
    rng = random.Random(seed)
    pfs: list[float] = []
    for _ in range(n_boot):
        sample = [outcomes[rng.randrange(n)] for _ in range(n)]
        pf = _pf(sample)
        pfs.append(1e9 if pf == float("inf") else pf)   # échantillon sans perte → PF « très grand »
    pfs.sort()
    lo = pfs[int(0.025 * n_boot)]
    hi = pfs[min(int(0.975 * n_boot), n_boot - 1)]
    p_le_1 = sum(1 for p in pfs if p <= 1.0) / n_boot
    return {
        "n": n, "pf": round(_pf(outcomes), 3),
        "ci95": [round(lo, 3), round(hi, 3) if hi < 1e9 else float("inf")],
        "p_pf_le_1": round(p_le_1, 4),
        "edge_etabli": bool(lo > 1.0),        # critère de rupture B3 : borne basse IC > 1.0
    }


def walk_forward(ins, d1: list, h4: list, n_folds: int = 4, **run_kw) -> list[dict]:
    """Découpe l'historique H4 en `n_folds` tranches consécutives et mesure le PF sur chacune (B2/B3).
    Un edge réel tient d'un fold à l'autre ; une courbe AJUSTÉE se dégrade hors de l'échantillon de
    calage. On expose donc la SÉQUENCE de PF (le point unique in-sample cache l'instabilité)."""
    n = len(h4)
    warmup = run_kw.get("warmup", 60)
    horizon = run_kw.get("horizon", 24)
    # chaque fold doit dépasser warmup+horizon, sinon run() itère sur une plage vide et renvoie des
    # zéros TROMPEURS (parait 'sans edge' alors qu'il n'a rien mesuré). On borne n_folds en conséquence.
    min_seg = warmup + horizon + 4
    if n < 2 * min_seg or n_folds < 2:
        return [dict(run(ins, d1, h4, **run_kw), fold="full")]
    n_folds = min(n_folds, max(2, n // min_seg))
    edges = [int(k * n / n_folds) for k in range(n_folds + 1)]
    out: list[dict] = []
    for k in range(n_folds):
        seg = h4[edges[k]:edges[k + 1]]
        r = run(ins, d1, seg, **run_kw)
        r["fold"] = f"{k + 1}/{n_folds}"
        r.pop("outcomes", None)
        out.append(r)
    return out


def main() -> None:
    if len(sys.argv) < 2:
        print("usage: python -m orderflow.strategy.backtest <bars_dir> [SYM ...]")
        return
    bars_dir = sys.argv[1]
    symbols = sys.argv[2:] or list(INSTRUMENTS.keys())
    print(f"{'symbol':10} {'signals':>8} {'fills':>6} {'fill%':>6} {'resolved':>9} {'win%':>6} {'exp_R':>7} {'PF':>6} {'totR':>8}")
    agg: list[float] = []
    for sym in symbols:
        ins = get(sym)
        if ins is None:
            continue
        d1 = read_bars(bars_dir, sym, "D1")
        h4 = read_bars(bars_dir, sym, "H4")
        if len(h4) < 70 or len(d1) < 10:
            print(f"{sym:10} (historique insuffisant: h4={len(h4)} d1={len(d1)})")
            continue
        r = run(ins, d1, h4)
        print(f"{r['symbol']:10} {r['signals']:>8} {r['fills']:>6} {r.get('fill_rate',0):>6} {r['resolved']:>9} {r['win_pct']:>6} "
              f"{r['expectancy_r']:>7} {r['pf']:>6} {r['total_r']:>8}")


if __name__ == "__main__":
    main()
