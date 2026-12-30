"""
Couche 6 — SUPERVISION
Responsabilité : visibilité humaine et logging complet.

Composants :
  - SQLite central    : tous trades, signaux, décisions LLM, régimes
  - Telegram          : alertes trade ouvert/fermé + digest quotidien P&L
  - Dashboard HTML    : rapport généré 1x/jour
  - Logs structurés   : chaque décision IA enregistrée avec justification
"""
