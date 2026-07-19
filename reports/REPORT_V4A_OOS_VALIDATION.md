# REPORT_V4A_OOS_VALIDATION — Validation out-of-sample stricte d'EA_V4A_STRUCTURE

**EA gelé, aucune optimisation, aucun changement stratégique, compte reel bloque (`AllowDemoOnly=true`).**
Une seule chose testee : l'edge V4A tient-il **hors-echantillon** et est-il **generalisable** a d'autres paires ?
Depot 1000 $, H1. SL 2xATR, TP 2R, filtre session Londres/Overlap (inchanges).

## Protocole

- **Phase DEV** : 2023.06.01 -> 2025.06.01 (2 ans).
- **Phase TEST (hors-echantillon, fenetre non vue)** : 2025.06.01 -> 2026.06.01 (1 an).
- Paires coeur : USDJPYm, GBPUSDm. Extension famille : EURJPYm, GBPJPYm, AUDJPYm.
- Les deux fenetres ne se recouvrent PAS (corrige le defaut du rapport precedent ou 12m etait inclus dans 3 ans).
- Frequence de trades coherente entre les deux fenetres (~70 trades/an sur USDJPY : 138 sur 2 ans DEV, 72 sur
  1 an TEST) -> les deux periodes contiennent de vraies donnees independantes. Le split est valide.

## Resultats DEV vs TEST (depot 1000 $)

| Paire | DEV Net% | DEV PF | DEV Win% | DEV Tr | DEV DD% | TEST Net% | TEST PF | TEST Win% | TEST Tr | TEST DD% | Verdict OOS |
|-------|--------:|------:|--------:|------:|-------:|---------:|-------:|---------:|-------:|--------:|:-----------:|
| **USDJPYm** | **+2.38** | 1.05 | 34.8 | 138 | 10.5 | **+3.82** | 1.11 | 41.7 | 72 | 7.1 | ✅ positif DEV+TEST |
| GBPUSDm | +6.47 | 1.09 | 36.1 | 208 | 7.2 | **-2.50** | 0.90 | 35.6 | 87 | 8.6 | ❌ s'effondre hors-echantillon |
| EURJPYm | -5.27 | 0.89 | 32.1 | 159 | 7.9 | -2.28 | 0.91 | 28.6 | 70 | 7.9 | ❌ negatif DEV+TEST |
| GBPJPYm | -5.39 | 0.88 | 34.0 | 103 | 9.8 | -4.30 | 0.81 | 33.3 | 72 | 6.7 | ❌ negatif DEV+TEST |
| AUDJPYm | -5.67 | 0.78 | 28.1 | 64 | 9.5 | -0.10 | 0.99 | 36.7 | 60 | 6.3 | ❌ negatif DEV+TEST |

Gain moyen / perte moyenne (par trade, $) — coherents avec un TP 2R : ex. USDJPY TEST AvgWin 13.0 / AvgLoss 8.38 ;
GBPUSD DEV 10.43 / 5.39. Sessions : par construction 100 % London + Overlap_LDN_NY (filtre session actif).

## Lecture (honnete)

1. **USDJPY = seul vrai survivant OOS.** Positif sur DEV (+2.38 %) ET sur la fenetre non vue TEST (+3.82 %),
   PF 1.05->1.11, win 34.8->41.7 %, DD < 11 %. C'est un signal **reel** et reproductible sur cette paire.

2. **GBPUSD : faux positif demasque.** Son brillant +8.34 % sur 3 ans venait **entierement de la portion DEV**
   (+6.47 %) ; sur la fenetre non vue il devient **-2.50 % (PF 0.90)**. C'est exactement le piege que l'OOS
   strict doit attraper — et il l'a attrape.

3. **L'edge n'est PAS structurel.** Hypothese testee : "l'entree structure marche sur les paires
   tendancielles JPY/GBP". **Refutee.** Les 3 paires de la famille JPY (EUR/GBP/AUD-JPY) sont **negatives
   sur les DEUX periodes**. Si l'edge venait de la mecanique "cassure+retest sur paire structuree", au moins
   une autre paire JPY aurait du suivre. Aucune ne suit.

4. **Conclusion mecanique : l'edge est mono-instrument (USDJPY), pas une propriete de la strategie.** Un edge
   qui n'existe que sur 1 paire sur 6, avec un PF de 1.05-1.11, est statistiquement fragile : faible marge,
   echantillon limite, et tres probablement specifique au regime/microstructure d'USDJPY plutot qu'a une
   logique generalisable.

## Application des regles de decision (de la mission)

| Critere GARDER | Exige | Constate | OK ? |
|---|---|---|---|
| Net+ en DEV ET TEST | sur >= 2 paires | 1 paire (USDJPY) | ❌ |
| Profit Factor | > 1.05 | USDJPY oui ; autres non | ❌ (1 paire) |
| Drawdown | < 15 % | oui partout | ✅ |
| Nombre de trades | suffisant | oui (60-208) | ✅ |
| Non dependant d'une seule paire/periode | requis | depend d'USDJPY seul | ❌ |

Critere REJETER **"positif sur une seule paire uniquement"** -> **declenche**.

## VERDICT : **REJETER V4A_STRUCTURE en l'etat** (comme strategie deployable)

V4A ne passe pas la validation : l'edge ne se generalise pas (1 paire sur 6), GBPUSD est un faux positif
demasque par l'OOS, et la famille JPY est negative partout. Deployer une strategie **mono-instrument** sur un
PF de ~1.05-1.11 serait parier sur la chance d'une paire — contraire a la regle "positif **et robuste**".

**Ce n'est pas un echec du travail.** L'entree sur structure reste la **premiere** idee du projet a faire monter
la precision directionnelle (USDJPY TEST : 41.7 % de win, vs ~35 % universels des versions indicateurs). La
**piste structure est la bonne** ; ce qui manque, c'est une **qualification d'entree** qui la rende
generalisable, au lieu de dependre d'une seule paire.

## Ce qu'on NE fait PAS

- Pas d'optimisation des parametres (BOS buffer, retest bars, SL/TP) pour "rattraper" GBPUSD/EURJPY = surajustement.
- Pas de selection "USDJPY only" presentee comme une strategie : un backtest mono-paire positif n'est pas un edge.
- Pas de reel, pas de martingale/grid, pas d'ajout de logique avant le verdict (respecte).

## Prochaine etape recommandee : **V5 (liquidite / order blocks / FVG)**

Conformement a la regle "V4B si V4A passe, sinon V5" -> **V4A ne passe pas -> V5**.
Garder l'ossature qui marche (cassure de structure + filtre session + risque/garde-fous V1A) et **ameliorer la
QUALITE de l'entree** pour viser un win rate qui tient sur plusieurs paires :
- Exiger que le retest se fasse sur un **order block** / une **FVG** (zone de desequilibre) et pas n'importe quel
  retour au niveau -> filtrer les faux retests qui plombent EURJPY/GBPJPY.
- Tester avec le **meme protocole OOS strict** (DEV 2023-2025 / TEST 2025-2026, >= 3 paires).
- Critere de reussite identique : **positif DEV+TEST sur >= 2 paires independantes, PF > 1.05, DD < 15 %.**
- Si V5 ne generalise pas non plus -> conclure que l'edge structure H1 est intrinsequement mono-paire et
  reconsiderer le timeframe (H4/D1) ou le marche.
