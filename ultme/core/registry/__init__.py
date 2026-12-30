"""
Couche 4 — STRATEGY REGISTRY
Responsabilité : mémoire vivante de chaque stratégie.

Cycle de vie :
  testing → active → paused → retired

Critères promotion (lab → production) :
  PF ≥ 1.5, t-stat ≥ 2.0, n ≥ 30, max_dd ≤ 15R, stable 3 semaines

Critères retraite automatique :
  PF < 1.1 sur 20+ trades, DD > 20R, t-stat < 1.5
"""
