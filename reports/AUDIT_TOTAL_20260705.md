# AUDIT TOTAL — OMNI Shadow semaine 1, intégration SMC/ICT, maths du risque

Date : 2026-07-05 soir · Auteur : Claude (audit indépendant, lecture seule)
Sources : PATCH_PLAN.md intégral (3293 lignes), VPS `vps-mt5` en direct (Docker, crons, Common Files, logs MT5), **contre-vérification Postgres** (toutes les vues `v_shadow_*` re-interrogées), `src/EA_OMNI.mq5` + outils TC + `.set` vérifiés ligne à ligne, transcript Codex (`~/.codex`), dossier `~/.claude` global.

**Fiabilité de PATCH_PLAN : excellente.** Chaque chiffre clé (PF, R, DD, ventilations) a été recalculé indépendamment dans Postgres → identique. L'auto-rapport de Codex est honnête.

---

## 0. TL;DR

1. **Le shadow a tourné une vraie semaine** (29/06 → 03/07, 10 paires H1, compte démo 436506275 / Exness-MT5Trial9) : 310 signaux théoriques, tous résolus en OHLC M1 via l'API MT5.
2. **Verdict mesuré : NO-GO micro-exécution.** PF théorique **0.80**, espérance **−0.12R/signal**, whiplash **21.9 %** (> seuil 10 %), DD théorique de séquence **41 pts de %**, TC_OK 27.7 % (< 80 %). 4 critères sur 6 échoués. Zéro ordre réel, zéro dépassement de plafond de risque (max 2.00 % pour cap 8 %).
3. **Mais la semaine a produit exactement ce qu'un shadow doit produire : des cibles.** Contextes positifs mesurés : BTC (PF 1.63), XAU (1.56), USDJPY (1.05), TC_ALIGNED (1.56), MEAN-REVERSION (1.81), London/Asia (≈1.03-1.06), IA « ACCEPTE » (1.19). Contextes destructeurs : TC_CONTRA (0.33), régime VOLATILITE (0.38), Overlap London/NY (0.47), SELL (0.63).
4. **L'infrastructure de mesure est maintenant de niveau professionnel** : résolution automatique horaire (cron `mt5-shadow-audit`), 18 vues KPI, MFE/MAE multi-horizons, RR requis vs RR planifié, archivage TC en base, Adminer.
5. **Deux corrections mathématiques actées et vérifiées** (mes calculs = ceux de `loss_streak_prob.py`) : ton tableau « pertes consécutives » était en réalité `q^k` ; la vraie proba d'une série ≥5 pertes sur 100 trades à 50 % de winrate est **81 %**, pas 3 %. Et la matrice RR×WR avait une case fausse (40 %/1:2 = +0.20R = PROFIT).
6. **SMC/ICT** : OMNI a déjà CHoCH, swings, Order Block (`RequireOBContext`), sessions ; il n'a **ni FVG, ni OTE, ni AMD, ni mitigation, ni filtre liquidité** — et bonne nouvelle : tout ça est de la pure price action, donc **backtestable sur 5 ans** en plus du shadow (contrairement à TC/IA/news). Plan d'intégration proposé plus bas, en mode « instrumentation d'abord ».
7. **Proxy/VPN résidentiel** : rien d'actif sur le VPS aujourd'hui, mais les scripts TC sont déjà **proxy-ready** (`TC_PROXY_*`). Options détaillées en §11 — recommandation : Tailscale exit-node (gratuit) ou proxy ISP statique ; en attendant, fetch local planifié.

---

## 1. Chronologie vérifiée de la semaine (28/06 → 05/07)

| Date | Événements (vérifiés VPS/Postgres/PATCH_PLAN) |
|---|---|
| 28/06 | TC enrichi (`AI_TC_DETAIL_*` : trend/RR/assessment/pivot/entrée/cibles/fraîcheur, garde 36 h anti-vieille-publication) ; plan shadow théorique complet (SL/TP ATR ou niveaux TC via `ApplyTCShadowPlan`) ; sessions GMT+1 journalisées ; `cron_notify`/`cron_summary` (Telegram silencieux sauf erreur) ; `digest_shadow` Gmail. 1ʳᵉ attache soir : 7 OBS_SIGNAL. |
| 29/06 | Incident MetaEditor (`EX5 write error` → droits root/abc corrigés, règle chown après docker cp) ; normalisation symbole (`SymbolBridgeKey`, `ExternalSymbolKey`) ; **scoring TC v2** (`tc_scoring.py` : STRONG/GOOD/WEAK/WATCH_ONLY, confiance 0-100, garde anti « unfavorable = petit vote ») ; fuseau TC GMT+1 ; cron TC VPS **désactivé** (Cloudflare) ; Telegram multi-destinataires + filtre NO_SIGNAL (mode important, cooldown 360 min) ; **ré-attache OMNI 10 paires H1** → le shadow tourne. |
| 30/06 → 03/07 | Shadow en continu (227-251 événements/jour en base). Dernier signal ven. 03/07 20:00 UTC (fermeture marché). |
| 04/07 | Audit semaine 1 par Codex ; correction Telegram HTML ; **`market_guard.sh`** (stop des appels IA/news hors marché, cryptos 24/7, bug USDC→USDCAD corrigé) ; création **`shadow_outcomes`** (310 signaux seedés). |
| 05/07 | **Résolveur OHLC** (`shadow_resolve_mt5.py` dans le conteneur, numpy downgradé 1.26.4) → 310 résolus ; 18 vues KPI ; multi-horizons 1h→24h ; `setup_family/setup_reason` ajoutés à l'EA (les 310 anciens = UNKNOWN_LEGACY) ; Adminer (127.0.0.1:18080) ; compile locale corrigée (`C:\Program Files\MetaTrader 5`) ; **coupe-circuit pertes consécutives** (`MaxConsecutiveLosses` + pause) ; `planned_rr/required_rr` en base ; **cron horaire `mt5-shadow-audit`** ; archivage TC → `tc_signal_snapshots` ; scripts TC proxy-ready (`TC_PROXY_SERVER/USERNAME/PASSWORD/BYPASS`) ; réponse point par point à ta checklist dans PATCH_PLAN §2909+. |

**État à l'instant T (05/07 ~22h)** : conteneurs up depuis 03/07 (0 restart) ; terminal connecté (436506275, 0 position) ; nouveau `.ex5` (hash `75ecad24…`, coupe-circuit + setup_family) **déployé mais pas encore actif** — l'EA attaché garde l'ancien build en mémoire tant que les graphiques ne sont pas rechargés ; 27 signaux `PENDING_MORE_BARS` se finaliseront à la réouverture (dim 22:00 GMT+1).

---

## 2. Checklist §1 — Infrastructure & Trading Central, ligne par ligne

### §1.1 Session TC / VPN / Proxy

| Point | État vérifié (par moi, pas seulement déclaré) | Action |
|---|---|---|
| VPN/Proxy opérationnel sur VPS ? | **NON.** `ss`/`ps` : aucun tunnel SSH persistant, pas de tailscale/wireguard/socks. Seul listener : noVNC 6080 (docker-proxy). | Voir §11 (options). |
| Renouvellement auto (tc_login + Playwright /6h) ? | **NON actif.** Cron TC **commenté** dans `/etc/cron.d/mt5-ai` depuis le 29/06 (« session expirée ; refresh fiable via local »). Test manuel du 05/07 : `TC_SIGNALS_RC=2` (échec propre, alertable — avant il retournait 0 à tort). | Ne pas réactiver sans proxy/session stable. |
| Tunnel SSH actif ? BrightData ? | Pas de tunnel permanent ; pas de credentials proxy dans le projet. **Nouveau** : `tc_login.py`/`tc_signals.py`/`tc_fetch_pw.py`/`tc_signals.sh` acceptent `TC_PROXY_*` → il suffit de fournir un proxy. | Choisir une option §11, remplir `monitor.env`, relancer `tc_login.py`, tester `tc_signals.sh`, réactiver le cron. |
| Chemin fiable actuel | **Fetch local résidentiel** : `TC_HEADLESS=0` + `python tools\tc_fetch_pw.py` (profil `C:\Users\hp\tc_profile`), push atomique SSH vers Common Files. Dernier push : 04/07 07:05. | Planifier via Task Scheduler tant que pas de proxy (§11.1). |

### §1.2 Multi-signaux / stockage / horizons

| Point | État vérifié | Action |
|---|---|---|
| Tous les signaux du jour capturés ? | **NON.** `tc_fetch_pw.py` lit l'état courant du stream `fibi` par paire ; `parse_sse()` écrase les événements de même nom → seul le **dernier** état est gardé (tc_fetch_pw.py:62-69,195). | Le cron horaire d'archivage compense partiellement (photo/heure). Pour l'historique intégral : polling + archive (déjà en place) ou endpoint historique TC (inconnu). |
| Stockage historique Postgres ? | **OUI depuis ce soir** : table `tc_signal_snapshots` (29 colonnes : bias, pivot, entry, targets, S/R, score, confiance, fraîcheur, detail complet + SHA), alimentée à chaque `shadow_audit_refresh` (horaire :07). 24 lignes au moment de l'audit. Second historique : `TC_VIEWS.jsonl`. ⚠️ Piège : `freshness` archivé = valeur écrite dans le fichier au moment du fetch, PAS recalculée à l'archivage (l'EA, lui, est protégé par l'âge fichier `AIStaleMaxHours=6` + garde 36 h de publication). | Recalculer la fraîcheur à l'archivage (1 ligne de code) pour des analyses propres. |
| Horizons Intraday / ST / MT distincts ? | **PARTIEL.** Le parseur lit `journey`, `intraday`, `shortTerm` mais les **fusionne en cascade** (premier non-vide gagne, tc_fetch_pw.py:114-136). `mediumTerm` n'existe nulle part dans le code. Un seul champ `horizon` est écrit. | Si TC publie des plans distincts exploitables : écrire `TC_INTRADAY/TC_ST/TC_MT` séparés, puis mapper horizon→stratégie (Intraday→scalp, ST→trend). À faire APRÈS stabilisation. |
| OMNI les utilise différemment ? | **NON.** OMNI lit bias + niveaux + score, pas de routage par horizon. | Idem ci-dessus. |

### §1.3 Paires suivies

| Point | État vérifié | Action |
|---|---|---|
| Liste actuelle | **8 paires en dur** (surchargeable par `TC_PAIRS` JSON) : XAU, EUR, JPY, GBP, CHF, AUD, CAD, NZD. Le shadow tourne sur 10 symboles (+ BTCUSDm, XAGUSDm) → ces 2 loggent `TC_MISSING` proprement, sans amplification. | Couvre le portefeuille actuel. Ironie mesurée : BTC (sans TC !) est la meilleure paire de la semaine. |
| Découverte dynamique (`technical_views_coverage.mason`) | **NON implémentée** (le composant n'apparaît que dans les .har). | Faisable : 1 appel coverage → filtre (ex. `score_action ≥ GOOD`) → génération TC_PAIRS. À faire après l'historisation, sinon on multiplie du bruit non mesuré. |
| Filtre avant écriture ? | Partiel via scoring v2 (WATCH_ONLY/STALE → bias 0). Philosophie retenue : archiver même les faibles, mesurer leur valeur — ne pas pré-filtrer à l'aveugle. | OK tel quel. |

### §1.4 Commentaires & probabilités TC

| Point | État vérifié | Action |
|---|---|---|
| Commentaires capturés ? | **PARTIEL** : seul `title` (~80 car.) est extrait. Les commentaires longs (« bullish downside aim… ») ne sont pas conservés. | Étendre le parseur pour archiver le texte complet dans `tc_signal_snapshots.detail` (déjà prévu), puis seulement tester les mots-clés. |
| Mots-clés (caution/choppy) → `mult_tc_quality` ? | **NON.** Aucune analyse du texte libre ; seul l'enum `assessment` (attractive/unfavorable…) pèse dans le score. | N'ajouter `mult_tc_quality` qu'après mesure shadow (règle « instrumentation d'abord »). |
| Niveaux de probabilité TC natifs ? | **NON trouvés dans les payloads exploités.** Le système ne les invente pas : `score_confidence` (0-100) est dérivé de RR/assessment/cohérence des niveaux (tc_scoring.py:117-252). | Si un 2ᵉ HAR/payload montre un champ probabilité natif, l'ajouter au parseur ; sinon garder la confiance interne. |
| Scoring actuel | `rules_v2` : fraîcheur (>36 h → 0), direction, assessment (+0.45/−0.30), RR (paliers), cohérence pivot/entrée/cible (±0.12), → STRONG ±0.95 / GOOD ±0.75 / WEAK ±0.50 / WATCH_ONLY 0. Option `TC_AI_SCORING=1` (DeepSeek re-score, blend 0.65/0.35, ne peut jamais inverser une direction — seulement neutraliser) : **désactivée par défaut**. | Bon design. La valeur du scoring se juge maintenant dans `v_shadow_kpi_by_tc_alignment`. |

---

## 3. Checklist §2 — IA vs régime : les pièges sont évités

| Point | État vérifié |
|---|---|
| IA = poids, pas verdict binaire | **OUI.** `ai_pairs.sh` écrit un multiplicateur **[0.3, 1.3]** par paire (clamp code, plafonné à 1.0 si TC/news/FRED douteux) ; `ai_regime.sh` un multiplicateur global **[0.3, 1.0]** (défaut prudent 0.7). L'avis ACCEPTE/REFUSE/ATTENDRE du monitor est **observationnel** (classement scientifique, pas exécution). |
| Indicateurs non redondants | **OUI.** ATR, EMA50, ADX, RSI, Bollinger (mean-rev), Donchian (trend), swings. Pas de MACD/Stoch empilés, pas de lib externe. |
| tradingview-mcp pour indicateurs | **Non ajouté** — résisté, correct. |
| Détection de régime | **DÉJÀ FAIT.** `RegimeName()` journalise TENDANCE / MEAN-REVERSION / RANGE / VOLATILITE ; le mode AUTO route déjà la stratégie par régime. La semaine 1 fournit la 1ʳᵉ mesure par régime (VOLATILITE = PF 0.38 → candidat n°1 à restreindre). |
| TC pour le sizing/niveaux | **PARTIEL (shadow only)** : `ApplyTCShadowPlan()` remplace SL/TP théoriques par pivot/cible TC si bias fort (≥0.70), frais, à ≤1.2 ATR — jamais sur les ordres réels. C'est le bon ordre : mesurer d'abord. |
| Fondamentaux (finance-query) | Non ajouté ; FRED (VIX, spread crédit HY) déjà dans `ai_regime.sh`/`macro_live`. Suffisant pour l'instant. |
| Passer par MCP | Non nécessaire : fichiers-ponts + Postgres suffisent au shadow. À revoir pour le dashboard, pas pour le moteur. |

---

## 4. Checklist §4/§5 — Le verdict de la semaine (chiffres contre-vérifiés)

### Questions 1-12

| # | Question | Réponse mesurée |
|---|---|---|
| 1 | 7 jours sans crash ? | **Partiel.** Redémarrage des conteneurs le 03/07 09:37 (docker-compose, pas un crash EA) ; 0 restart depuis ; crons tous actifs ; aucune erreur critique dans les logs. |
| 2 | Whiplash ? | **ÉCHEC : 21.9 %** (68/310 inversions <3 bougies H1) vs seuil 10 %. Aucun filtre anti-whiplash dans l'EA à ce jour (vérifié code). |
| 3 | Fichiers externes lus ? | **Partiel.** Sur OBS_SIGNAL : AI_OK 86 %, NEWS_OK 92 %, MACRO_OK 93 %, mais **TC_OK 27.7 %** (53 % TC_STALE, 19 % TC_MISSING = BTC/XAG). Beaucoup de statuts `PENDING` en début de semaine (bug de journalisation corrigé le 29/06). |
| 4 | Calculs de risque ? | **OK parfait.** `risk_final` max 2.00 % pour cap 8 % ; **0 dépassement** sur 310 ; `strict_cap=Y` 32× (l'all-green a bien refusé des amplifications) ; risk_raw/def/final journalisés partout. |
| 5 | DD théorique < 25 % ? | **ÉCHEC (en séquence brute)** : courbe d'équité des 283 signaux résolus → **max DD 41.2 points de %** (somme des R × risque). Chiffre pessimiste-réaliste : séquence brute sans gestion de chevauchement, mais c'est la mesure honnête disponible. |
| 6 | PF théorique ? | **ÉCHEC : PF_R 0.8004** (gains +136.0R / pertes −169.9R, net **−33.9R**, espérance −0.1198R/signal). Par horizon : 6h le « moins mauvais » (0.941). |
| 7 | Signaux bloqués ? | 848 NO_SIGNAL, 310 OBS_SIGNAL, 14 BLOCK_POSITION_OPEN, 4 OBS_LOT_OR_MARGIN. Aucun signal sans trace. |
| 8 | Meilleure session ? | **London (+2.5R, PF 1.06)** et Asia/Sydney-Tokyo (+1.3R, 1.03). **Pire : Overlap London/NY (−22.8R, PF 0.47)** puis NY (−9.4R). L'intuition « overlap = meilleur » est contredite par la mesure. |
| 9 | SL/TP touchés ? | **TP 86 / SL 168** / EXPIRED 29 / PENDING 27. Ratio TP:SL ≈ 1:2 — cœur du problème. |
| 10 | Perf sans TC ? | Brut : TC_MISSING PF 1.13 > TC_OK 0.76 (!). Mais la lecture correcte est l'**alignement** : TC_ALIGNED **PF 1.56 (+7.4R, n=30)**, TC_CONTRA **PF 0.33 (−12.4R, n=23)**, TC_NEUTRAL 0.79. TC n'est ni bon ni mauvais « en statut » : il est bon **aligné**, toxique **ignoré quand il contredit**. |
| 11 | Perf par stratégie ? | **Non mesurable rétroactivement** (UNKNOWN_LEGACY) — l'EA n'écrivait pas encore `setup_family`. Corrigé dans le build du 05/07 : mesurable dès le prochain rechargement. Proxy disponible : par régime (MEAN-REV 1.81 / TENDANCE 0.86 / VOLATILITE 0.38). |
| 12 | Paires qui tirent ? | **Positives : BTC +8.9R (1.63), XAU +6.8R (1.56), JPY +0.9R (1.05).** Négatives : CHF −11.4R (0.49), CAD −10.8R (0.48), GBP −9.0R (0.52), EUR −8.6R (0.52). Filtre simple mesuré : garder BTC/XAU/JPY → PF 1.37 (n=91). |

### Seuils de passage §5.1 → verdict

| Critère | Seuil | Mesuré | Verdict |
|---|---|---|---|
| Stabilité | 0 crash | 0 restart depuis 03/07, semaine complète non prouvée | ~ Partiel |
| Données | TC_OK & AI_OK > 80 % | AI 86 % ✔ / **TC 27.7 % ✘** | ✘ |
| Risque | ≤ 8 % partout | max 2.00 %, 0 dépassement | ✔ |
| Drawdown | < 20 % | **41.2 pts** | ✘ |
| Performance | PF > 1.0 | **0.80** | ✘ |
| Cohérence | whiplash < 10 % | **21.9 %** | ✘ |

**→ PAS de micro-exécution démo maintenant.** (Verdict identique chez Codex, chez moi, et dans tes propres seuils.) Les actions correctrices de ton §5.2 correspondent exactement aux mesures : anti-whiplash à créer, TC à fiabiliser (fait en partie ce soir), DD/PF à retraiter par filtrage de contextes, la « pire stratégie » sera identifiable dès que `setup_family` produira.

### Le diagnostic RR (la vraie explication du PF 0.80)

Winrate observé **38.16 %** → RR requis **1.62**. RR planifié moyen : **1.483** (RiskReward=1.5 dans le set). **Le moteur est structurellement 0.14R sous son point d'équilibre** — pas un gouffre, un défaut de géométrie. Trois leviers mesurés, dans l'ordre d'impact :
1. **Couper les contextes toxiques** (TC_CONTRA exige RR 4.75 à son winrate de 17 % — injouable → bloquer/réduire ; VOLATILITE exige 2.06 ; Overlap 2.24).
2. **Exploiter le MFE** : à 6h le MFE moyen (0.82R) dépasse le MAE (0.78R) — des TP mieux placés (ou niveaux TC frais quand cohérents) captureraient plus de l'excursion favorable.
3. Ne PAS passer tout le monde à RR 3 aveuglément (ça écraserait le winrate) — règle déjà actée dans PATCH_PLAN.

---

## 5. Mémo — tes 7 points ouverts

| Point | Statut 05/07 |
|---|---|
| VPN/Proxy auto TC sur VPS | Pas actif ; **scripts prêts** (`TC_PROXY_*`) ; options en §11. |
| Historique multi-signaux TC en Postgres | **FAIT ce soir** (`tc_signal_snapshots`, horaire) — capture l'état courant/heure, pas chaque publication intrajournalière. |
| Étendue TC (paires dynamiques) | Non fait (liste 8 en dur, surchargeable env). Après historisation. |
| Commentaires TC (caution/choppy) | Non exploités (seul `title` capturé). Après archivage texte complet. |
| Probabilités TC dans TCconf | Champ natif non présent dans les payloads → confiance interne (0-100) utilisée, sans inventer. |
| tradingview-mcp (sentiment/divergences/figures) | Non ajouté — à mesurer plus tard en fichiers-ponts shadow (`AI_SENTIMENT_*`), jamais en signal direct. |
| finance-query (écarts prévision/réalisation) | Non ajouté — FRED couvre déjà VIX/crédit ; à considérer en phase 3. |

---

## 6. Document SMC/ICT — audit d'intégrabilité (état réel du code vs le plan)

### 6.1 Ce qu'OMNI a DÉJÀ (vérifié dans `src/EA_OMNI.mq5`)

| Brique SMC | Présent ? | Preuve |
|---|---|---|
| CHoCH / BOS | **OUI** — c'est la stratégie n°0 (swings confirmés + cassure ; `BOS_BufferATR`) | Strategy=0, Swing_Left/Right_Bars |
| Swings (liquidité brute) | **OUI** (détection de swings utilisée par CHoCH) | code swings |
| **Order Block** | **OUI** — `RequireOBContext` + `OB_ScanBars=6` (hérité de la recherche CHoCH-OB) ; `false` dans le set VPS, `true` dans SAFE_DEMO | EA_OMNI.mq5:85-86 |
| Sessions (base AMD) | **OUI** — Sydney/Tokyo/London/NY GMT+1, `session_style`, `pair_fit` journalisés | inputs l.128-141 |
| Régime | **OUI** — TENDANCE/RANGE/VOLATILITE/MEAN-REV | RegimeName() |
| Niveaux externes (pivots/S/R/cibles) | **OUI via TC** (shadow plan) | ApplyTCShadowPlan() |
| FVG | **NON** (aucune occurrence) | grep négatif |
| OTE / golden zone 61.8-78.6 | **NON** | grep négatif |
| Mitigation (compteur de retouches) | **NON** | grep négatif |
| Phase AMD explicite | **NON** (sessions journalisées mais pas classées accumulation/manipulation/distribution) | grep négatif |
| Filtre distance-liquidité (1 ATR d'un swing) | **NON** | grep négatif |
| UseSMC / SMCEntryMode / etc. | **NON** — aucun des 10 paramètres proposés n'existe encore | grep négatif |

### 6.2 Mon avis d'ancrage sur ce plan — favorable, avec 3 corrections

**Favorable parce que** : contrairement au filtrage IA/news (mesuré nul, AUC ≈ 0.50), les ingrédients SMC ont déjà des **preuves partielles dans CE projet** : CHoCH H4 est ton edge validé costé+OOS ; l'**Order Block concentre l'edge CHoCH** (mesuré : EURUSD/EURJPY/XAU) ; le **filtre sweep/liquidité** est ce qui a rendu AlphaGo rentable sur l'or. Le document SMC propose d'étendre une famille qui a déjà marché ici — pas d'ajouter une boîte noire.

**Correction n°1 — pas de fichiers-ponts Python pour ça.** Le plan propose `AI_FVG_<PAIR>.txt` etc. écrits par des scripts Python. C'est la bonne architecture pour des données **externes** (TC, news, macro), mais FVG/OB/OTE/liquidité se calculent depuis **les mêmes bougies que l'EA voit déjà**. Les calculer en MQL5 dans `ComputeContext()` = zéro problème de fraîcheur, zéro dépendance cron, testable dans le Strategy Tester. Les scripts Python gardent un rôle : **validation croisée** (vérifier que la détection MQL5 = la détection Python/indicateurs achetés).

**Correction n°2 — backtester AVANT/EN PLUS du shadow.** La règle « ne plus se fier aux backtests » vaut pour TC/IA/news (pas de flux historique). FVG/OB/OTE/AMD sont de la **pure price action** → 5 ans de backtest costé possible avec la chaîne existante (`run_suite.ps1`). 2 semaines de shadow ≈ 300 signaux ; 5 ans de backtest ≈ des milliers. Faire les deux : le backtest pour la puissance statistique, le shadow pour l'honnêteté du live.

**Correction n°3 — instrumentation avant modulation.** Ne pas brancher d'un coup les 10 paramètres `.set` proposés. Phase 1 : tout calculer et **journaliser seulement** (`fvg_near=`, `ob_near=`, `ote_zone=`, `liq_dist_atr=`, `amd_phase=` dans le Context) — coût nul, comme l'OB avait été mesuré via flags. Phase 2 : les vues `v_shadow_kpi_by_*` diront lesquels séparent vraiment les bons signaux des mauvais. Phase 3 : seulement alors, `mult_smc`/blocages. C'est exactement le principe « instrumentation sans abandon » déjà acté le 05/07.

### 6.3 Plan SMC concret (proposition, à valider par toi)

1. **EA** : ajouter au Context 5 flags calculés en MQL5 : FVG 3-bougies (haut/bas/âge/mitigé), OB (dernière bougie opposée avant impulsion > k×ATR), OTE (retracement 61.8-78.6 du dernier swing), distance au swing le plus proche en ATR, phase AMD dérivée (session × range/expansion). ~150 lignes, zéro changement de comportement.
2. **Base** : étendre `v_shadow_resolved` pour extraire ces flags (regex, comme les autres) → les vues by_* fonctionnent immédiatement.
3. **Backtest** : relancer la suite 2021-2026 sur les 10 paires avec flags journalisés → mesurer PF avec/sans chaque condition SMC.
4. **Décision par les chiffres** : n'activer en modulation (`SMCLiquidityFilter`, `mult_smc`…) que ce qui a survécu aux deux mesures.
5. Tes critères de validation (whiplash −30 %, PF SMC > non-SMC, DD < 15 %) sont bons ; ajouter : n ≥ 100 signaux par condition avant conclusion.
6. Les indicateurs achetés (Smart FVG, SMC Analytics…) : garder en contrôle visuel uniquement — le projet a déjà mesuré que iCustom à sous-indicateurs est inutilisable en tester. Les 2 articles MQL5 (22526, 20414) sont de bonnes références d'implémentation FVG/OB natifs.

---

## 7. Les maths — corrections vérifiées indépendamment

### 7.1 Pertes consécutives : ton Tableau 1 était `q^k`, pas « sur 100 trades »

J'ai recalculé par programmation dynamique exacte (et `tools/loss_streak_prob.py` de Codex donne **exactement les mêmes valeurs** — vérifié) :

| Série ≥ k | WR 30 % | WR 40 % | WR 50 % | WR 60 % | WR 70 % |
|---:|---:|---:|---:|---:|---:|
| 4 | 100 % | 99.9 % | 97.3 % | 80.1 % | 43.3 % |
| **5** | **99.9 %** | **97.6 %** | **81.0 %** | **45.9 %** | **15.3 %** |
| 6 | 99.0 % | 87.3 % | 54.6 % | 21.3 % | 4.8 % |
| 8 | 85.8 % | 49.0 % | 17.0 % | 3.6 % | 0.4 % |
| 10 | 58.0 % | 20.5 % | 4.4 % | 0.6 % | 0.04 % |

Ton tableau (ex. 3.13 % pour 5 pertes à WR 50 %) répond à une autre question : « quelle est la proba que les 5 **prochains** trades perdent tous » (0.5⁵). Les deux sont utiles : `q^k` pour doser la réaction immédiate, la cumulative pour dimensionner `RiskPercentBase`/`MaxConsecutiveLosses`/`MaxDrawdownPercent`. Ton Tableau 2 était déjà (approximativement) la cumulative — colonne 1 ≈ WR 50 %, colonne 2 ≈ WR 30-35 %.

**Conséquence codée le 05/07** : `UseConsecutiveLossStop` + `MaxConsecutiveLosses` (4 SAFE / 5 ailleurs) + `LossStreakPauseHours=24` + `BLOCK_LOSS_STREAK` journalisé, et `StreakMult()` aligné sur la même mesure (profit net swap+commission inclus). Cohérent avec les maths : à WR ~40-50 %, 5 pertes de suite arrivent presque sûrement sur 100 trades → réduction progressive puis pause, pas panique.

### 7.2 Matrice RR × WR : E = WR·RR − (1−WR)

| RR | WR 30 % | WR 40 % | WR 50 % | WR 60 % |
|---|---|---|---|---|
| 1:1 | −0.40 | −0.20 | 0.00 (BE) | +0.20 |
| 1:2 | −0.10 | **+0.20 (PROFIT — la case « BREAK EVEN » du cheatsheet était fausse)** | +0.50 | +0.80 |
| 1:3 | +0.20 | +0.60 | +1.00 | +1.40 |

Seuils exacts : WR_min = 1/(1+RR) ; RR_min = (1−WR)/WR. Avec coûts (~0.05-0.1R chez Exness) tout se décale : 50 %/1:1 devient perdant net. La formule de ta section 5 (« 1/(1−WR) ») était fausse ; celle de ta section 7 était la bonne. **Le tout est maintenant mesuré en continu** dans `v_shadow_rr_expectancy` (RR planifié vs RR requis par contexte) — c'est devenu un instrument, plus un poster.

---

## 8. Écarts et risques trouvés par MOI (au-delà de PATCH_PLAN)

1. **`sets/EA_OMNI_AUTO.set` (local + staging VPS `/opt/mt5-monitor/sets/`) est armé** : `DiagnosticOnly=false`, base 3 %/max 20 %, RR 3, 10 trades/j. Les presets **dans le conteneur** sont bien shadow (vérifié : `DiagnosticOnly=true` partout, `AllowDemoOnly=true`). Piège : un copier-coller du staging vers Presets + attache = ordres démo immédiats. → Recommandé : renommer ce set `EA_OMNI_AUTO_EXEC_DEMO.set` ou le passer `DiagnosticOnly=true`.
2. **`NewsMultiplier()` non-Safe encore vivant** dans `ManageOpenPositions` (EA l.235) : la gestion intra-trade lit les news **sans stale-guard** (le sizing d'entrée utilise bien la version Safe). Incohérence mineure à unifier.
3. **En-tête de l'EA** : toujours titré « EA_CHOCH_H4.mq5, version 1.00 » (l.2/20) — cosmétique mais trompeur pour un audit externe.
4. **~90 lignes de code mort** restantes (6 fonctions `Legacy*Unused` + `TCBias()`/`TCConfMultiplier()` orphelines). Sans danger (wrappers redirigés), mais à purger un jour.
5. **`tc_signal_snapshots.freshness` figé au moment du fetch** (pas recalculé à l'archivage) — voir §2. L'EA est protégé, l'analyse SQL peut être trompée.
6. **`monitor.env` référence toujours `metatrader-5-8haa`** (conteneur mort) dans `JOURNALS` + volume orphelin — skip propre, mais à nettoyer.
7. **Sécurité (nouveau)** : le mot de passe du démo 436237293 est en clair dans `C:\Users\hp\.claude.json` (config MCP metatrader-demo) **et ses 5 backups**. S'ajoute aux HAR et à `exness_cookies.txt` absent du `.gitignore` (déjà connus). `_mt5_api_test.py` imprime `account_info()` en clair si lancé connecté.
8. **Le nouveau `.ex5` n'est pas actif** tant que les graphiques ne sont pas rechargés — les prochains signaux resteraient `UNKNOWN_LEGACY` et sans coupe-circuit si on oublie le rechargement à la réouverture.
9. 27 signaux `PENDING_MORE_BARS` : le cron horaire les finalisera automatiquement à la réouverture (dim 22h) — vérifier lundi que le compte tombe à 0.

---

## 9. Lecture d'ancrage honnête (obligation de charte)

- **Le seul edge prouvé du projet reste le Portefeuille B brut** (CHoCH H4 EURUSD-OB + USDJPY + XAU sweep : PF 1.16, DD 18.3 %, 5 ans costé+OOS). Il n'a pas avancé cette semaine — il n'a pas régressé non plus.
- **OMNI, mesuré pour la première fois en conditions réelles, est perdant tel quel (PF 0.80).** Ce n'est ni une surprise ni un échec du travail : c'est la première mesure honnête d'un système qui n'avait jamais été mesuré. La valeur créée cette semaine n'est pas le PF, c'est **l'instrument de mesure** (résolution auto + 18 vues + RR framework) — ce qui manquait précisément au méga-EA pour sortir du domaine de la croyance.
- Les « contextes positifs » (BTC/XAU/JPY, TC_ALIGNED, MeanRev, London) sont des **hypothèses à confirmer**, pas des edges : une semaine = petit échantillon, et sélectionner après coup les meilleures cases d'un tableau garantit de l'optimisme (biais de sélection). Le test honnête : re-mesurer ces mêmes cases sur les semaines 2-3 **définies à l'avance**.
- Cohérence avec la recherche passée : TC_ALIGNED>0 / TC_CONTRA<0 ressemble aux confluences qui avaient marché (OB, sweep) — un filtre de **structure**, pas une prédiction IA. Et l'avis DeepSeek « ACCEPTE » positif (n=27) est le premier signal non-nul d'une brique IA dans ce projet — à surveiller, pas à croire (n trop petit, et souvenir : AUC 0.50 sur 2208 signaux en backtest).

---

## 10. Prochaines étapes recommandées (rien lancé sans ton feu vert)

**Avant la réouverture (dimanche 22h GMT+1)** — 30 min :
1. Rafraîchir TC localement (`TC_HEADLESS=0` + `tc_fetch_pw.py`).
2. **Recharger l'EA sur les graphiques** (active le build 75ecad24 : setup_family + coupe-circuit).
3. Lundi matin : vérifier PENDING→0 et que `setup_family` apparaît dans les nouveaux contextes.

**Semaine 2 (mesure, zéro changement de comportement)** :
4. Laisser tourner le shadow tel quel (mêmes 10 paires) pour tester la stabilité des contextes positifs/négatifs sur un 2ᵉ échantillon indépendant.
5. Ajouter les 5 flags SMC au Context (mesure pure, §6.3) + fix mineur freshness-à-l'archivage.
6. Décider du chemin proxy TC (§11) et l'installer.

**Semaine 3 (premiers filtres, en shadow)** :
7. Implémenter anti-whiplash + traitement TC_CONTRA (réduction/blocage gradué) + restriction VOLATILITE — journalisés en `BLOCK_*`, mesurés par les vues avant toute exécution.

**En parallèle, décision stratégique toujours ouverte** : le Portefeuille B brut peut être forward-testé en démo avec le MÊME outillage de mesure (shadow_outcomes s'applique à n'importe quel EA qui journalise OBS_SIGNAL). Faire tourner B et OMNI côte à côte réglerait le débat par les chiffres.

---

## 11. Proxy / VPN résidentiel sur le VPS — ta question de fin

**Le problème** : Cloudflare bloque l'IP datacenter du VPS (187.127.235.148) → la session TC ne peut pas se renouveler depuis le VPS. **Les scripts sont déjà prêts** (`TC_PROXY_SERVER`, `TC_PROXY_USERNAME`, `TC_PROXY_PASSWORD`, `TC_PROXY_BYPASS` dans tc_login/tc_fetch/tc_signals depuis le 05/07) — il ne manque que le proxy lui-même. Options, de la plus simple à la plus chère :

### Option A — Officialiser le fetch local planifié (0 €, 15 min)
Tâche planifiée Windows toutes les 4-6 h (heures de marché) : `TC_HEADLESS=1 python tools\tc_fetch_pw.py` (fallback visible si échec). Limite : PC allumé. C'est ce qui tourne déjà de facto — le formaliser supprime l'oubli humain. **Recommandé immédiatement, quoi qu'on choisisse ensuite.**

### Option B — Tailscale exit-node maison (0 €, ~1 h) ← **mon choix recommandé**
Un appareil qui reste allumé chez toi (box Android, Raspberry Pi, vieux PC, ton routeur s'il le permet) rejoint un tailnet gratuit et s'annonce **exit node** (`tailscale up --advertise-exit-node`). Le VPS (ou seulement le conteneur `tc-scraper`) route son trafic TC par cet appareil → **ta vraie IP résidentielle**, chiffré WireGuard, zéro port ouvert, zéro abonnement. Ensuite : relancer `tc_login.py` dans tc-scraper via noVNC une fois, et réactiver le cron TC. Variante équivalente : WireGuard pur si ton routeur/NAS sait le faire (plus manuel).
- Avantage : IP stable de TON FAI → cohérente avec tes logins Exness habituels (moins de défis Cloudflare/2FA).
- Limite : dépend d'un appareil maison allumé (une box TV Android à 3 W suffit).

### Option C — Proxy résidentiel/ISP commercial (~2-8 €/mois, 30 min)
Fournisseurs : IPRoyal (ISP statique ~2-5 €/mois/IP), Decodo (ex-Smartproxy), Bright Data, Oxylabs (plus chers, orientés entreprise). **Prendre une IP ISP/résidentielle STATIQUE (« sticky »)**, pas un pool rotatif : Cloudflare et le JWT TC (24 h) tolèrent mal les changements d'IP en cours de session. Remplir `TC_PROXY_*` dans `monitor.env`, relancer `tc_login.py` (noVNC), tester `tc_signals.sh` (doit rendre RC=0), réactiver la ligne cron. C'est l'option « ça tourne même si tout est éteint chez moi ».
- À savoir : contourner un blocage IP via proxy est une zone grise vis-à-vis des CGU Exness/TC — usage personnel de TES données de TON compte, risque faible, mais je le dis.

### Option D — Reverse SSH depuis le PC maison (0 €, fragile)
Le PC maison lance un petit proxy local (3proxy/tinyproxy) et le publie vers le VPS par tunnel inversé (`ssh -R 3128:127.0.0.1:3128 vps-mt5` sous autossh). Fonctionne, mais tout ce que fait B en moins robuste. À ne choisir que si Tailscale est impossible.

### À éviter
- **VPN commerciaux classiques** (NordVPN etc.) : leurs IPs sont des datacenters connus → re-bloqués par Cloudflare. Inutile pour ce cas.
- Proxys gratuits : instables, parfois malveillants, et grillent la session.

**Séquence conseillée** : A tout de suite → B cette semaine si tu as un appareil maison → C si tu veux l'autonomie totale sans matériel chez toi. Dans tous les cas, garder le mécanisme actuel (fichiers TC neutralisés si vieux) : le proxy améliore la fraîcheur, il ne devient jamais un point de confiance aveugle.

---

*Rapport généré dans le cadre de l'audit demandé — aucune modification du moteur, des sets déployés, ni du VPS n'a été effectuée. Mémoires mises à jour : `shadow-s1-verdict`, `loss-streak-math`, `vps-live-state`, `codex-built-omni`, `secrets-to-rotate`.*
