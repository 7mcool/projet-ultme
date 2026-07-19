# SYNTHÈSE — V1 / V2 : aucune base avec edge (à ce stade)

Date : 2026-06-16. Dépôt 1000 $, H1, 12 mois (2025-06→2026-06), 8 instruments, métriques journal CSV.

## Récapitulatif (meilleur Net% par EA, sur 8 instruments)

| EA | Logique | Net% (médian) | Meilleur run | Win% typique | Verdict |
|----|---------|--------------:|--------------|-------------:|---------|
| EA_V1A | EMA200 + structure + ATR | ~ -6 % | USDCHF +0,47 % (PF 1,01) | 33–40 % | rejeté |
| EA_V1B | V1A + ADX + tendance H4 + trailing | ~ -8 % | XAUUSD -2,6 % | 24–28 % | rejeté (trailing nuit) |
| EA_V1A_RR3 | V1A, TP = 3R | ~ -4 % | GBPUSD -0,10 % | 18–22 % | breakeven au mieux |
| EA_V2 | Fusion 8 indicateurs + scoring | ~ -7 % | EURUSD -3,8 % | 30–38 % | rejeté |

**Une seule course positive sur ~50 (USDCHF V1A, +0,47 %) → bruit.**

## Diagnostic (honnête)

- Le **win rate ~35–38 %** revient quelle que soit la logique d'entrée (structure, momentum, fusion).
  À TP 1,5R, le seuil de rentabilité est ~40 %. On est **systématiquement en dessous**.
- Des entrées d'edge ~nul + spread/coûts → résultat **négatif et stable-négatif**.
- Augmenter le R (RR3) rapproche du **point mort** mais ne crée pas d'edge.
- **Conclusion : empiler des indicateurs MT5 classiques sur H1 ne crée pas d'edge directionnel** ici.
  Le problème n'est pas la gestion du risque (garde-fous OK) ni le R:R, mais la **qualité de l'entrée**.

## Ce qui est solide et conservé
Infrastructure complète et réutilisable : EA propres et compilables, risque adaptatif, lot dynamique,
garde-fous (DD/perte jour/réel bloqué), journal CSV exploitable, **chaîne backtest 100 % automatisée**
(compile → suite multi-périodes → classement). C'est la fondation du « laboratoire ».

## Leviers réellement différents (à choisir — voir question)
1. **V3 — signaux propriétaires AlphaGo_v11 (via iCustom).** Tester si VOTRE recherche (filtre HTF +
   squeeze + RSI-dip) a un edge réel. Levier le plus prometteur sur le fond ; nécessite de compiler
   AlphaGo_v11 côté Exness et de vérifier ses buffers.
2. **Changer de régime : tendance gros R sur H4/D1** (trend-riding, TP 3–5R + trailing large). Les
   systèmes de tendance vivent des « fat tails », pas du H1 serré.
3. **Forward-test démo** de la config la moins mauvaise pour comparer backtest vs live (spread réel),
   en attendant un edge.

## Mise à jour — Pistes A (AlphaGo) et B (H4/D1 gros R) testées

**Piste B — EA_TREND (H4, TP 4R, trailing 4×ATR), 12 mois :**
- EURUSDm -9.2 % (win 4.7 %) · GBPUSDm -6.8 % (win 11.7 %) · USDJPYm -9.6 % (win 10.4 %) · XAUUSDm -11.8 % (6 trades).
- Le TP 4R n'est presque jamais atteint, le trailing large coupe → win rate très bas. **Rejeté.**

**Piste A — EA_V3 / EA_V3_HTF (signaux AlphaGo_v11 via iCustom) : 0 trade.**
- iCustom renvoie des données (pas d'erreur) mais `SigBuf` reste **0 sur les 6195 bougies**.
- AlphaGo n'émet `±1` qu'au bar d'une NOUVELLE entrée (machine à états) avec filtres stricts
  (ADX≥20, Choppiness≤61.8, breakout/pullback-RSI/squeeze). En tester, soit un filtre bloque tout
  (ex. données Bollinger/Keltner/Choppiness indisponibles → `haveSqz`/`chopOk` faux), soit les défauts
  sont trop sélectifs. **Résultat non concluant** : il faut déboguer l'indicateur (réglages plus permissifs
  via iCustom, ou vérifier la dispo des sous-indicateurs en tester) AVANT de juger l'edge d'AlphaGo.

## Verdict global (honnête)
Sur ce jeu de données (Forex/Or, H1 et H4, 12 mois), **aucune des 6 approches testées ne montre d'edge** :
V1A, V1B, V1A-RR3, V2 (fusion), EA_TREND (H4 gros R) sont négatives ; V3 (AlphaGo) n'a pas produit de
trade (à déboguer). L'edge n'est pas dans ces briques telles que configurées. Ce qui est acquis et
précieux : un **laboratoire automatisé complet** qui permet de trancher vite et honnêtement, et la
preuve qu'il ne faut PAS déployer ces versions.

## RÉSOLUTION AlphaGo — EA_AG (logique portée nativement dans l'EA)

AlphaGo_v11 fonctionne en direct (flèches confirmées par l'utilisateur) mais ses signaux ne sortent PAS
via `iCustom` en tester (testé : défaut, filtres off, garde corrigée AlphaGo_v11T, mode visuel → 0 trade).
Cause : indicateur à sous-indicateurs imbriqués + objets → incompatible iCustom/tester. **Solution : porter
sa logique en natif** (`src/EA_AG.mq5`) : EMA21/50 + pente, ADX≥20, Choppiness≤61.8, breakout(20) OU
pullback EMA + creux RSI(3) ; sortie trailing ATR×3. (Le déclencheur "squeeze" n'est pas porté — à ajouter.)

**Résultats EA_AG (12 mois, dépôt 1000) — MEILLEURE famille du projet :**
| Paire | Net% | PF | Win% | MaxDD% |
|------|----:|---:|-----:|-------:|
| GBPUSDm | **+0.64** | 1.01 | 38.0 | 7.7 |
| EURUSDm | -3.27 | 0.93 | 36.8 | 7.9 |
| USDJPYm | -3.44 | 0.93 | 38.5 | 8.5 |
| USDCADm | -3.91 | 0.91 | 32.6 | 7.8 |
| NZDUSDm | -4.45 | 0.90 | 35.5 | 7.5 |
| USDCHFm | -5.65 | 0.69 | 31.3 | 9.7 |
| XAUUSDm | -6.49 | 0.72 | 38.5 | 9.5 |
| AUDUSDm | -8.24 | 0.70 | 30.6 | 9.4 |

PF groupé 0.90–1.01 sur 5 majeures (vs 0.6–0.8 ailleurs), DD 7–8 %. AlphaGo = au point mort avant coûts.

**Test de robustesse 3 ans (2023→2026) — ÉCHEC :** EURUSDm -8.7 %, GBPUSDm -4.4 %, USDCADm -7.3 %.
Le breakeven 12 mois NE TIENT PAS sur 3 ans → AlphaGo n'a **pas d'edge robuste** ; il était seulement le
moins négatif sur la période récente. **Verdict : pas de base déployable, même avec AlphaGo.**
(NB : ~200 trades/an = coûts/spread élevés ; et un système breakeven sur 1 an mais négatif sur 3 ans est
le profil typique d'un edge inexistant + chance de période. Optimiser = surajuster. À éviter.)

## CONCLUSION DÉFINITIVE (toutes approches)
6 familles testées honnêtement (V1A, V1B, V2 fusion, EA_TREND H4, AlphaGo iCustom [non testable],
AlphaGo porté EA_AG) : **aucune n'a d'edge robuste** sur Forex/Or H1-H4. AlphaGo est le meilleur mais
s'effondre sur 3 ans. L'edge n'est pas dans ces briques. Acquis durable : **laboratoire automatisé**
(compile/backtest/classement) + méthode honnête qui REJETTE les perdants → protège le capital.
Orientation suivante (choix utilisateur) : **structure & liquidité (V4/V5)** — price action réelle.

## Recommandation (décision utilisateur requise)
1. **Déboguer AlphaGo proprement** (votre actif unique) : rendre ses signaux lisibles en tester, le tester
   seul puis avec H4. C'est le seul levier au potentiel non encore mesuré.
2. OU **accepter le constat** et consolider le labo (rapports, dashboard) + forward-test démo pédagogique.
3. Éviter de continuer à empiler des indicateurs classiques : ils n'ont pas d'edge ici.
