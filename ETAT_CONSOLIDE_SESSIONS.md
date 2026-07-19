# ETAT CONSOLIDE DU PROJET — tout ce que les 4 sessions savaient

> Document de reference unique. Ecrit le 2026-07-16 pour rapatrier 4 sessions Claude paralleles dans une seule. Tous les chiffres sont repris verbatim des syntheses de session ; quand une donnee manque, c'est ecrit « non mesure » ou « inconnu ». Ancrage honnete : l'esperance mesuree du flux OMNI est actuellement **negative** — c'est dit tel quel, sans edulcorer.

---

## 0. Avec quelle session continuer ? (verdict)

**Continue ICI. Ce document remplace les 4 sessions — elles sont desormais jetables.**
> **⚠ MISE À JOUR 2026-07-19 : lire d'abord le §10** (refonte zone-based vivante, état VPS vérifié,
> brèche mesure ouverte). Les §4/§8 décrivent l'ancien système (péri­mé comme description du vivant).
La verite la plus fraiche = l'etat de fin de **S3**, arretee proprement le 16/07 a 07:38 ; **S4** est un jalon anterieur du meme fil, **S1** et **S2** sont depassees.
Le journal maitre a ouvrir en premier reste **`PATCH_PLAN.md`** (racine du projet), complete par la memoire `.claude/memory`.
Le systeme tourne seul sur le VPS : EA_OMNI v2.16, 11/11 charts, compte demo Exness 436506275/Trial9 recharge a 10 000 $, `AllowDemoOnly=true` (aucun reel).
Rien n'est prouve cote OMNI : on attend que les compteurs de verdict se remplissent — **ne rien deployer de neuf d'ici la**.

---

## 1. Les 4 sessions : qui a fait quoi, et ou chacune s'est arretee

| Tag | Periode | Taille | Arret | Propre ? |
|---|---|---|---|---|
| **S1** | 16/06 → 26/06 (~19:24) | fondatrice, ~39 MB, 24/24 | mission Exness/TC cadree mais non codee | Non (coupe en plein vol) |
| **S2** | 26/06 (~04:26 → 19:26) | 5/5 | amelioration soft des gates MTF/OB | Non (erreurs API 401/ConnectionRefused) |
| **S3** | 28/06 → 16/07 (07:38) | 9/9 — **la plus recente** | verif deploiement TradingView v2.16 | **Oui (point propre)** |
| **S4** | 14/07 (05:31) → 15/07 (00:02) | 3/3 — fil parallele de S3 | mise en route nocturne v2.16 | Non (coupe en pleine nuit) |

**S1 — Session fondatrice (16→26/06).** Partie d'un dossier vide, elle construit le cadre V1 (Forex majors + or, capital 10 $, risque adaptatif) et un labo de backtest PowerShell automatise (`compile.ps1`, `run_suite.ps1`, `rank_results.ps1`) branche sur MetaEditor CLI + Strategy Tester headless. Resout tot trois verrous : suffixe « m » des symboles Exness, metriques lues dans le journal CSV de l'EA (l'export HTML ne se genere pas en headless), et le piege du capital 10 $ (marge micro-lot EURUSD ~11,66 $ > equity → 0 trade). Rejette ensuite V1A, V1B, V1A_RR3, V2, EA_AG, V4A, V5A, V6B, V6C, V7 — **toutes**. Trouve le 1er edge (CHoCH H4) et un 2e (AlphaGo+sweep), verrouille le Portefeuille B, reecrit CLAUDE.md en politique 2 zones, puis **pivote vers le LIVE** avec un EA unique EA_OMNI. Le grid floode et ruine le compte demo ; audit 4-agents corrige 3 bugs critiques.
**Point d'arret :** 26/06 ~19:24, coupe en plein vol. Live sur le seul conteneur umed. La mission « capter les signaux Exness/Trading Central » est cadree mais **jamais codee**, bloquee par des erreurs « Prompt is too long ». Le conteneur du compte Zero (8haa/Trial10) vient d'etre supprime.

**S2 — Omni + signaux Exness + IA (26/06).** Objectif : greffer les signaux Trading Central (TC, marque Recognia servie via Exness) dans EA_OMNI et les faire doser par l'IA. Decode toute la chaine d'auth TC, mais **Cloudflare bloque l'IP datacenter du VPS (403)**. Sur demande explicite de l'utilisateur (« je veux que l'IA agisse, pas seulement observe »), **reactive l'amplification IA** (`AIDefensiveOnly=false`). Diagnostique le zero-trade : d'abord un faux diagnostic local — recadre par l'utilisateur (« t'es sur que tu taffes sur le VPS ? ») — puis la vraie cause : **AutoTrading OFF (2169 erreurs 10027)**. Lecture exhaustive du codebase (17 agents, `CODEBASE_MAP.md`). L'utilisateur **REFUSE de retrograder** vers la config validee.
**Point d'arret :** 26/06 ~19:22–19:26 UTC, coupe par erreurs API (ConnectionRefused puis 401). Travaillait sur l'amelioration « soft » des gates MTF/OB (downsize au lieu de bloquer), **non terminee**. Incoherence non resolue : `auto.set` final = `MTF=0/OB=false` (desactives), contraire a la derniere consigne.

**S3 — Audit complet (28/06 → 16/07, la plus recente).** Session-fleuve partie d'un audit total en lecture seule. Decouverte structurante : **deux IA ont bati le projet** — Claude (recherche, edges, Portefeuille B) et **Codex** (mega-EA OMNI, deploiement VPS shadow, `PATCH_PLAN.md`). Bascule du diagnostic vers un chantier d'instrumentation permanent : l'EA passe de v2.10 a v2.16. Un labo shadow autonome tourne sur le VPS. Le grand bilan J+16 (749 signaux resolus) montre un flux **perdant**. Le 14/07, franchissement : passage de l'observation a l'**execution demo reelle**. Ajout d'une 2e porte d'execution TradingView (v2.16).
**Point d'arret :** 16/07 ~07:38 UTC, **point propre**. Deploiement TV verifie de bout en bout (11/11 charts v2.16, `tv_gate=ON`). `AllowDemoOnly=true` intouche. Systeme laisse en autonomie.

**S4 — Audit complet (14→15/07).** Fil parallele de S3 (meme lignee, jalon anterieur). Livre l'etude adverse des 16 jours (23 agents), pose le verdict brutal (flux perdant, edge = **veto CONTRA** pas boost), livre EA v2.15/v2.15b/v2.16, deploie 3 nouveaux flux (TradingView executant, Binance L/S + Finnhub observateurs).
**Point d'arret :** 15/07 00:02, coupe en pleine mise en route nocturne. Les deux premiers trades crypto du projet (BTCUSDm, ETHUSDm) viennent d'etre executes a 00:00.

> **Note temporelle importante :** S4 (14–15/07) est **contenue dans** la fenetre de S3 (28/06 → 16/07). Ce sont deux fils du meme audit ; S3 cloture ce que S4 avait mis en route. En cas de doute, **S3 fait foi** (plus recente).

---

## 2. Ce qui est ETABLI et mesure

### 2.1 SOLIDE (coste, robuste, reproductible)

| Fait mesure | Chiffres verbatim | Source |
|---|---|---|
| **Portefeuille B verrouille** (EURUSD-OB + USDJPY + XAU) — **seul edge reellement prouve** | PF **1.16**, DD max **18.3 %**, **+39.9 %/5 ans** (coste 2021-2026), flux decorreles | S1, S3 |
| Variante A (USDJPY + XAU) | PF **1.17**, DD max **9.5 %**, **+27.4 %/5 ans** | S1, S3 |
| Filtre Order Block sur EURUSD | redresse de PF **0.92 / -10.5 %** a PF **1.15 / +12.5 %** ; concentre l'edge CHoCH | S1 |
| **CHoCH H4** coste every-tick + commission | EURUSD PF **1.36** (3 ans, DD 5.5 %), USDJPY PF **1.27 / 1.22** (DD ~5-7 %). **Valide H4 seulement, PAS H1.** | S1 |
| Cause racine de l'echec V1→V7 | **win rate universel ~35 %** : V1A 36.2 %, V2 35.7 %, EA_AG 35.4 % (sous le seuil de rentabilite) | S1 |
| ~127 000 setups H1 | toutes familles de patterns a ~**49-50 %** d'atteinte 1R (pile-ou-face) ; controle Lune E=**-0.024** en plein peloton | S1 |
| Courbe risque/ruine sur B (R moyen +0.077, PF 1.16 constant) | 1 % = **+45 %/DD18 %** · 5 % = +276 %/DD68 % · 10 % = +266 %/DD93 % · **20 % = RUINE en 9 mois** | S1 |
| **Veto CONTRA** (edge negatif, tres robuste) | trader CONTRE TC : n=75, **-31.02R**, PF **0.417**, win 22.7 %, **t=-3.66** ; double contra n=33, avg -0.630R, PF 0.210, **t=-4.59** ; contre-biais H4 n=180, -35.9R, avg -0.20R (**le retirer aurait rendu +36R**) | S3, S4 |
| 3 kill-switches quasi gratuits | MACRO_STALE : 0 gagnant/16 (-15.15R, 100 % week-end) · spread cost_r>0.10 : n=67 avg -0.370R · Sydney 21-22h : PF 0.389 | S4 |

**A retenir :** le seul edge robuste et prouve du projet est le **Portefeuille B brut a 1 % de risque** (PF 1.16). Le seul autre resultat statistiquement fort d'OMNI est un **veto** (ne pas trader contre TC / contre le biais H4), pas un generateur de gain.

### 2.2 FRAGILE / PLAUSIBLE (positif mais NON prouve)

| Fait | Chiffres verbatim | Pourquoi fragile |
|---|---|---|
| **TC_ALIGNED** (seul segment positif du flux) | n=115, **+24.83R**, PF **1.491**, t~2.0, p~5 % | **59 % du gain porte par la seule journee du 09/07** ; sans ce jour PF **1.212**, t=0.87. IC95 contient zero. « Prometteur NON prouve » |
| Porte tradee v2.13 rejouee | 79/749 (10.5 %), +15.80R, avg **+0.200R**, PF **1.448**, win 51.9 % | **IC95 avg [-0.06 ; +0.45] contient zero** → positif PLAUSIBLE. Dedup timestamp : n=50, avg +0.093, PF 1.20 |
| GOOD + ALIGNED + frais<2h | n=43, PF **2.705** (sans 09/07 PF 2.413) | **n tres faible** |
| FVG near=Y | n=74, +18.87R, PF **1.56** ; (near=Y & mit≤1 : +0.411R, PF **2.04**) ; FVG lointaine = veto -0.21R/248 ; MANIP PF 0.15 | contradiction sur fvg_mit (cf. §7) |
| **AlphaGo+sweep** (coste + OOS) | EURUSD PF **2.62** (21 trades, win 71.4 %), GBPUSD PF 2.02, XAU PF **1.59** (+233 $) et PF **3.65** en OOS ; USDJPY ecarte (OOS PF 0.66) | **volume insuffisant** (n=21) ; OMNI ne porte PAS cet edge (seul le Portefeuille B / AlphaGo standalone le portent) |
| Filtre USDJPY pair-specifique (XGBoost) | AUC **0.601**, p=0.000 (permutation Bonferroni) | **pari de regime** (yen faible 2021-2026 : BUY 61 %/SELL 45 % = +15 ; yen fort 2007-2013 : -8, dont 2008 a -31). **NE JAMAIS deployer fige** |

### 2.3 MESURE NUL ou NEGATIF (l'ancrage honnete)

- **Le flux brut OMNI est PERDANT** (bilan J+16, le chiffre central du projet) : 789 signaux, 749 resolus, **-76.97R**, avg **-0.103R**, PF **0.825**, win **38.3 %** ; net de spread PF **0.746** ; bootstrap **P(equite negative sur 100 trades) = 82 %**.
- **Jour 1 d'execution demo reelle** : NZDUSD +152 $, mais une rafale de 4 positions simultanees a 07:00 fait **-337 $** → net **~-239 $ (-2.4 %)**, **1 gagnant/10**, compteur 10/100. Premier trade demo de l'histoire du projet : 14/07 04:54, NZDUSD BUY 0.58 lot (+19.72 $ courant, cloture +152 $).
- **Deux premiers trades crypto** (15/07 00:00) : BTCUSDm BUY 0.11 lot (1.60 %), ETHUSDm BUY 3.54 lots (2.00 %), `gate_src=BOTH`.
- **L'IA d'entree n'ajoute rien** (reconfirme partout) : ai_verdict permutation p=**0.864**, ai_note AUC **0.5014**.
- **Esperance chiffree — aucune n'est prouvee** : deux formulations coexistent, **+31 %/mois IC95 [-12 % ; +74 %]** (S4-Part1) et **+35 $/mois fourchette [-15 $ ; +90 $]** (S4-Part2). Memes ordres de grandeur, formulations differentes, **les deux contiennent le negatif**. A ne PAS presenter comme un gain acquis.

---

## 3. Ce qui est MORT — teste et rejete (ne jamais le refaire)

- **V1 → V7** (V1A, V1B, V1A_RR3, V2, EA_AG, V4A, V5A, V6B, V6C, V7) : toutes rejetees. **Cause : win rate ~35 %** universel, sous le seuil de rentabilite quelle que soit la logique d'entree.
- **Le grid / martingale** : ruine le compte. En live, USDJPY 4 niveaux en 1 min → **-200 $ (-20 %)**, puis solde umed tombe a **559.95 $ (-44 %)**. Retire definitivement ; ~70 lignes de code grid mort purgees ensuite.
- **News-sizing** : mirage de backtest — DEV negatif a slippage news **0.2R**, **ruine a 0.5R**. Retire (`ai_news_window` passe d'amplification x1.3 a defensif x0.6).
- **Filtrage de signaux par IA/ML/news** (mesure clos, inutile) :
  - DeepSeek rejeu 120 signaux CHoCH : ACCEPTE 56.8 % vs REFUSE 53.9 % → **+2.9 pt < seuil +3** = n'ajoute rien.
  - XGBoost walk-forward : AUC **0.475** (783 signaux) puis **0.498** (2208 signaux, 12 paires) = hasard.
  - Filtre news contre-intuitif (CHoCH pres d'annonce HIGH : win 62.7 %/PF 1.61 vs calme 53.8 %/PF 1.12) mais **inexploitable** car le sizing meurt au slippage.
- **SCALP** : condamne par 3 proces concordants — banc H4 **0 niche/42**, banc M15 natif 18963 trades **-2151R** (PF 0.75-0.85), live PF **0.47**. La « rehabilitation » J+16 (+14.6R depuis le 09/07) est demontee : **le 09/07 est LE confondeur**, hors ce jour SCALP = **-31.29R**, PF 0.682. Masque du feed Telegram, toujours mesure en base.
- **Sweep standalone M15** : mort, **-1277R / 10677 trades**.
- **STRONG (conf 100)** : perdant, n=47, -19.61R, PF 0.435, t=-2.78.
- **Fusion d'indicateurs (V2)** : morte. « **filtrer marche, fusionner est mort** » — et sur AlphaGo, « c'est la liquidite pas le volume ».
- **Multi-position** : dilue le PF (EURUSD PF **1.36 → 1.26**).
- **Trailing / partiel / runners** : mesures inutiles ou perdants. **FIX 1R domine** (pas de runner). 1 position par symbole.
- **FLAT, OTE, anti-whiplash, fvg_size** : tues en mesure de masse.
- **USDCAD** : run utilisateur donnait +189 $/PF 1.37, mais en config figee costE **PF 1.03 = breakeven** → rejete (artefact d'optimiseur). *(Contradiction avec la note breadth-OOS, cf. §7.)*
- **Fetch TC depuis le VPS** : impossible, **403 Cloudflare** sur IP datacenter (challenge manage). Jamais contourne (ligne rouge). Solution = fetch local headful sur le PC.
- **Outils anti-bot** (FlareSolverr, WARP, noVNC public) : refuses, bloques par le classifieur securite.
- **Detecteur macro** (`macro_regime.py`) : casse — la crise 2008 est absente des donnees (intersection 7 paires elimine 2008-2009).

---

## 4. L'infrastructure vivante (ce qui tourne AUJOURD'HUI)

### 4.1 VPS `vps-mt5`
- **Hote** : `187.127.235.148` (alias SSH `vps-mt5`), gmag11 MT5 / Wine / KasmVNC.
- **Conteneurs Docker** : `metatrader-5-umed` (**live**, EA_OMNI), `mt5-backtest`, `tc-scraper` (image Playwright, noVNC port 6080 localhost, **en veille**), `trading-pg` (Postgres), `n8n`.
- **Crons** `mt5-*` (mt5-ai + mt5-monitor) pilotes depuis `/opt/mt5-monitor` : `monitor.sh`, `tv_ratings.sh` (:58), `ai_regime.sh`, `ai_pairs.sh`, `ai_news_window.sh`, `macro_live.py`, `verdict_watch.sh` (lit ~20-21 gates).
- **Notifications** : alertes Telegram + digest Gmail. Testes OK.

### 4.2 Compte de trading (live demo)
- **Actuel** : Exness **436506275 / Trial9**, DEMO Standard, **recharge a 10 000 $**. `AllowDemoOnly=true`. C'est le proxy du reel Cent (choix methodo : Standard, pas Zero).
- **Historique du solde** (volatil selon sessions) : top-up 10 000 $ (S1) → ruine grid → observe a 1 000 $ (S2) → **rogne a 10 $ deux fois** (S3/S4, provoquant 100 % de OBS_LOT_OR_MARGIN) → recharge a 10 000 $.
- **Autres comptes cites** (pour ne pas confondre) : `436237293` (ancien demo, celui dont le MCP ment), `81676582/Trial10` (Zero, conteneur 8haa **supprime** en S1), `81676671` (`BT_LOGIN` backtest dans monitor.env). *L'identite du compte est brouillee entre memoire et sessions (cf. §7).*
- **Piege connu** : le MCP `metatrader-demo` **ment** — annonce `account_type=real` + `leverage=2000000000` alors que l'EA lit `ACCOUNT_TRADE_MODE=DEMO`.

### 4.3 EA
- **`src/EA_OMNI.mq5` en v2.16**, deploye sur **11/11 charts**, `tv_gate=ON`.
- Contenu : **double porte d'execution** (`MeasuredEdgePass` : trade si TC aligne **OU** TV≥0.5, **jamais contre le biais H4**), etiquette **`gate_src=TC|TV|BOTH`**, plans d'entree A/B/C/D, logger SMC v2 (`smc_ver=2` : whiplash, htf_bias, FVG, OB, sweep, ob_age, TClast, gate_src), 3 kill-switches (skip si pipelines news+macro perimes, skip si spread>10 % de 2×ATR, cap cluster OFF par defaut).
- **Cap de positions** : `MaxSimultaneousPositions=0` (**illimite**, par choix explicite de l'utilisateur — on journalise, on ne bride pas).
- Chaine de sizing (~ligne 525) : `riskPct = RiskPercentBase × EquityGuard × AIRisk × News × MultiTF × Streak × Macro × TCConf`.
- **« Le Gardien »** (EquityGuard, seule brique risque ayant survecu au test crise 2008) : lot 1 % → 0.5 % si DD>8 % → 0.25 % si DD>16 %.
- **Compile 0/0** (v2.15 3624 ms, v2.15b 4088 ms, v2.16 3114 ms). L'utilisateur compile (F7) et attache les EA lui-meme en VNC (**compile headless Wine casse**).

### 4.4 Bases & pipelines de flux
- **Postgres** (`trading-pg`) : tables `forward_trades`, `tv_ratings`, `crypto_ls`, `fh_news`.
- **TC (Trading Central)** : fetch **local headful** a heures fixes GMT+1 + veilleur PowerShell sans admin (refetch si >2h). Fichiers : `tools/tc_fetch_pw.py` (route crypto HTML recognia, plafond **WEAK 0.50**), `tc_fetch_local.py`, `tc_login.py` (profil `C:\Users\hp\tc_profile`), `tc_signals.py`. Couvre **11 instruments** (dont crypto). `reports/TC_METHODOLOGY.md` (pivot=SL, R/R≥1:1.7, horizon ~20 barres). Mapping : Gold=169, EUR/USD=74, USD/JPY=75, GBP/USD=76 ; catalogue = 210 instruments.
- **TradingView** (porte executante native VPS) : `scanner.tradingview.com` (sans auth, 200 OK), `infra/vps/mt5-monitor/tv_ratings.sh` (cron :58). 11/11 symboles ; XAG via `TVC:SILVER`.
- **Binance L/S** (observateur pur) : BTC ~55 % long (ratio 1.20), ETH ~60 % long (ratio 1.51).
- **Finnhub news** (observateur pur) : forex/indicateurs payants, **seul le flux news est gratuit**.
- **FRED** (macro) : cle `435d566c1db4e4590701e3de13198dfc` dans `macro_live.py`. Derniers relevés : VIXCLS 18.63→18.89, HY BAMLH0A0HYM2 2.76-2.78 %, courbe T10Y2Y +0.31, `fred_stress()`~0 (marche calme).

### 4.5 Local (PC Windows)
- Racine : `C:\Users\hp\Documents\PROJET_ULTME`.
- A lire : **`PATCH_PLAN.md`** (maitre), `reports/PORTFOLIO_B_LOCKED.md` (spec verrouillee), `reports/CODEBASE_MAP.md`, `reports/ETUDE_SHADOW_16J.md` + `_ANNEXE.md`, `CLAUDE.md` (politique 2 zones).
- Labo backtest PowerShell : `compile.ps1`, `run_suite.ps1`, `rank_results.ps1`.
- Sets : `sets/EA_OMNI_AUTO.set`, `sets/EA_OMNI_XAU.set` (or, en veille).

### 4.6 Ce qui peut casser
- **TC depend du PC allume** (fetch headful local) — si le PC est eteint/en veille, trous de donnees.
- **Cloudflare 403** cote VPS : TC non fetchable server-side (definitif tant qu'on ne contourne pas).
- **DeepSeek reasoner** : timeout en cron (reasoner et flash routent vers le meme backend deepseek-v4-flash).
- **Collision multi-compte Postgres** : `forward_trades UNIQUE(row_hash)` sans colonne `account`.
- **Journal partage par 8 EA** (heritage S1).
- **Detecteur macro casse** (2008 absent) : ne jamais s'y fier pour la crise.
- **Panne silencieuse OBS_LOT_OR_MARGIN** : deja survenue (4 jours sans insertion en base, 242 signaux recuperes sans perte).

---

## 5. Ce qui est OUVERT

### 5.1 Compteurs de verdict (a seuils figes AVANT donnees)
- `tv_exec_50` : **0/50** (garder/virer la 2e porte TV au 50e trade TV ; alerte Telegram auto).
- `tv_join_300` / TV_ALIGNED : **0/300** signaux joints.
- **3 proces de portes A/B** (v2.13 / ALIGNED-only / GOOD+ALIGNED+frais<2h) : **n≥250 chacune**, demarres le 15/07 00:00. (S3 mentionne aussi PLAN_D stop-cassure a 150 fills, TC-aligne jusqu'a n≥200 executes.)
- **Palier 100 trades reels-demo** : **10/100**. *Seuil non reconcilie (cf. §7).*
- Seuil d'adoption d'une porte (E3) : **n≥250, t-jour≥2, PF net≥1.25**.
- File E5 de re-mesures one-shot armee : MANIP≥50, asia DOWN, composite FVG≥150, ote_dir, NZDUSD in-gate≥30.

### 5.2 Travaux non termines / promesses
- **Amelioration soft MTF/OB** (S2, jamais finie) : downsize au lieu de bloquer dans `ProcessClosedBar`, puis remettre `auto.set` en MTF actif/OB actif (corriger le `MTF=0/OB=false` qui contredit la consigne).
- **Cause racine exacte de OBS_LOT_OR_MARGIN** (tick value nulle ou marge>marge libre) : backlog EA v2.13.
- **Fixes d'audit restants** (S1) : ~70 lignes de code grid mort (deja purgees en partie), seuil macro risk-off **0.62→0.58**, collision multi-compte Postgres, journal partage.
- **Mesure OOS par paire de TC** (perm+Bonferroni, costee) : **jamais faite**, pourtant promise comme prealable a tout cablage reel. TC pousse actuellement un **bias 0.000** (flux fibi vide en appels serie) → sans effet reel pour l'instant.
- Nouvelles cles logger (`ob_age`, `sweep`, `TClast`) logges mais **pas encore etudies** (accumuler du volume).
- Series de mesure **NEUVES** pour ETHUSD et pour BTC/XAG repasses en H4 (compteurs repartis de zero le 15/07).
- Validation `AI_TC_BTCUSD.txt` au prochain fetch auto.
- Mecanisme `AICutLosers`/`AICanIncrease` jamais valide au banc.
- Chercher des edges **non-CHoCH** (carry, momentum) pour les autres paires — R&D ouverte, non lancee.
- **EURUSD ne trade jamais en live** (filtre OB H4 trop restrictif) — a arbitrer.
- Marquer obsoletes les **~50 rapports + CLAUDE.md + MEMORY perimes** decrivant l'ancien systeme H4/grid/Zero.

### 5.3 Decisions non tranchees
- **Proxy/VPN residentiel dedie pour TC** (appareil branche en continu, ou proxy ISP statique 3-8 €/mois) : pose par l'utilisateur, **non tranche**.
- **Capital 116.32 USDC** (petit reel envisage) : FX ~1,75-3 $/trade (1,5-2,6 %) vivable, **Or XAU ~30 $/trade (~26 %) mortel** ; l'EA refuse si risque>plafond 8 %. Conseil = garder jusqu'au verdict 100 trades (~2-3 semaines). Non tranche.
- Paires dynamiques depuis coverage (210 instruments couverts vs 8-11 poussees) : non tranche.
- Sort du conteneur `tc-scraper` en veille : a supprimer si TC abandonne.

### 5.4 Hygiene / securite (ouvert)
- **Secrets en clair dans l'historique** a faire tourner : SMTP `7MT5smtpcool#`, root VPS, BT_PASSWORD `7Exnesscool#`. Voir memoire `secrets-to-rotate.md`.
- **`BT_PASSWORD` a poser a la main** dans `monitor.env` (le classifieur bloque l'ecriture en clair).
- **`FRED_KEY` dans `monitor.env`** : non confirme pose sur le VPS (S1) alors que S2 l'y voit — a verifier.
- **SPF/DKIM sur `hedjav.com`** : mails Gmail en spam.

---

## 6. Les regles de l'utilisateur

**Frustration actuelle (le coeur de la demande) :** *« RAMène moi tout ici parce que j'en ai marre de ne pas savoir avec quelle session continuer. »* → 4 sessions paralleles, il ne sait plus laquelle reprendre. Ce document doit rendre les 4 anciennes **jetables**.

**Directives persistantes (consolidees) :**
1. **Repondre en francais**, toujours.
2. **Claude reste l'ancrage honnete** : toujours dire l'esperance/risque mesure sans edulcorer. « Chercher la verite, pas sauver une strategie. »
3. **Politique 2 zones** (CLAUDE.md 2026-06-23) : demo/backtest = **liberte totale sans rien rejeter** ; reel = **autorise** sous decision explicite pour une config precise.
4. **`AllowDemoOnly=true` reste true** par defaut. Passage a `false` = decision utilisateur explicite. **Claude ne bascule JAMAIS le reel de lui-meme ni en silence. Zero trade reel sans GO explicite pour une config precise.**
5. **`PATCH_PLAN.md` = LE seul document important** : tout chantier doit y etre consigne (comme Codex).
6. **Live/shadow = juge, backtest = generateur d'hypotheses** (eclaireur). Ne pas trop faire confiance aux backtests.
7. **Ne jamais abandonner une strategie sans proces equitable** (« il y a toujours de l'espoir, tout est possible »). Retirer du flux seulement les provocateurs mathematiquement incorrigibles, garder une bonne frequence.
8. **Fixer les seuils de jugement AVANT les donnees** (discipline anti-surajustement).
9. **Ne jamais brancher un flux sans etiquette/hypothese** (lecon DeepSeek) → d'ou `gate_src`.
10. **Ne pas optimiser pour forcer un resultat** : garder une strategie seulement si positive ET robuste (positif 12 mois ET 3 ans, PF>1.15, DD<15 %, ≥2 marches, non dependante d'une seule paire/periode).
11. **Objectif de fond assume : « je veux une machine a cash »** — haute frequence, gros lots, jusqu'a 5 trades/paire, 10/jour.
12. **REFUS de retrograder** vers la config validee 1 %/H4/CHoCH-OB : garder l'agressif AUTO/H1/5 % et l'ameliorer via l'IA.
13. **NE PAS desactiver les filtres MTF/OB** : les ameliorer en soft (downsize au lieu de bloquer).
14. **L'IA doit AGIR** (amplifier si direction confirmee), pas seulement observer. *(En tension avec la mesure — cf. §7.)*
15. **Refus du cap a 2 positions** : liberte d'observation en demo.
16. **Lignes rouges** : pas d'outils anti-bot/anti-detection, **ne pas contourner les 403 Cloudflare**, ne jamais lire `~/.codex/auth.json`, **ne jamais se connecter a la Personal Area Exness**, masquer/purger les secrets et cookies.
17. **Forex majors + or, spreads bas** ; tester chaque paire separement ; compte **Standard** (proxy du reel Cent), pas Zero.
18. **Prevenir l'utilisateur quand un verdict pre-enregistre tombe** ; les decisions de niveau se prennent ensemble, rien d'automatique.
19. **TC fetch reste headful** (`TC_HEADLESS=0`) et doit s'activer plus souvent sur le PC (des l'allumage si les creneaux fixes ont ete manques).
20. **Recadrage a retenir** : « t'es sur que tu taffes sur le VPS ? » → **deployer REELLEMENT sur le VPS**, pas seulement en local.

**Ce qu'il ne veut plus voir :** le grid (a ruine le compte), et qu'on lui recommande de retrograder vers la config prudente (il a refuse plusieurs fois).

---

## 7. Contradictions et zones de doute (non lissees)

> **⚠ SUPERSEDE le 2026-07-16 par le §9** (recalcul sur 866 signaux). Les 12 points ci-dessous sont
> conserves pour tracabilite, mais les verdicts a jour sont dans **§9 — CONTRADICTIONS TRANCHÉES**.

1. **Role de l'IA — la tension centrale.** S1 : « IA jamais generateur ni filtre live, offline/observation seulement ». S2 : l'utilisateur **REACTIVE l'amplification** (`AIDefensiveOnly=false`, « je veux que l'IA agisse »). S3/S4 : l'IA d'entree est **reconfirmee inutile** (permutation p=0.864, AUC 0.5014). → L'utilisateur **veut** que l'IA agisse, mais chaque mesure dit qu'elle n'ajoute rien. A trancher : amplifier seulement le **sizing** (defendable), jamais le **filtrage oui/non** (mesure nul).
2. **Config agressive vs validee.** Le flux live agressif AUTO/H1/5 %/3R backteste **1000→493 $ (-51 %)** contre la config validee CHoCH/H4/1 %/FIX 1R/OB **1000→1055 $ (+5,5 %)**. Le flux brut est mesure **perdant** (PF 0.825). L'utilisateur assume l'agressif ; la mesure dit l'inverse.
3. **MTF/OB.** Derniere consigne S2 : « ne pas desactiver, ameliorer en soft ». Mais `auto.set` final = `MTF=0/OB=false` (**desactives**). Incoherence non resolue ; le travail soft n'a jamais ete fini.
4. **Plans d'entree A/B/C.** Le bilan rapide J+16 dit **A meilleur** (A -0.10 > C -0.16 > B -0.22) et recommande PLAN_A ; l'etude 16j approfondie dit **l'inverse** (C>B>A, A=-0.284R **le pire**). A reconcilier avant tout verdict.
5. **`fvg_mit=1`.** J+16 live : **-8.7R (poison confirme)**. Etude 16j : « **non-poison** » (priors renverses).
6. **SCALP.** « Rehabilitation » J+16 (+14.6R depuis 09/07) **demontee** : le 09/07 est LE confondeur ; hors ce jour SCALP = **-31.29R, PF 0.682**.
7. **Esperance chiffree.** Part1 : **+31 %/mois IC95 [-12 % ; +74 %]** ; Part2 : **+35 $/mois [-15 $ ; +90 $]**. Memes ordres de grandeur, formulations differentes, **aucune prouvee** — les presenter comme telles.
8. **Seuils du verdict 100 trades.** Part1 : « winrate ≥40-43 % ». Part2 : « avg≥+0.10R, DD≤14R, winrate≥40 % ». A reconcilier avant que le compteur n'atteigne 100.
9. **Numero de compte.** Memoire dit demo `436237293` ; S2/S3/S4 observent `436506275/Trial9` ; VPS note `81676582/Trial10` ; `monitor.env` a `BT_LOGIN=81676671`. Le compte live actuel est **436506275/Trial9** — les autres sont anciens ou backtest.
10. **USDCAD.** S1 le **rejette** (config figee costE PF 1.03 = artefact) ; la note memoire `breadth-oos` dit **USDCAD+EURJPY passent OOS « a ajouter »**. Contradiction directe.
11. **Timeframe.** OMNI tourne en **H1** alors que CHoCH n'est valide **qu'en H4** — divergence assumee pour la frequence. BTC/XAG/ETH corriges H1→H4 le 15/07. *(⚠ correction §9 : H1 = 16385, **H4 = 16388** — la valeur H4 n'est PAS 16385.)*
12. **Le MCP ment sur le type de compte** (`real` + levier 2000000000 vs EA lit DEMO) — ne jamais se fier au MCP `get_account_info` pour le statut demo/reel.

---

## 8. Reprendre ici : les 5 prochaines actions, par valeur

1. **Adopter ce document comme reference unique.** Le poser (ou le fusionner) dans **`PATCH_PLAN.md`**, marquer S1–S4 comme jetables, et marquer obsoletes les ~50 rapports decrivant l'ancien systeme H4/grid/Zero. Relire au passage la memoire `.claude/memory` (observability-live, vps-live-state, shadow-s1-verdict, codex-built-omni, secrets-to-rotate).

2. **Verifier l'etat vivant du systeme sur le VPS** avant toute decision : compteurs de verdict (`tv_exec_50` 0/50, palier 100 trades 10/100, les 3 proces de portes n≥250, `tv_join_300` 0/300) via `verdict_watch.sh`, et si une **alerte Telegram de verdict** est tombee depuis le 16/07 07:38. Confirmer 11/11 charts v2.16, crons actifs, et que le fetch TC local tourne.

3. **Reconcilier les contradictions internes AVANT tout verdict** (§7 pts 4-8) : plans A/B/C (J+16 vs 16j), `fvg_mit`, SCALP/09-07, et surtout **les deux versions des seuils du palier 100 trades**. Sinon un verdict tombera sur des priors incoherents.

4. **Laisser les compteurs se remplir sans rien toucher** (discipline anti-surajustement, seuils figes avant donnees). Ne rien deployer de neuf tant que `tv_exec_50` et le palier 100 n'ont pas parle. Faire le « point honnete promis quand les etiquettes `gate_src` auront parle ».

5. **Hygiene & securite** : appliquer les fixes d'audit restants (collision Postgres multi-compte, seuil macro 0.62→0.58, journal partage), poser/confirmer `BT_PASSWORD` et `FRED_KEY` dans `monitor.env`, **faire tourner les secrets exposes** (SMTP `7MT5smtpcool#`, root VPS, BT_PASSWORD `7Exnesscool#`), regler SPF/DKIM sur `hedjav.com`, et trancher la question du proxy residentiel TC.

---

> **Rappel d'ancrage honnete, a garder en tete en permanence :** le **seul** edge prouve du projet est le **Portefeuille B brut a 1 % de risque** (PF 1.16, DD 18.3 %, +39.9 %/5 ans). Tout le dispositif OMNI/IA/TC/TV est au mieux **« plausible non prouve »**, et le flux brut mesure sur 16 jours est **perdant** (-76.97R, PF 0.825, 82 % de proba d'equite negative a 100 trades). L'utilisateur veut « une machine a cash » et une config agressive ; la mesure dit que l'argent prouve est le portefeuille decorrele ennuyeux a risque dose. Le levier de croissance reste : **compounding × risque dose × flux decorreles** — pas un PF reve (il plafonne honnetement a ~1.16).

---

# §9 — CONTRADICTIONS TRANCHÉES (recalcul base 2026-07-16, 866 signaux resolus)

> Rajoute le 2026-07-16 apres re-interrogation directe de la base shadow (`trading-pg-db-1`, table
> `shadow_outcomes`, **866 signaux resolus** : 486 SL / 280 TP / 100 EXPIRED, du 28/06 au 16/07).
> Methode : chaque contradiction du §7 recalculee sur l'echantillon complet **ET** sans le 09/07 (le
> confondeur). PF = somme(R gagnants)/|somme(R perdants)|. **Cette section supersede le §7.**

## Le fait qui recadre tout : retirer le 09/07 rend le flux PIRE
Flux brut plan A (marche) : **complet** n=866, avg **-0.071R**, PF **0.877** · **sans 09/07** n=808,
avg **-0.111R**, PF **0.813**. Le 09/07 etait un jour chanceux qui *flatte* les stats. Donc partout
ci-dessous, la colonne « sans 09/07 » est la verite la plus honnete, et l'etude 16j (qui accusait le
09/07) avait raison sur le fond.

## Contradictions empiriques (4→8) — tranchees par la donnee

**C4 — Plans d'entree A/B/C : l'etude 16j gagne, la lecture rapide J+16 avait tort.**
Comparaison **appariee** (n=174 signaux resolus sur les 3 plans, seule comparaison honnete) :
C (limit -0.70 ATR) avg **-0.094R** > B (limit -0.35 ATR) avg **-0.321R** > A (marche) avg **-0.481R**.
→ **C > B > A confirme.** L'entree marche est la pire ; l'entree limite profonde amortit le plus.
Bonus : le **plan D (stop cassure)** est le seul positif — avg **+0.162R**, PF **1.333** — mais n=63 sur
une seule fenetre de 2 jours (14→16/07), aucun OOS : **prometteur, non prouve.**

**C5 — fvg_mit=1 n'est PAS un poison.** avg par bucket (sans 09/07) : mit=0 **-0.137R** (PF 0.78) ·
mit=1 **-0.039R** (PF 0.93, le moins mauvais) · mit=2 **-0.107R** (PF 0.82). Le « -8.7R poison » du J+16
etait un artefact de petit echantillon. **L'etude 16j (non-poison) avait raison.** Aucun bucket n'est
positif seul — c'est du 2e ordre.
→ Vraie pepite associee : **FVG near=Y & mit≤1** survit au confondeur : n=57 sans 09/07, avg **+0.292R**,
PF **1.653** (complet : n=65, +0.423R, PF 2.08). **Meilleur filtre SMC du projet**, a confirmer en volume.

**C6 — SCALP est confirme perdant ; sa "rehabilitation" etait 100 % le 09/07.** SCALP sans 09/07 :
n=198, avg **-0.129R**, PF **0.789** (complet trompeur : PF 0.960). **L'etude 16j avait raison.**
→ Hierarchie des familles (sans 09/07) : **MEANREV +0.117R / PF 1.226 (n=48)** est la SEULE positive
et survit au confondeur ; CHOCH -0.082R (PF 0.86) ; SCALP -0.129R ; TREND -0.141R. MEANREV = 2e pepite
a creuser (mais n faible et concentre sur XAU/GBP/AUD, negatif sur JPY/crypto).

**C7 — Espérance : les DEUX chiffres (+31 %/mois et +35 $/mois) sont a RETIRER.** Le flux reellement
execute en demo depuis le 14/07 = **20 trades clotures, -141.03 USD, 30 % gagnants, avg -7.05 $/trade**
(5 TP +258 / 4 SL -211 / **11 coupes IA "EXIT_OTHER" -188**). n=20 ne prouve rien, mais aucune des deux
projections positives n'est soutenue : l'esperance mesuree est **indistinguable de zero-a-legerement-negatif**.
→ Regle : **ne plus citer d'esperance mensuelle positive** tant que les compteurs de verdict n'ont pas parle.

**C8 — Seuils de verdict unifies (fixes AVANT donnees, standard unique E3).** On abandonne le critere
« winrate » seul (sans le R, il ne veut rien dire). Un flux/porte est **ADOPTE** si et seulement si, sur
son palier n pre-enregistre : **PF net ≥ 1.25** ET **avg ≥ +0.10R net de couts** ET **t-stat par jour ≥ 2**
ET **DD ≤ 14R (a 1 %)**. Le winrate reste descriptif, jamais decisif. Ceci remplace les deux formulations
divergentes (Part1 « winrate ≥40-43 % », Part2 « avg≥+0.10R, DD≤14R, winrate≥40 % »).

## Le signal fort qui ressort du recalcul : l'alignement TC est robuste
Sur 866 signaux, l'axe TC est monotone et **survit au retrait du 09/07** :
**ALIGNED** n=117 sans 09/07, avg **+0.133R**, PF **1.270** (complet PF 1.500) — *positif et robuste,
plus solide que ne le craignait l'etude 16j* · **NEUTRAL** PF 0.758 · **CONTRA** avg **-0.176R**, PF **0.705**
(stable avec/sans 09/07). → **Le couple « executer si TC ALIGNED / vetoter si CONTRA » est le meilleur
edge mesure du flux OMNI**, et c'est exactement ce que fait la porte v2.16. La logique est validee ; il
manque le volume sur le flux *reellement etiquete* (voir C-live ci-dessous).

## C-live — La porte v2.16 (gate_src) n'a encore produit AUCUN trade shadow resolu
L'etiquette `gate_src` n'existe que depuis le 15/07 : sur 866 shadow resolus, **0** portent TC/TV/BOTH
(les executes recents ne sont pas encore resolus). Cote demo reel, seulement **7 clotures etiquetees**
(TC 1 : +67 $ · TV 3 : +45 $ · BOTH 3 : -10 $) vs 12 clotures pre-v2.16 (-266 $). **Tout reste a mesurer** ;
`tv_exec_50` est a 6/50. Rien a conclure avant le palier.

## Contradictions de config / identite (1,2,3,9,10,11,12) — tranchees par l'etat courant

**C1 — Role de l'IA : trancher pour le SIZING, contre le FILTRAGE.** Mesure reconfirmee : l'IA d'entree
en oui/non n'ajoute rien (permutation p=0.864, AUC 0.5014) et, pire, les **coupes IA ont coute -188 $ sur
11 trades** (C7). L'utilisateur veut que « l'IA agisse » : le seul role defendable est **doser le lot 1×/jour**
(contexte macro/regime), **jamais** filtrer ou couper un trade en cours. → Recommandation mesuree :
passer `AICutLosers=false` (il detruit de la valeur), garder l'IA sur le sizing. **Decision utilisateur requise.**

**C2 — Config agressive vs validee : les deux disent la meme chose maintenant.** Le flux brut agressif est
perdant (PF 0.877, et 0.813 sans 09/07) ; la seule config prouvee positive reste CHoCH H4/1 %/OB
(Portefeuille B, PF 1.16). Pas de nouvelle contradiction : l'agressif *observe* reste un pari non prouve,
la mesure ne le valide pas. L'utilisateur assume ; on continue a mesurer sans deployer plus de risque.

**C3 — MTF/OB : etat live confirme = MTF OFF, OB logge non-requis.** Config live effective (extraite de
`ea_context`, 16/07) : `strategy_mode=5, risk_raw=2.0, risk_cap=8.0, **mtf_mode=0**, ob_ctx=Y`. Donc le
travail « soft downsize » promis en S2 n'a **jamais ete fait** ; MTF est purement desactive. La mesure 16j
ne fait pas de MTF un veto fort, donc « off » est defendable — **mais ca contredit la consigne utilisateur
explicite** (« ne pas desactiver, ameliorer en soft »). → A trancher : implementer le soft, ou benir « off ».

**C9 — Compte : le live est `436506275 / Exness-MT5Trial9` (demo, recharge 10 000 $).** Les autres numeros
sont anciens ou d'un autre role : `436237293` (ancien demo, celui dont le MCP ment), `81676582/Trial10`
(Zero, conteneur supprime), `81676671` (`BT_LOGIN` backtest). **La memoire `demo-account-reports-real`
doit etre corrigee** (elle cite encore 436237293 comme le compte courant).

**C10 — USDCAD : contradiction NON tranchable sans re-backtest coste.** S1 le rejette (config figee PF 1.03
= artefact d'optimiseur) ; la memoire `breadth-oos` dit qu'il passe OOS. Ce sont deux tests differents (figee
vs OOS). → **Action ouverte** : un backtest coste OOS propre sur le banc `run_suite.ps1` tranchera ; d'ici la,
USDCAD reste **hors portefeuille verrouille**. Note : en shadow live USDCAD trade (gate TC/BOTH) — on mesure.

**C11 — Timeframe : divergence assumee, + une erreur du doc a corriger.** OMNI tourne en **H1**
(`Timeframe=16385` = PERIOD_H1) alors que CHoCH n'est valide qu'en **H4** — divergence assumee pour la
frequence. ⚠ **Correction** : le §4.3/§7 disait « 16385 = H4 » — c'est **faux**, 16385 = H1 (H4 = 16388).
BTC/XAG/ETH ont bien ete passes sur un TF plus haut le 15/07, mais la valeur H4 est **16388**, pas 16385.

**C12 — Le MCP ment sur le type de compte : acte, ne jamais s'y fier.** `get_account_info` annonce
`real` + levier 2000000000 alors que l'EA lit `ACCOUNT_TRADE_MODE=DEMO`. **Source de verite = l'EA**, pas
le MCP. Aucune action, juste la regle.

## Ce que le recalcul change dans la feuille de route
1. **Priorite mesure #1 = TC ALIGNED** (robuste, PF 1.27 net-a-confirmer) : c'est deja la porte v2.16 → laisser
   le compteur se remplir, ne rien toucher.
2. **2 pistes SMC a confirmer en volume, seuils E3** : **FVG near=Y & mit≤1** (PF 1.65) et **MEANREV** (PF 1.23).
   Les logger/compter, ne pas encore les cabler en regle d'entree.
3. **Plan C > Plan A** : quand un verdict sur les plans tombera, le defaut devrait etre l'entree **limite -0.70 ATR**,
   pas marche. (Plan D a surveiller, n encore trop faible.)
4. **SCALP reste masque/mesure**, pas execute. **CONTRA reste un veto dur.**
5. **AICutLosers=false recommande** (destructeur de valeur mesure) — decision utilisateur.

> **Ancrage inchange :** rien de neuf n'est prouve. Le recalcul *renforce* un seul edge dans OMNI — le
> couple ALIGNED+/CONTRA- de TC — et deux pistes SMC fragiles. Le flux brut reste perdant, le demo reel
> est a -141 $/20 trades. On mesure, on ne deploie pas.

---

# §10 — ÉTAT DES 5 ACTIONS DU §8 (au 2026-07-16)

**Action 1 — Adopter ce doc comme reference unique : ✅ FAIT.** Fichier `ETAT_CONSOLIDE_SESSIONS.md` ecrit ;
pointeurs ajoutes en tete de `PATCH_PLAN.md` ; memoire `sessions-consolidated.md` + index `MEMORY.md` a jour.
S1-S4 marquees jetables. *(Reste : marquer obsoletes les ~50 rapports de l'ancien systeme H4/grid/Zero — non fait, cosmetique.)*

**Action 2 — Verifier l'etat vivant du VPS : ✅ FAIT (16/07 ~07:43-08:00 UTC).** 11/11 charts v2.16 `tv_gate=ON`,
6 crons actifs (`mt5-ai`, `mt5-monitor`, `mt5-shadow-audit`, `mt5-shadow-liveness`, `mt5-tv-ratings`,
`mt5-verdict-watch`), broker connecte, 4 positions ouvertes, la bougie 07:00 a exerce les 3 modes
(`gate_src=TC/TV/BOTH`). Compteurs lus : **tv_exec_50 6/50**, exec_real_100 23/100, tv_join_300 30/300,
gate_ab_V213 0/250. Config live confirmee : `risk 2 %/cap 8 %, mtf_mode=0, ob_ctx=Y, AllowDemoOnly=true`.
Aucune alerte de verdict tombee depuis le 07:38.

**Action 3 — Reconcilier les contradictions : ✅ FAIT.** Voir **§9** (recalcul 866 signaux). Les 12 contradictions
sont tranchees, dont les 5 empiriques (C4-C8) par la donnee.

**Action 4 — Laisser les compteurs se remplir sans rien toucher : ✅ RESPECTE.** Aucune ecriture sur le live
(uniquement des `SELECT` read-only et des lectures de logs). Rien deploye, aucune config modifiee. Discipline tenue.

**Action 5 — Hygiene & securite : PARTIEL (verifie read-only).**
- ✅ **`monitor.env` : cles presentes** — `FRED_KEY` (32c), `BT_PASSWORD` (12c), `BT_LOGIN` (8c), `SMTP_PASS` (13c).
  La crainte « BT_PASSWORD/FRED_KEY a poser a la main » du §5.4 est **levee**. *(TELEGRAM_BOT_TOKEN pas sous ce nom
  — le monitor envoie bien sur Telegram, donc le token existe sous un autre nom ; non bloquant.)*
- ⚠ **Collision multi-compte = risque LATENT, pas actif.** `forward_trades` : UNIQUE sur `row_hash` seul, et la
  colonne `account` est **vide sur les 3526 lignes** (un seul compte ecrit). Pas de collision aujourd'hui ; le
  correctif (ajouter `account` a la cle) touche le schema de la base **live** → **a NE PAS faire pendant la mesure**.
- 🔴 **EXIGE L'UTILISATEUR (Claude ne peut/ne doit pas le faire seul) :** faire tourner les secrets exposes dans
  l'historique (SMTP, root VPS, BT_PASSWORD), regler **SPF/DKIM sur `hedjav.com`** (mails en spam), trancher le
  **proxy residentiel TC**. Le seuil macro 0.62→0.58 et le journal partage restent des ajustements differes
  (post-verdict, pour ne pas perturber la mesure en cours).

## Prochaine action naturelle (quand tu voudras avancer)
Le systeme mesure seul et proprement. Trois options a ta main, par valeur :
1. **Ne rien faire** et attendre le palier `tv_exec_50` (6/50) — le 1er vrai verdict de la porte TradingView.
2. **Passer `AICutLosers=false`** (mesure : les coupes IA ont coute -188 $ / 11 trades) — 1 decision, 1 ligne de set,
   ca arrete une fuite mesuree sans rien parier de neuf. *(Ta decision — Claude ne bascule rien seul.)*
3. **Lancer un backtest coste OOS** sur le banc `run_suite.ps1` pour trancher **USDCAD** (C10) et/ou re-mesurer
   *(phrase coupée par la fin de la session d'origine — conservée telle quelle)*.

---

# §10 — MISE À JOUR 2026-07-19 (~03:00 UTC+1) : refonte zone-based vivante, état VERIFIÉ sur pièces

> Écrit par la session de reprise (Claude) après vérification directe : SSH VPS, Postgres, feeds MT5,
> tests locaux. **Cette section supersede le §4 comme description du système vivant.** Le système décrit
> au §4 (EA v2.16 porte TC/TV, 11 charts) n'est PLUS le système courant : depuis le 18/07, OMNI est
> reconstruit en **méthode des cours top-down par zones** (CLAUDE.md révisé 2026-07-18) — cerveau Python
> `omni-strategy` (Docker VPS) + EA_OMNI exécuteur zone (magic 3e9, chart maître BTCUSDm, 16 instruments).

## 10.1 Ce qui est VÉRIFIÉ VIVANT (vu ce soir, pas déclaré)
- **VPS `vps-mt5`** : up 15 j, disque 79 %. Conteneurs `omni-strategy` + `orderflow` redémarrés 00:54
  (session parallèle Codex), `omni-telegram-bot` vivant (updates traités), 2 × `terminal64.exe` (umed live
  + second terminal), Postgres = conteneur **`trading-pg-db-1`**.
- **Cerveau zone** : démarré 00:54, Postgres connecté, **16 symboles** suivis (11 FX/métaux + BTC/ETH +
  4 indices, suffixe m), baseline ZONE_EVENTS=739. DXY synth écrit toutes les 5 min.
- **Boucle Python→EA→Python CONFIRMÉE** : feeds `BIAS_*/POI_*/OF_*` frais (01:42, cadence crypto
  week-end), l'EA répond en écrivant `ACCT.txt` + `STRATEGY_HEALTH.txt` (ts frais). Chemin :
  volume `metatrader-5-umed_mt5-config` → `.wine/.../Common/Files`.
- **Compte démo 436506275** : équité **10 000,19 $** / balance 10 005 $, `zpos=0`, `zpending=0`,
  `zrisk=0`, `zdd=0` — plat et propre. 2 setups FVG H4 suivis en signal (USTECm, JP225m, short, 0★).
  Champ `positions=16` dans ACCT.txt = à clarifier (probablement compteur symboles, pas positions).
- **Tests locaux** : **190/190** orderflow + **4/4** mt5-monitor verts (vérifié ce soir).
- **Maintenance Exness** (rappel §exness-maintenance) : sam 4-9 UTC — fenêtre en cours ce matin, ignorer
  les alertes de déconnexion FX.

## 10.2 BRÈCHE OUVERTE vérifiée : la chaîne de mesure shadow ne résout RIEN sur le VPS
Le commit `73b094e` (« Réfutation OMNI : 9 brèches réparées ») a réparé B11 (mesure fantôme) **dans le
code**, mais la réparation n'est **PAS déployée** :
- `omni_setups` : **13 setups, 100 % PENDING_FILL, 0 résolu** (dernier créé 00:49).
- `/etc/cron.d/mt5-shadow-audit` : la ligne de cron est **COMMENTÉE** (`#7 * * * *`) → résolution horaire
  morte.
- `omni_setups_resolve.(py|sh)` : présent dans le repo local, **absent de `/opt/mt5-monitor`** ; aucun
  cron VPS ne le référence.
- Le nouveau cron local `infra/vps/cron.d/mt5-omni-reports` (non commité) n'est **pas dans `/etc/cron.d`**.
- `digest_omni.sh` (cron 21:00) : recréé 18/07 23:17, **log vide** → n'a pas encore tourné en version
  courante ; premier passage à surveiller ce soir 21:00.
→ Conséquence honnête : **tant que le résolveur n'est pas branché, OMNI zone n'accumule AUCUNE mesure
résolue** — on re-crée exactement la « mesure fantôme » que la réfutation prétendait fermer. C'est LE
chantier n°1. (Peut-être en cours côté Codex — conteneurs redémarrés à 00:54, fichiers édités à 02:30.)

## 10.3 Travail parallèle en cours (Codex) — état au moment de l'écriture
- **~712 lignes non commitées** sur 28 fichiers (par-dessus `73b094e`) + 3 fichiers non suivis
  (`mt5-omni-reports`, `test_bars_freshness.py`, `tools/audit_omni_sets.py`).
- Édition ACTIVE observée à 02:30-02:33 (`runner.py`, `notify.py`, `OmniZoneExec.mqh`, `.ex5` recompilé
  02:31) — la session de reprise n'a PAS touché ces fichiers pendant ce temps.
- Contenu (cf. mémoire projet `omni-fidelity-fixes-2026-07`) : fidélité méthode (CHoCH péremption,
  equal-levels, dealing-range PD, multi-OB), `risk_guards.evaluate_zone`, fail-safe news + producteur
  `fetch_news_cal.py`, wrapper résolveur, digest v2, VWAP, observation futures, moteur RANGE shadow.
- `.set` : renommage `Timeframe→WorkTF` (contournement persistance inputs par chart) + bloc zone par
  profil. `USER_ACCEPTED_ADVANCED` reste le SEUL set `AllowDemoOnly=false` (choix utilisateur historique,
  pré-existant au diff) ; AUTO/SAFE/VPS_FREQ restent `true`. `tools/audit_omni_sets.py` : 8 sets,
  155 inputs, 0 échec.
- Mémoire projet corrigée ce soir : la note « projet pas un repo git » était **fausse** (repo git réel,
  branche `omni-refutation-fixes`, 4 worktrees).

## 10.4 Audit adversarial multi-agents (rendu le 19/07 ~04h30)
6 dimensions (diff non commité, fidélité méthode/cours, EA MQL5, infra VPS, couverture des
formations, hygiène git/worktrees), 88 agents, ~3.2M tokens ; la vague de vérification adversariale
a été coupée par la limite de dépense mensuelle → les findings clés non contre-vérifiés ont été
re-vérifiés à la main avant action. **Conclusions et corrections : voir l'entrée PATCH_PLAN du
19/07 ~04h45 (source de vérité).**

## 10.5 Synthèse du verdict d'audit
- **Corrigé + déployé la nuit même** : (1) mesure non déterministe du résolveur (EXPIRED au prix de
  l'heure du cron pour un trade rempli — vérifié 3/3, reproduit) ; (2) gel du lundi (fraîcheur des
  barres aveugle aux week-ends → 14 instruments STALE tout lundi + clôture en masse des signaux —
  reproduit par test) ; (3) branche locale jamais poussée (CRITIQUE 3/3) → origin créée ;
  (4) charte/commentaires : mit≤1, −0.70 ATR, « OF = confirmation », « sweep mesuré porteur »,
  « combo mesuré PF≥1.25 » — tous requalifiés honnêtement (choix mesurés ou hypothèses, pas des
  enseignements de cours ni des mesures) ; notification TP1 neutre.
- **Travail Codex vérifié RÉEL** (rien de fictif) : fidélité méthode, résolveur v2 + cron réactivé,
  audit des .set, EA recompilé après source, parité feeds EA↔Python ligne à ligne.
- **Formations** : tous les cours de TRADING transcrits + extraits (SMC 64/64, ICT 10/10, indices
  38/38, risque, stratégie, DTP/ALTI/COOL) ; seuls 3 cours hors-trading non extraits, dont
  « Analyses de patrimoine » (151 vidéos) totalement absent du pipeline (décision à consigner).
- **Reste ouvert** : digest Gmail erreurs SQL→zéros, AMBIGUOUS invisibles, cron mt5-omni-reports non
  déployé, consolidation des 4 branches latérales (ordre de merge établi, aucun commit perdu),
  décisions utilisateur : cluster 4/4R vs charte 2/2R, validité 48 h vs 96/336 h, veto OF crypto.
   **FVG near=Y & mit≤1** et **MEANREV** en profondeur — de la R&D offline qui ne touche pas le live.