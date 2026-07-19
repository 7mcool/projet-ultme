# FINAL_DECISION — Verdict

## REJETER la piste Structure + Liquidite + Momentum (SLM).

Test final V6C (risque fixe 1 %, sorties simples, H4 + D1, 5 paires, 12 mois + 3 ans) :
- **H4** : un seul marche positif sur 12 mois ET 3 ans = **EURJPY** (PF 1.16 -> 1.29). Tous les autres negatifs.
- **D1** : non significatif (1-13 trades) -> bruit.
- Critere GARDER (>= 2 marches solides, positif 12m ET 3 ans, PF > 1.15) : **NON rempli**.

Meme phenomene que toute la recherche : **une seule paire chanceuse, jamais un edge generalisable.**
Sur 4 architectures (V4A, V5A, V6B, V6C) et 3 timeframes (H1, H4, D1) : aucun edge technique robuste.

## Phase Multi-regime (V7) : EXECUTEE -> egalement REJETEE
Test de confirmation realise (EA_V7_MULTI_REGIME_LAB + EA_V7_LIQ). Resultat :
- Multi-regime FULL : negatif sur les 5 paires, 12 mois et 3 ans.
- Decomposition par regime : **Breakout destructeur** (PF 0.57), Trend/Range sans valeur, **seul Liquidite**
  a un biais positif faible.
- Liquidite isolee (meilleur cas) : **un seul marche (USDJPY) positif 12m ET 3 ans, mais PF 1.02/1.12 < 1.15**,
  DD ~14 %. EURJPY +18.6 % sur 3 ans mais negatif 12 mois. **Zero marche ne passe le critere GARDER.**
Detail : `REPORT_MULTI_REGIME_FINAL.md`.

## DECISION FINALE : LES DEUX PHASES ONT ECHOUE -> ARRET DE LA PISTE EA TECHNIQUE
Conformement a la regle (« si les deux echouent, arreter cette piste technique et recommander une nouvelle
approche »). Sur 5 architectures (V4A, V5A, V6B, V6C, V7) x 3 timeframes (H1/H4/D1), **aucune base technique
robuste** : a chaque fois UN seul marche chanceux, jamais >= 2 marches solides avec PF > 1.15 sur 12 mois ET
3 ans. **On arrete d'empiler des EA techniques.** Nouvelle approche recommandee : `ROADMAP_AFTER_DECISION.md`.

Detail complet : `REPORT_FINAL_DECISION.md`, `REPORT_PHASE_C_FINAL.md`, `REPORT_MULTI_REGIME_FINAL.md`,
`CLASSEMENT_FINAL.md`. Pas de reel. Pas d'optimisation d'une paire unique. Aucune base ne merite un deploiement.
