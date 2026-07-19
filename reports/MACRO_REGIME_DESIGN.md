# MACRO_REGIME_DESIGN — Détecteur de régime MACRO + Multi-TF + AlphaGo

> Date : 2026-06-24. Statut : **R&D à FALSIFIER, probablement difficile.** Spec/protocole uniquement — aucune
> exécution VPS (l'orchestrateur déploie après revue). Ancrage honnête imposé par la charte : on dit l'espérance
> mesurée, on ne vend pas de rêve.

## 0. Pourquoi cette piste (et son risque a priori)

**Fait mesuré** (cf. memory `ai-news-architecture`, `tools/crisis_reval.py`, `tools/regime_sizer.py`) :
- L'edge CHoCH USDJPY est **régime-favorable** : PF 1.18 sur 2021-25 (yen faible clément) → **0.86 en crise 2007-11**,
  et le biais directionnel BUY **s'inverse** en yen-fort.
- **Toutes les détections de régime par PRIX ont échoué** : vol-percentile relatif (se normalise en crise prolongée
  → ne voit pas la crise → a fait PIRE, −80% vs −64%), EMA200/SMA300 (whipsaw en marché choppy de crise).
- Ce qui **marche** = le **garde-équité** (réduit le lot quand le DD courant dépasse 8%/16% → 0.5%/0.25%) : il
  HALVE le DD de crise sans prédire le régime — il *réagit*. C'est le socle déjà acquis.

**L'hypothèse neuve de ce document** : la détection par prix échoue parce que le prix de l'instrument *est* le
signal bruité qu'on essaie de filtrer (circularité). Une variable **MACRO exogène** (différentiel de taux, risk
sentiment, force du dollar) pourrait classer le régime *avant* que le prix ne whipsawe. **À falsifier.**

**Probabilité honnête de succès : faible.** Raisons : (a) on n'a PAS de vraies données macro intraday profondes
sur le VPS (taux = journalier, cf. `backtest-data-depth`) ; (b) un classifieur macro a peu de degrés de liberté
mais beaucoup de paramètres de seuil → multiple-testing ; (c) 2021-2026 = **un seul macro-régime**, donc le seul
vrai test out-of-regime est la crise 2008 via Dukascopy, données estimées (spread custom-symbol). On annonce le
critère de rejet AVANT de tester, exactement comme pour les détecteurs prix.

---

## 1. Données macro réellement accessibles sur le VPS (sans infra lourde)

Inventaire de ce qui est **récupérable maintenant**, par ordre de fiabilité. Tout passe par le venv du conteneur
`mt5-backtest-mt5-1` (`/config/mlenv`) où `dukascopy-python` est déjà installé. Aucune nouvelle dépendance lourde,
aucune clé d'API payante.

### 1a. DXY SYNTHÉTIQUE — calculable depuis les majeures déjà en main ✅ (meilleure piste)
Le vrai DXY est une moyenne géométrique pondérée de 6 devises. On peut le **reconstruire en intraday H4** à partir
des paires Dukascopy qu'on télécharge déjà (`crisis_reval.py` tire EURUSD/USDJPY/GBPUSD/USDCHF/AUDUSD/USDCAD).
Formule officielle ICE :

```
DXY = 50.14348112 × EURUSD^-0.576 × USDJPY^+0.136 × GBPUSD^-0.119
                  × USDCAD^+0.091 × USDSEK^+0.042 × USDCHF^+0.036
```

- **SEK manquant** (poids 4.2% seulement) → soit l'ignorer (DXY-proxy 6→5 devises, biais < 1%), soit substituer
  USDNOK/USDSEK Dukascopy (`INSTRUMENT_FX_*`) si dispo. Recommandation : version 5-devises d'abord, la SEK est
  négligeable pour un signal de *régime* (on veut la direction/pente, pas la valeur exacte).
- **Données disponibles 2003+** via dukascopy-python → couvre crise 2008 ET 2021-26. C'est le point décisif : c'est
  la SEULE variable macro pour laquelle on a de l'intraday H4 profond et hors-régime.
- Coût nul : on télécharge ces paires de toute façon pour `crisis_reval.py`.

### 1b. Différentiel de taux US−JP (proxy) ⚠️ journalier seulement
Les vrais taux directeurs / yields ne sont disponibles qu'en **journalier** sur les APIs gratuites
(Frankfurter/FCS/etc. — déjà **REJETÉES** dans `backtest-data-depth` pour le H4). Conséquence honnête :
- On NE peut PAS avoir un différentiel de taux intraday H4 fiable et profond sans source payante.
- **Proxy acceptable** : le différentiel de taux se *manifeste dans le prix*. La pente long-terme de USDJPY (et de
  DXY synthétique) EST l'empreinte du différentiel de portage. Donc « différentiel de taux » et « tendance macro
  du dollar/yen » sont **colinéaires** → ajouter un yield journalier rééchantillonné en H4 (forward-fill) apporte
  peu et risque de réintroduire le cas « daily fallback » cassé. **Décision : ne PAS l'utiliser en V1**, garder le
  DXY synthétique comme proxy unique du différentiel. À documenter comme limite, pas comme oubli.
- Si on veut quand même tester : FRED (DGS2, DGS10, série JP) en CSV journalier, forward-fill, et l'utiliser
  UNIQUEMENT comme feature lente (régime sur fenêtre ≥ semaine), jamais comme trigger intraday.

### 1c. VIX / risk sentiment ⚠️ partiel
- VIX via yfinance (`^VIX`) = **journalier** (close), profond (1990+). Utile comme feature de régime LENT
  (risk-on/risk-off à l'échelle du jour), inutile en H4 fin. yfinance n'est PAS garanti installé dans le venv →
  à ajouter explicitement (léger, acceptable) OU substituer.
- **Proxy VIX intraday sans dépendance** : la volatilité réalisée du DXY synthétique et des cross-yen (ATR H4
  normalisé) est un proxy de stress. Mais ATTENTION — c'est exactement la « vol réalisée » qui a déjà ÉCHOUÉ
  (`regime_sizer.py` : le percentile se normalise en crise). Donc un proxy-VIX construit sur l'ATR retombe dans
  le piège connu. **Le VIX externe (journalier) a une valeur SI et seulement si** il capte le stress autrement que
  par la vol réalisée locale (il intègre les options equities US, exogène au FX). C'est le seul argument pour
  l'embarquer.
- **Décision V1** : tester le DXY synthétique SEUL d'abord (1a). N'ajouter VIX journalier (1c) que si 1a est
  prometteur, pour ne pas multiplier les degrés de liberté avant d'avoir un signal.

### Récapitulatif données
| Source | Granularité | Profondeur (couvre crise 2008 ?) | Sur VPS sans infra ? | Rôle V1 |
|---|---|---|---|---|
| DXY synthétique (majeures Dukascopy) | **H4** | **Oui (2003+)** | **Oui** (dukascopy déjà là) | **Variable macro principale** |
| Diff. taux US-JP (FRED/API) | journalier | oui mais daily | oui (CSV) mais cassé en H4 | **exclu V1** (colinéaire au prix) |
| VIX (yfinance ^VIX) | journalier | oui (1990+) | dépendance légère à ajouter | optionnel, phase 2 |
| Vol réalisée locale (ATR) | H4 | oui | oui | **exclu** (déjà échoué) |

---

## 2. Classifieur risk-on / risk-off TRANSPARENT (règle macro causale, PAS un LLM)

Principe charte : **règle causale lisible d'abord**, pas une boîte noire. On veut pouvoir expliquer *pourquoi* le
régime bascule, et que ça résiste au multiple-testing. Pas de LLM, pas de XGBoost en V1 (un classifieur appris sur
2 régimes = surajustement garanti, même mort que les détecteurs prix).

### 2a. Définition du régime macro (3 états, dérivés du DXY synthétique)
On classe chaque barre H4 en `{RISK_OFF_USD_UP, NEUTRAL, RISK_ON_USD_DOWN}` via **deux signaux lents** sur le DXY
synthétique (lents = robustes au whipsaw, contrairement aux détecteurs prix rapides) :

1. **Tendance macro dollar** : pente du DXY synthétique sur fenêtre longue (ex. EMA(DXY, 200 H4) vs EMA(DXY, 50)) →
   dollar fort/faible.
2. **Stress / dispersion** : corrélation glissante entre les majeures. En **risk-off**, le dollar monte contre
   *toutes* les devises simultanément (corrélation des |rendements USD| ↑, dispersion ↓) — signature structurelle
   d'une fuite vers le dollar, DIFFÉRENTE de la simple volatilité. C'est l'hypothèse causale clé : **le risk-off se
   reconnaît à la SYNCHRONISATION des paires, pas à leur volatilité** (et la synchronisation ne se « normalise »
   pas en crise prolongée comme le fait le percentile de vol).

```
dxy_trend  = sign( EMA(DXY,50) − EMA(DXY,200) )          # +1 dollar fort, -1 dollar faible
broad_usd  = moyenne sur 6 paires du signe(rendement pro-USD sur fenêtre W)  # ∈ [-1,+1]
regime = RISK_OFF si (dxy_trend>0 ET broad_usd>+seuil)   # dollar monte contre tout
       = RISK_ON  si (dxy_trend<0 ET broad_usd<−seuil)
       = NEUTRAL  sinon
```

### 2b. Action du régime sur CHoCH (3 modes à départager par le test, pas a priori)
Le régime ne crée pas de signal ; il **module** le CHoCH existant. On teste 3 politiques et on garde celle qui
survit (ou aucune) :
- **NORMAL** : régime favorable (ex. tendance dollar alignée au sens du trade) → CHoCH pris normalement, sizing plein.
- **PAUSE** : régime hostile/transition (NEUTRAL à forte synchronisation = pré-crise) → on ne trade pas (réduit le
  whipsaw de crise sans tenter de prédire la direction).
- **INVERSÉ** : hypothèse forte et risquée — en risk-off, le biais directionnel CHoCH USDJPY s'inverse (mesuré :
  BUY 42% en yen-fort). Tester si « inverser le biais en risk-off » récupère l'edge. **Méfiance maximale** :
  l'inversion est le mode le plus exposé au surajustement (on connaît déjà la réponse sur 2008, donc l'optimiser
  dessus = tricher). L'inversion ne sera retenue que si validée en **walk-forward** sur des sous-périodes de crise
  qu'on n'a pas servi à régler le seuil.

### 2c. Hypothèse FALSIFIABLE explicite
> **H1** : un régime MACRO (DXY synthétique + synchronisation des majeures) classe la crise 2008 strictement mieux
> que les détecteurs PRIX déjà testés (vol-percentile, EMA200), c.-à-d. il réduit le DD de crise SANS détruire le
> rendement clément — et il bat « prendre tout » dans LES DEUX régimes.

> **Condition de REJET (annoncée avant test)** : si le régime macro n'améliore pas le couple (rendement clément,
> DD de crise) au-delà de ce que fait DÉJÀ le garde-équité seul, il est **REJETÉ**. Le garde-équité est le baseline
> à battre — pas « prendre tout ». C'est plus dur, et c'est honnête : on a déjà une brique qui marche.

---

## 3. Protocole de test RIGOUREUX (4 barrières, identique au standard du projet)

Réutilise l'infra existante : `tools/crisis_reval.py` (fetch Dukascopy 2007-2011 + 2021-2025), `tools/chochsim.py`
(proxy CHoCH + issue SL/TP=2ATR + colonne EMA200), `tools/download_dukascopy.py`. On ajoute un module
`tools/macro_regime.py` (à coder) qui : (1) télécharge les 6 majeures Dukascopy, (2) construit le DXY synthétique
et la synchronisation, (3) étiquette le régime par barre, (4) rejoue le proxy CHoCH sous chaque politique
(NORMAL/PAUSE/INVERSÉ) et compare à take-all ET au garde-équité.

### Barrière 1 — Walk-forward, jamais un split unique
Les seuils du régime (`seuil` de `broad_usd`, longueurs d'EMA) sont calés sur un **train**, évalués sur un **test**
disjoint et roulant. Interdit : régler les seuils sur 2008 puis « valider » sur 2008. Découpage :
- Train seuils : 2003-2007 + 2012-2018 (hors des deux périodes de jugement).
- Test clément : 2021-2025. Test crise : 2007-2011. **Les deux doivent passer.**

### Barrière 2 — Tester sur crise 2008 ET calme 2021-26, exiger de battre take-all dans LES DEUX
C'est le test qui a tué tous les détecteurs prix. Critères chiffrés, par paire (USDJPY en priorité, puis EURUSD,
puis breadth) :
- **Crise 2007-2011** : la politique régime doit donner PF ≥ 1.0 (ou DD nettement réduit à rendement comparable) là
  où take-all donne PF 0.86. Mesure via le bloc `simulate()` de `crisis_reval.py` étendu.
- **Clément 2021-2025** : la politique régime ne doit PAS dégrader le PF take-all (1.18) de plus d'un epsilon
  (tolérance ex. −0.03). Un détecteur qui « sauve » la crise en cassant le calme est REJETÉ (c'est ce qu'a fait
  vol-percentile).
- **Sortie attendue** = un tableau type `crisis_reval.py` mais avec colonnes {take-all, garde-équité,
  régime-NORMAL, régime-PAUSE, régime-INVERSÉ} × {crise, clément}.

### Barrière 3 — Permutation test + Bonferroni (anti multiple-testing)
On teste 3 politiques × N seuils × plusieurs paires → risque de faux positif élevé. Réutiliser
`tools/permutation_test.py` (déjà au standard, K≥80, Bonferroni sur le nombre de configs testées). Une politique
n'est « réelle » que si son amélioration survit à la permutation des labels de régime (p < 0.05/Nconfigs). Sans ça,
toute « amélioration » est suspecte — c'est précisément le piège USDCHF (AUC 0.55, p=0.075, JETÉ).

### Barrière 4 — Slippage / coût modélisé + caveat données
- Le proxy Dukascopy = spread custom-symbol estimé, PAS le coût Exness réel. Donc le verdict porte sur **« le
  régime macro change-t-il la DIRECTION/le timing de façon exploitable ? »**, pas sur la rentabilité costée exacte
  (même limite que tout le travail Dukascopy, cf. `crisis_reval.py`).
- Si une politique survit aux barrières 1-3 en proxy, l'étape suivante (hors ce doc) = la coder dans l'EA et la
  rejouer sur données broker Exness costées (run_suite). On NE déploie RIEN en réel sur la seule foi du proxy.
- Modéliser un slippage de transition de régime : basculer de politique en plein mouvement de crise = fills
  dégradés. Appliquer une pénalité (ex. 0.2R par changement de régime) comme on l'a fait pour les news
  (`news_risk_limit.py`), où l'absence de slippage avait produit un mirage à +3670%.

### Verdict pré-engagé
> Si après barrières 1-4 le régime macro ne bat PAS le garde-équité seul dans les deux régimes → **REJET**, on
> documente l'échec (comme vol-percentile/EMA200/SMA300) et on s'en tient au garde-équité. C'est l'issue la plus
> probable. Le succès se définit étroitement : *réduire le DD de crise davantage que le garde-équité, sans rendre
> le calme moins bon* — pas « un nouveau super-edge ».

---

## 4. Multi-TF confluence (H4 + H1 + D1) — protocole, et AlphaGo multi-TF

### 4a. Idée et mécanisme
Réduire les faux signaux CHoCH H4 en exigeant un **alignement multi-échelle** : ne prendre le CHoCH H4 que si la
tendance D1 le confirme (filtre lent) et/ou si H1 confirme le timing d'entrée (filtre rapide). Trois usages
distincts à NE PAS confondre :
1. **D1 = filtre de régime/tendance** (lent) : ne trade le CHoCH H4 que dans le sens de la structure D1. C'est une
   variante du filtre EMA200 — qui s'est révélé **régime-fragile** (`chochsim.py` : with-trend aide en yen-faible,
   NUIT en yen-fort). Donc D1-trend a la MÊME faiblesse attendue. À tester, mais pronostic réservé.
2. **H1 = raffinement d'entrée** (rapide) : même signal H4, entrée affinée sur structure H1 → potentiellement
   meilleur prix/SL plus serré. N'augmente pas le nombre de signaux ; change le R par trade. Le plus défendable.
3. **Confluence = pondération du sizing** : H4+H1+D1 tous alignés → miser plus ; désalignés → miser moins/passer.

### 4b. Protocole de test
- **Données** : H4 = pivot. D1 = rééchantillonnage des barres H4 Dukascopy (`resample('1D')`, propre, pas de daily
  fallback). H1 = re-télécharger Dukascopy en `INTERVAL_HOUR_1` (même API, plus de barres) OU dériver une
  approximation. Profondeur H1 plus lourde mais faisable 2007-2011 + 2021-2025 par année (boucle comme
  `crisis_reval.fetch`).
- **Métrique** : pour chaque politique de confluence, comparer {win%, PF, n, DD} à take-all H4 seul, EN
  walk-forward et SUR LES DEUX RÉGIMES (barrières §3 identiques). Le piège attendu : la confluence **réduit le
  nombre de trades** → moins de signaux → plus de bruit d'estimation → faux gains de PF par survivorship. Donc
  exiger n suffisant et permutation test.
- **Critère de rejet** : si exiger l'alignement D1 améliore le calme mais dégrade la crise (très probable, car
  D1-trend = filtre directionnel = même piège régime que EMA200), REJET du mode 1. Le mode 2 (raffinement entrée
  H1) est jugé sur le R moyen net de slippage, pas sur la direction.

### 4c. Évaluation honnête d'AlphaGo multi-TF (Or / XAU)
- **Ce que dit l'utilisateur** : AlphaGo (indicateur `AlphaGo_v11T`) donne de bons signaux sur l'Or ; il aimerait
  le multi-TF.
- **Ce qui est mesuré** : l'edge Or = AlphaGo + filtre sweep/liquidité, costé+OOS PF 2.0-2.6 sur EURUSD/GBPUSD mais
  **volume insuffisant** sur XAU (CHoCH gold = ~15-55 trades, « trop peu » répété dans memory). C'est le problème
  numéro un de l'Or : **pas assez de signaux pour conclure quoi que ce soit de robuste.**
- **Pourquoi le multi-TF est ambigu sur AlphaGo** : ajouter une exigence de confluence multi-TF **RÉDUIT encore le
  nombre de signaux** déjà famélique sur l'Or → empire le problème de volume, n'aide pas la significativité. Le
  multi-TF est pertinent quand on a *trop* de faux signaux (cas H4 majeures), pas quand on en a *trop peu* (cas Or).
- **Pronostic honnête** : AlphaGo multi-TF sur l'Or ne franchira probablement pas la barrière de volume/permutation.
  Direction recommandée pour l'Or : NON pas plus de filtres, mais **plus de profondeur de données** (Dukascopy XAU
  2003+ si dispo en custom-symbol) pour d'abord savoir si l'edge AlphaGo+sweep existe avec un n crédible. Le
  multi-TF vient APRÈS, seulement si l'edge de base survit avec assez de trades.
- **Test minimal proposé** : (1) télécharger XAU Dukascopy profond ; (2) rejouer AlphaGo+sweep proxy 2007-2025 ;
  (3) compter les signaux et mesurer PF par régime AVANT d'ajouter le moindre multi-TF. Si n reste < ~100/régime →
  l'Or reste « observation seulement », pas une brique déployable, et on le dit clairement.

---

## 5. Plan de fichiers (code à produire, pas à exécuter)

| Fichier | Rôle | Réutilise |
|---|---|---|
| `tools/macro_regime.py` | DXY synthétique + synchro + étiquetage régime + rejeu CHoCH 3 politiques vs take-all/garde-équité, par régime | fetch() de `crisis_reval.py`, issue de `chochsim.py` |
| `tools/macro_regime_wf.py` | walk-forward des seuils (train 2003-07/2012-18, test 2021-25 + 2007-11) | `permutation_test.py` |
| `tools/multitf_confluence.py` | H4+H1+D1 align, 3 modes, walk-forward 2 régimes | Dukascopy multi-interval |
| `tools/alphago_gold_depth.py` | XAU Dukascopy profond + compte signaux AlphaGo+sweep par régime (volume d'abord) | indicateur AlphaGo_v11T (porté en proxy py) |

Tous lancés dans le venv `/config/mlenv` du conteneur `mt5-backtest-mt5-1` (dukascopy déjà présent). L'orchestrateur
exécute ; les agents ne touchent pas au VPS.

---

## 6. Ce que je NE promets PAS (ancrage honnête)

- Je ne promets pas que le régime macro marchera. La détection par prix a échoué 3 fois ; le pari macro est
  plausible (DXY synthétique est la seule donnée macro intraday profonde qu'on ait) mais **non démontré**, et
  l'issue la plus probable est un nouveau rejet documenté.
- Même en cas de succès, le « gain » réaliste = **mieux protéger la crise que le garde-équité seul**, pas un PF
  plus haut en calme. Le PF plafonne honnêtement à ~1.16 (charte).
- Le différentiel de taux intraday n'existe pas dans notre infra → le DXY synthétique en est le seul proxy, c'est
  une limite, pas une solution complète.
- Le risque 5-50% reste **mesuré ruinant** (DD 56-93%, ruine à 20%) ; aucun détecteur de régime ne rend un sizing
  suicidaire survivable. Le régime, au mieux, module à la marge — il ne lève pas la loi du risque.
- AlphaGo multi-TF sur l'Or souffre d'un déficit de DONNÉES, pas de filtres ; ajouter du multi-TF empire le n.

Liens : [[ai-news-architecture]] [[backtest-data-depth]] `reports/REDTEAM_FINDINGS.md` `tools/crisis_reval.py`
`tools/chochsim.py` `tools/regime_sizer.py` `tools/permutation_test.py`
