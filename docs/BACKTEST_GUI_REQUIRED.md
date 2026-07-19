# BACKTEST_GUI_REQUIRED

Statut : **le backtest 100 % automatique (headless) n'est pas fiable sur cette installation.**
Le backtest se fait via le **Strategy Tester en mode GUI** (terminal Exness ouvert et connecté).
La compilation, les logs et les tests manuels restent automatisables.

## Pourquoi le headless échoue ici (diagnostic vérifié)

Lancement testé : `terminal64.exe /config:tester.ini` (avec `ShutdownTerminal=1`).

1. **Terminal Exness** (compte auto-connecté) : le testeur **démarre** mais ~1–2 s après le
   lancement, **avant que la base des symboles soit synchronisée**. Résultat dans le log Tester :
   `cannot select symbol in market watch` puis `symbol EURUSD not exist` (idem XAUUSD).
   Cause : en `/config`, le testeur s'exécute hors-ligne avant la fin de la connexion broker,
   et ne peut sélectionner que des symboles **déjà présents dans le Market Watch + historique en cache**.
   Ce compte ne suit que l'or/argent → les majeures Forex ne sont pas dans le Market Watch.
2. **Ancien terminal** (`MetaTrader 5`, data `D0E8…`) : possède EURUSD + historique, mais
   **aucun compte auto-connecté** → le testeur headless ne démarre pas (`exit code 0` immédiat).
3. **Une seule instance** par installation : MT5 ignore `/config` si le terminal est déjà ouvert.
4. **Aucun MCP MT5** n'est connecté à la session Claude Code (pas de `get_symbol_price`,
   `get_candles_latest`, ni d'ajout Market Watch programmatique côté agent).

## Solution retenue : prep (1 glisser-déposer) + Strategy Tester GUI

### Étape A — Préparer les symboles (une fois)
Dans le terminal **Exness** (ouvert, connecté) :
1. Ouvrir le Navigateur (Ctrl+N) → **Scripts** → glisser **`Prep_MarketWatch_V1`** sur un graphique.
2. Le script ajoute EURUSD, GBPUSD, USDJPY, XAUUSD au **Market Watch**, télécharge l'historique
   H1 + M1, et imprime dans l'onglet « Experts » : prix bid/ask/spread + 3 dernières bougies H1
   (= équivalent `get_symbol_price` / `get_candles_latest`). Il gère les suffixes Exness (m/c/z/r).
   *(Aucun ordre n'est passé.)*

Alternative manuelle : Market Watch → clic droit → **Afficher tout**, puis ouvrir un graphique de
chaque paire pour forcer le téléchargement de l'historique.

### Étape B — Lancer le backtest (GUI)
1. `Ctrl+R` → onglet **Réglages** du Strategy Tester.
2. **Expert** : `EA_V1A` · **Symbole** : EURUSD · **Période** : H1.
3. **Modélisation** : « 1 minute OHLC » (rapide) ou « Chaque tick basé sur ticks réels » (final).
4. **Dépôt** : 10 · **Devise** : USD · **Levier** : celui du compte.
5. Onglet **Paramètres d'entrée** → **Charger** → `EA_V1A.set`
   (présent dans `…\MQL5\Profiles\Tester\EA_V1A.set`).
6. Dates : passe **3 mois** d'abord (puis 12 mois, puis longue).
7. **Démarrer**. À la fin : onglet **Rapport** → clic droit → **Enregistrer sous rapport** →
   `C:\Users\hp\Documents\PROJET_ULTME\reports\` (HTML ou XML).
8. Refaire pour **GBPUSD** puis **USDJPY**.

### Étape C — Récupérer le journal CSV
Le journal de l'EA est écrit dans `…\Terminal\Common\Files\EA_V1A_Journal.csv`
(option `UseCommonCSVFolder=true`). Le copier dans `logs/`.

### Étape D — Analyse
Donnez-moi les rapports exportés (ou je lis ceux déposés dans `reports/`) : j'en extrais
profit net, profit factor, drawdown, nombre de trades, par session, et je remplis les
mini-rapports `REPORT_V1A_<PAIRE>_<PERIODE>.md`.

## Si vous voulez quand même tenter le headless plus tard
Après l'étape A (symboles en Market Watch + historique téléchargé), fermer le terminal puis :
```
powershell -ExecutionPolicy Bypass -File tools\backtest.ps1 -Symbol EURUSD -CloseRunning -Reopen
```
Si le log Tester montre encore `not exist`, rester sur le mode GUI (ce document).

## Ce qui reste automatisé sans GUI
- **Compilation** : `tools\compile.ps1` (vérifié : 0 erreur).
- **Lecture des logs** : `…\Terminal\53785E…\logs\*.log` et `…\Tester\logs\*.log` (UTF-16).
- **Édition du code** : la jonction `…\MQL5\Experts\PROJET_ULTME` pointe vers `src/`.
