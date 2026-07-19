# BACKLOG_V2.md

Idées hors périmètre V1, à reprendre une fois une base V1 rentable et stable validée.
Classées par priorité (voir REGLES_ET_LIMITES_FINALES.md).

## P1 — Améliorations directes de l'EA
- Trailing stop / break-even (la V1A n'a que SL/TP fixes ; v9/v10/v11 AlphaGo ont un trail ATR réutilisable).
- Filtre de range / régime (ADX, Choppiness) pour éviter les marchés plats — déjà présent dans AlphaGo_Signals_v5/v9/v10.
- Filtre tendance multi-timeframe H4 (fonction `HtfTrend()` réutilisable d'AlphaGo_v10/v11).
- SL/TP « stratégiques » sur structure/liquidité (Equal High/Low, Asian High/Low, order blocks) au lieu de purement ATR.
- Confirmation par signal AlphaGo via `iCustom` (AlphaGo_v11 expose SigBuf[2], TrailBuf[4], ExitBuf[5]).

## P2 — Analyse & IA
- Filtre IA avant entrée (DeepSeek/Gemini) : ACCEPT / REJECT / WAIT, en local d'abord, API parcimonieuse.
- Dashboard de suivi (perf, trades, scores, sessions, drawdown).
- Analyse post-backtest automatique des journaux CSV (par paire / session / période).
- Base de données des trades.

## P3 — Automatisation & contexte
- n8n (workflows, alertes, rapports).
- Telegram / Gmail (notifications).
- Calendrier économique (alternatives gratuites) pour éviter les fenêtres news dangereuses.
- Analyse sentimentale.

## P4 — Extension
- Multi-stratégies, multi-paires simultanées.
- Diversified_Trend_EA (Turtle D1) et Livermore_Forex_EA (W1, pyramidage gagnants) : à exploiter en
  portefeuille diversifié long terme, hors cadre V1 « une position / H1 ».
- Futures, copy trading (observation Exness), optimisation mathématique avancée.

## Notes techniques héritées
- `jorel.mq5` : fichier vide, à supprimer ou repartir de zéro.
- Contrainte capital 10 $ : le risque adaptatif doit monter pour atteindre le lot minimum, sinon pas de
  trade. Étudier un mode « risque cible lot minimum » documenté.
