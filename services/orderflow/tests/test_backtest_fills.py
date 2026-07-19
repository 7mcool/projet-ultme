"""Brèche B4 — la démo remplit trop parfaitement ; B3 — le PF n'a jamais eu d'IC.

Tests EXÉCUTABLES du réalisme des fills et du bootstrap ajoutés à backtest.py :
- SL traversé par un gap → perte > 1R (impossible dans l'ancien modèle « SL = -1R pile »).
- effleurement du proximal → NON rempli (l'ancien code remplissait sur une simple mèche).
- rempli mais non résolu dans l'horizon → mark-to-market (l'ancien code le JETAIT → PF gonflé).
- bootstrap : produit un IC 95 % et P(PF<=1.0) là où le 1.16 legacy n'avait aucun chiffre.
"""
from types import SimpleNamespace

from orderflow.strategy import backtest as bt
from tests._bars import series   # series(rows) : rows = (o, h, l, c)


def _setup(direction, entry, sl, tp):
    return SimpleNamespace(direction=direction, entry=entry, sl=sl, tp=tp, zone_id="z")


def test_perfect_fill_tp_unchanged():
    s = _setup("long", 100, 99, 102)
    bars = series([(100.5, 100.5, 99.8, 100.2), (100.5, 102.5, 100.5, 102.3)])  # fill puis TP
    assert bt.resolve_setup(s, bars) == (True, 1.0)


def test_sl_slippage_makes_loss_worse_than_1r():
    s = _setup("long", 100, 99, 102)
    bars = series([(100.5, 100.5, 98.0, 98.5)])   # rempli ET SL traversé (gap) dans la même bougie
    filled, r = bt.resolve_setup(s, bars, sl_slippage_r=0.3)
    assert filled and r == -1.3                    # perte AGGRAVÉE (réalité du gap), pas -1.0 pile


def test_fill_penetration_blocks_shallow_touch():
    s = _setup("long", 100, 99, 102)
    # le prix effleure 100 (low 100.0) mais ne pénètre pas de 0.5R (=0.5) → NON rempli
    bars = series([(101, 101, 100.0, 100.6), (101.2, 101.2, 100.4, 101.0)])
    assert bt.resolve_setup(s, bars, fill_penetration_r=0.5) == (False, None)


def test_expired_is_marked_to_market_not_dropped():
    s = _setup("long", 100, 99, 102)
    # rempli (low<=100) mais ni TP(102) ni SL(99) touchés → EXPIRED, mark-to-market sur le close
    bars = series([(100.5, 100.5, 99.9, 100.0), (101, 101, 100.2, 100.5)])
    filled, r = bt.resolve_setup(s, bars)
    assert filled is True and r is not None        # AVANT : jeté ; MAINTENANT compté
    assert abs(r - 0.5) < 1e-9                      # close 100.5, entry 100, risk 1 → +0.5R


def test_bootstrap_reports_ci_and_p_pf_le_1():
    outcomes = [1.0, -1.0] * 40                     # PF ~1.0 → borne basse d'IC sous 1.0
    b = bt.bootstrap_pf(outcomes, n_boot=2000, seed=1)
    assert b["ci95"] is not None and b["p_pf_le_1"] is not None
    assert b["ci95"][0] <= 1.0 <= b["ci95"][1]     # 1.0 dans l'IC → edge NON établi
    assert b["edge_etabli"] is False
