# FINAL.md — Etat final du projet MT5_AI_TRADING

> Document de verite. Il dit ce qui est **valide**, **rejete**, ce qui **peut aller en demo**, ce qui
> reste **futur**, et ce qu'il ne faut **surtout pas** faire. Mis a jour apres les phases de recherche
> completes (V1 -> V7) et le test final toutes-majeures.

---

## 0. Garde-fou de securite (NON negociable)

- **Compte reel : BLOQUE.** Tous les EA portent `AllowDemoOnly=true` qui refuse `ACCOUNT_TRADE_MODE_REAL`.
  Ce garde-fou **ne doit pas etre desactive** (interdit dur de `CLAUDE.md`).
- **Raison aggravante** : la recherche a prouve qu'il **n'existe pas de base rentable robuste** a ce jour
  (voir section 2). Mettre du capital reel sur un systeme sans edge = perte attendue. Le reel reste bloque
  **tant qu'aucune base ne passe les criteres de validation** (section 5), et meme alors, demo d'abord.
- Pas de martingale, pas de grid, pas de moyenne a la baisse. Une position a la fois. Max 3 trades/jour.

---

## 1. Ce qui est VALIDE (acquis solides, reutilisables)

Ce ne sont **pas** des strategies rentables — ce sont des **outils et methodes** fiables, deja construits :

- **Chaine de backtest 100 % automatisee** : `tools/compile.ps1` (deploie+compile via MetaEditor Exness),
  `tools/run_suite.ps1` (multi-symboles / multi-periodes / multi-depots, journal CSV isole par run),
  `tools/rank_results.ps1`, `tools/auto_backtest.ps1`.
- **Methode anti-illusion** (la vraie valeur du projet) :
  - validation **out-of-sample stricte** (DEV/TEST non chevauchants) ;
  - **ablation par module** (activer/desactiver chaque brique pour voir ce qui aide/detruit) ;
  - **jugement en risque FIXE** (le risque adaptatif gonfle les chiffres : +8 % devenait +45 % sur V6B —
    mirage demasque) ;
  - exigence de robustesse : **>= 2 marches positifs sur 12 mois ET 3 ans, PF > 1.15, DD < 15 %, samples
    suffisants** (sinon = pas un edge).
- **EA_V5_RESEARCH** : outil de mesure de setups qui **ne trade jamais** (mesure forward MFE/MAE/R/verdict).
- **Briques techniques propres et reutilisables** (machine de structure BOS/CHoCH/sweep/retest/OB/FVG,
  sessions, swings 2/2, calcul de lot par risque avec `OrderCalcProfit`+`OrderCalcMargin`, sorties etagees
  SL/TP/BE/trailing, journal CSV detaille, score `OnTester` robuste PF x DD x trades).

---

## 2. Ce qui est REJETE (teste, mesure, non rentable de maniere robuste)

| Version | Idee | Verdict | Pourquoi |
|---------|------|---------|----------|
| V1A / V1B | EMA200 + structure + ATR, scoring | REJETE | net negatif, win 33-40 % insuffisant |
| V1A_RR3 | TP 3R | REJETE | rapproche du breakeven, pas d'edge |
| V2 | fusion 8 indicateurs MT5 | REJETE | negatif partout |
| EA_TREND | H4, TP 4R, trailing | REJETE | win 5-12 %, tres negatif |
| EA_AG | AlphaGo porte natif | REJETE | meilleur 12m (PF ~1.0) mais s'effondre 3 ans |
| EA_AG_SESSION_FILTER | + filtre session | REJETE | non robuste 3 ans |
| V4A_STRUCTURE | cassure + retest (H1) | REJETE | edge **mono-paire** (USDJPY), pas generalisable |
| V5A_SYNERGY | scoring synergie souple | REJETE | pire que V4A (le score souple dilue le filtre dur) |
| V6B_COMMITTEE | comite 8 modules | REJETE | complet = 0 trade ; +momentum bon 12m mais negatif 3 ans |
| V6C_SLM (H4/D1) | SLM fige, risque fixe | REJETE | 1 seul marche (EURJPY) ; D1 non significatif |
| V7_MULTI_REGIME | regime -> module | REJETE | Breakout destructeur ; seul Liquidite + ; mono-paire |

### Test final TOUTES MAJEURES (meilleure config = liquidite isolee, risque fixe 1 %, H1)
Demande explicitement re-testee sur les 7 majeures. Net % depot 1000 $ :

| Majeure | 12 mois | 3 ans | Positif 12m ET 3 ans ? |
|---------|--------:|------:|:----------------------:|
| **USDJPYm** | **+1.77** | **+25.23** | OUI (mais PF 1.02/1.12 < 1.15) |
| AUDUSDm | -10.04 | +10.67 | NON (12m negatif) |
| USDCADm | -1.62 | -5.95 | NON |
| GBPUSDm | -7.77 | -6.88 | NON |
| EURUSDm | -7.32 | -9.29 | NON |
| USDCHFm | -8.91 | -8.99 | NON |
| NZDUSDm | -8.20 | -10.79 | NON |

-> **1 majeure sur 7** positive sur les deux periodes (USDJPY), et son PF reste **sous 1.15**. AUDUSD est
positif 3 ans mais negatif 12 mois (non robuste). **Confirmation definitive : pas d'edge generalisable** ;
toujours le meme phenomene mono-paire. Le critere de validation (section 5) reste **non atteint**.

**Conclusion transversale (5 architectures x 3 timeframes H1/H4/D1)** : aucune base technique robuste sur
ce broker (Exness) et ces marches (majeures + or). A chaque version, **un seul marche chanceux** (USDCHF,
puis USDJPY, puis EURJPY), jamais >= 2 marches stables. Le seul signal qui penche positif est l'entree
**liquidite/structure (sweep -> retest)**, mais il ne generalise pas et son PF est trop mince (~1.0-1.15)
pour survivre aux couts reels. Le module **Breakout** detruit activement le resultat ; Trend/Range n'apportent
rien. Detail : `reports/FINAL_DECISION.md`, `REPORT_PHASE_C_FINAL.md`, `REPORT_MULTI_REGIME_FINAL.md`,
`CLASSEMENT_FINAL.md`.

---

## 3. Ce qui peut aller en DEMO (et a quelles conditions)

**Rien en l'etat ne merite un deploiement.** Aucune config ne remplit le critere de validation. Une seule
piste reste *observable* en demo, a titre d'etude (PAS comme strategie de production) :

- **Liquidite isolee sur USDJPY** (EA_V7_LIQ) : seule config positive sur 12 mois ET 3 ans, mais **PF 1.02 /
  1.12 < 1.15** -> sous le seuil. Acceptable comme **forward-test demo d'observation** pour comparer
  backtest vs execution reelle (spread/slippage), **jamais comme base de capital**.
- Condition pour aller plus loin : une piste doit d'abord passer **section 5** sur >= 2 marches. Sinon, demo
  d'observation uniquement, sans illusion de rentabilite.

---

## 4. Architecture cible (FUTUR — plan modulaire, a NE construire que sur une base validee)

Conception modulaire si (et seulement si) une base passe la validation. Documentee ici pour ne pas
re-improviser, **pas** pour etre codee a vide (le projet a deja prouve que coder sans edge ne cree pas d'edge).

1. **Core MT5** : EA principal stable, modules separes, `.set` propres, logs CSV, rapports auto, `OnTester`
   robuste. *(briques deja existantes a assembler).* 
2. **Moteur multi-regime** : trend / range / breakout / liquidite / danger + XAU separe. *(prototype = V7 ;
   constat : seul "liquidite" porte un signal, "breakout" est a retirer).* 
3. **Moteur de signaux** : structure, liquidite, momentum, volume, volatilite, sessions, contexte H4/D1,
   **filtre news** (hors V1 actuel ; a ajouter via calendrier eco). *(constat : momentum = meilleure
   confirmation ; structure/liquidite = seule source d'entree qui penche +).* 
4. **Gestion du risque** : lot auto + marge verifiee, drawdown, perte journaliere, modes fixe/adaptatif/
   stress, petit capital teste a part. *(existe ; regle d'or : juger en risque FIXE).* 
5. **Sorties** : SL logique, TP simples, BE, trailing ATR, TP partiels **si techniquement possible**
   (limite documentee : a 1000 $ lot 0.01 non divisible -> partiels impossibles, bascule BE+trailing).
6. **Validation** : 12 mois, 3 ans, walk-forward DEV/TEST, stress spread/slippage (`StressSlippagePoints`),
   real ticks si dispo, classement par paire/regime/timeframe. *(protocole en place).* 
7. **Dashboard (futur)** : equity, drawdown, PF, trades par regime/session, paires +/-, raisons de refus,
   backtest vs demo.
8. **Automatisation (futur)** : n8n (rapports), Telegram (alertes), sauvegarde auto, email, monitoring VPS,
   resume quotidien/hebdo.
9. **IA (futur)** : analyse post-backtest, detection de faiblesses, comparaison de versions, **filtre de
   contexte avant entree**, recommandations — **jamais de decision autonome hors regles de risque**.

> Regle : **aucune brique 4-9 ne se construit avant qu'une base passe la section 5.** On ne deploie pas une
> usine autour d'un moteur qui ne tourne pas.

---

## 5. Criteres de validation (la barre a franchir avant toute suite)

Une piste est **gardee** seulement si **tout** est vrai :
- net positif **et** PF > 1.15, sur **>= 2 marches** ;
- positif sur **12 mois ET 3 ans** (fenetres testees, idealement OOS DEV/TEST) ;
- drawdown < 15 % ;
- nombre de trades suffisant (>= ~30/periode/paire pour la signification) ;
- **non dependant du risque eleve** (juge en risque fixe) ni d'une **seule paire**.

A ce jour : **aucune piste ne passe.**

---

## 6. Ce qu'il ne faut SURTOUT PAS faire

- **Ne pas activer le compte reel** (garde-fou dur ; et aucun edge a exploiter).
- **Ne pas optimiser une seule paire** pour "faire un chiffre" (surajustement ; USDJPY/EURJPY isoles ne sont
  pas un edge).
- **Ne pas juger en risque adaptatif** (gonfle les gains ; juger toujours en risque fixe).
- **Ne pas empiler des indicateurs / modules** en esperant qu'ils creent un edge (prouve faux : V2, V5A,
  V6B FULL, V7). Le module Breakout, en particulier, **detruit** le resultat.
- **Ne pas construire le dashboard / n8n / IA** avant une base validee (usine autour d'un moteur a l'arret).
- **Ne pas confondre 12 mois positif avec un edge** : il faut la tenue 3 ans + plusieurs marches.

---

## 7. Recommandation (suite honnete)

La prediction directionnelle technique ne donne pas d'edge ici. Pistes de plus forte valeur (cf
`reports/ROADMAP_AFTER_DECISION.md`) :
1. **Changer de marche / d'horizon** (autres instruments, vrai swing avec plus d'historique) — mesurer
   d'abord avec EA_V5_RESEARCH avant de coder.
2. **Deplacer la valeur vers l'execution / le risk management** (ce qui marche deja) plutot que la prediction.
3. **Disequer USDJPY/EURJPY** (les seules paires qui repondent a la liquidite) pour comprendre *pourquoi* —
   et n'avancer que si une cause se generalise a >= 1 autre marche.

Le projet livre une **verite utile** : on sait maintenant ce qui ne marche pas, on a les outils pour tester
proprement la prochaine hypothese, et on n'a pas brule de capital reel pour l'apprendre.
