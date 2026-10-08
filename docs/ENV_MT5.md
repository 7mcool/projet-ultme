# ENV_MT5.md — Environnement MT5 Exness pour développement EA

> ⚠️ **CORRECTION 2026-08-18 — ce document décrit un environnement qui n'existe plus.**
> L'installation `C:\Program Files\MetaTrader 5 EXNESS` et son data-folder `53785E09…` ont été
> supprimés (constaté le 06/07). Le compte démo local **436237293 est INVALIDE** : le broker répond
> `authorization on Exness-MT5Trial9 failed (Invalid account)`.
>
> **État réel aujourd'hui** :
> - Terminal local : `C:\Program Files\MetaTrader 5` — data-folder
>   `C:\Users\hp\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075`
>   (MetaEditor : `C:\Program Files\MetaTrader 5\MetaEditor64.exe`). AutoTrading **désactivé**,
>   aucun graphique/EA attaché.
> - MCP `metatrader-demo` : repointé sur ce terminal + compte **436506275 / Exness-MT5Trial9**
>   (le compte de mesure OMNI). ✔ Connected. **Usage lecture seule** — ne rien poser dessus sans
>   décision explicite de l'utilisateur, sous peine de polluer la base de mesures.
> - Les sections 1, 2, 3 et 7 ci-dessous sont donc **périmées** ; `tools/backtest.ps1`,
>   `backtest_ag_research.ps1`, `backtest_ob.ps1` et `sweep_choch.ps1` pointent encore dans le vide
>   (`tools/run_suite.ps1` a été réparé le 06/07).


Récapitulatif de la configuration (objectifs 1–10).

## 1. Dossier data MT5 Exness
`C:\Users\hp\AppData\Roaming\MetaQuotes\Terminal\53785E099C927DB68A545C249CDBCE06`
(installation : `C:\Program Files\MetaTrader 5 EXNESS`, compte `Exness-MT5Trial9` n°436237293, démo)

> ⚠️ **Deux comptes démo distincts — ne pas confondre :**
> - **436237293** = démo **LOCALE** (ce PC, dossier ci-dessus). Sert au DEV/BACKTEST/MetaEditor. (Le MCP local
>   `metatrader-demo` pointe ici ; son `get_account_info` est connu pour renvoyer des valeurs erronées.)
> - **436506275 / Exness-MT5Trial9** = compte d'**EXÉCUTION OMNI** de la charte, sur le **VPS** (conteneur
>   `metatrader-5-umed-mt5-1`), où l'EA tourne sur 11/11 charts avec `AllowDemoOnly=true`.
>
> La charte CLAUDE.md parle du **436506275** (VPS). Ce document décrit la station de dev LOCALE (436237293).

## 2. Dossier MQL5/Experts
`…\53785E099C927DB68A545C249CDBCE06\MQL5\Experts`
Scripts : `…\MQL5\Scripts` · Indicateurs : `…\MQL5\Indicators` · Sets testeur : `…\MQL5\Profiles\Tester`

## 3. MetaEditor
`C:\Program Files\MetaTrader 5 EXNESS\MetaEditor64.exe`

## 4. Compilation en ligne de commande — VÉRIFIÉE
`MetaEditor64.exe /compile:"<fichier.mq5>" /log:"<fichier.log>"` (log UTF-16).
EA_V1A : **0 erreur, 0 warning**. Script Prep_MarketWatch_V1 : **0 erreur, 0 warning**.

## 5. Dossier projet
`C:\Users\hp\Documents\PROJET_ULTME` (docs/ src/ indicators/ sets/ reports/ logs/ backups/ tools/).

## 6. Script de compilation
`tools\compile.ps1` — déploie `src\EA_V1A.mq5` dans Experts, compile via MetaEditor, parse le log,
renvoie 0 si 0 erreur. Usage :
`powershell -ExecutionPolicy Bypass -File tools\compile.ps1 [-Source "src\EA_V1A.mq5"]`

## 7. Script de backtest
`tools\backtest.ps1` — lance le Strategy Tester via `/config`. ⚠️ Voir `BACKTEST_GUI_REQUIRED.md` :
le headless échoue tant que les symboles ne sont pas dans le Market Watch + historique en cache.
Usage : `… backtest.ps1 -Symbol EURUSD -FromDate 2026.03.01 -ToDate 2026.06.01 -CloseRunning -Reopen`

## 8. Liaison projet ↔ Experts
Jonction créée : `…\MQL5\Experts\PROJET_ULTME` → `C:\Users\hp\Documents\PROJET_ULTME\src`.
Éditer dans `src/` se reflète directement dans MT5. (EA_V1A.mq5 est aussi déployé à la racine d'Experts.)

## 9. Logs MT5
- Terminal : `…\53785E…\logs\AAAAMMJJ.log` (UTF-16).
- Strategy Tester : `…\53785E…\Tester\logs\AAAAMMJJ.log`.
- Journal CSV de l'EA : `…\Terminal\Common\Files\EA_V1A_Journal.csv`.
Lecture : `Get-Content <log> -Encoding Unicode | Select-Object -Last 30`.

## 10. Aucun ordre réel — garde-fous
- L'EA (`EA_V1A`) bloque les comptes réels : `AllowDemoOnly=true` + `IsRealAccountBlocked()`
  (le backtest et la démo restent autorisés). Ne pas désactiver.
- Pas de martingale / grid / moyenne à la baisse.
- Script de prep : lecture seule (SymbolSelect + CopyRates), aucun `OrderSend`.

## Prep symboles (remplace la prep « via MCP », absente de cette session)
Script `Prep_MarketWatch_V1` (dans MQL5\Scripts) : ajoute EURUSD/GBPUSD/USDJPY/XAUUSD au Market Watch,
télécharge l'historique, imprime prix + dernières bougies. À glisser une fois sur un graphique (connecté).

## Note MCP
Aucun MCP MT5 n'est exposé à Claude Code dans cette session (vérifié). Les outils MCP attendus
(`get_symbol_price`, `get_candles_latest`, ajout Market Watch) ne sont pas appelables ici. Si vous
voulez le pilotage par MCP, il faut que le serveur MCP MT5 soit déclaré dans la config Claude Code
(`.mcp.json` / `claude mcp add`) et accessible à cette session.
