"""
Couche 5 — EXECUTOR
Responsabilité : toute communication avec Exness Trading API.

API : api.exness.com (Primary), api.exness-api.com (Alt)
Auth : HMAC-SHA256 sur chaque requête

Garde-fous intégrés (non contournables) :
  max_daily_dd_pct      = 5.0
  max_consecutive_losses = 3
  max_simultaneous_pos   = 4
  max_risk_per_trade_pct = 5.0
  spread_guard_atr_ratio = 0.10
  allow_real_trading     = False (par défaut)
"""
