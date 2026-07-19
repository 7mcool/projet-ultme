# REPORT_V6B_RESULTS — Verdict comite de signaux

Voir `REPORT_V6B_BUILD.md` (architecture) et `REPORT_V6B_ABLATION.md` (detail par module). Ici : synthese
+ verdict. Depot 1000 $, H1.

## Ce qu'on a appris
1. **Comite complet (8 modules, seuil 75) = 0 trade** sur USDJPY/GBPUSD/XAU (score max 68.7). Le comite
   complet n'ameliore pas l'entree : il bloque tout. Empiler des modules a faible poids dilue le signal
   (meme lecon que V5A).
2. **Le module MOMENTUM (RSI+MACD) en confirmation a une vraie valeur** : ajoute a Structure+Liquidite, il
   monte le PF et le win rate sur **les 2 paires** (12 mois). Premiere amelioration nette et reproductible
   d'un module ajoute dans tout le projet. **La methode comite+ablation a identifie le bon bloc.**
3. **Le resultat spectaculaire (+45 %) est de l'inflation par le risque adaptatif**, pas de l'edge. En
   risque fixe 1 %, c'est +8.5 %. PF propre = 1.31 (USDJPY) / 1.05 (GBPUSD).
4. **L'edge propre n'est pas robuste** : positif 12 mois, **negatif sur 3 ans** (PF 0.56 / 0.92). Meme
   effondrement que V4A.

## Tableau de decision (regles du cahier des charges)

| Critere GARDER | Exige | Constate (risque fixe) | OK ? |
|---|---|---|---|
| Net positif | oui | 12m oui ; 3 ans NON | ❌ |
| PF > 1.15 sur >= 2 marches | oui | 12m : USDJPY 1.31 ok, GBPUSD 1.05 non ; 3 ans non | ❌ |
| Drawdown < 15 % | oui | oui (4-12 %) | ✅ |
| Positif 12 mois ET 3 ans | oui | **NON** (3 ans negatif) | ❌ |
| Pas dependant d'une seule paire | oui | edge surtout USDJPY | ⚠️ |
| Pas dependant du risque eleve | oui | **+45 % venait du risque** | ❌ |

Plusieurs declencheurs REJETER sont presents : positif surtout grace au risque eleve, PF proche de 1 sur
GBPUSD, non robuste 3 ans. Mais un module precis (momentum) marche reellement.

## VERDICT : **AMELIORER** (ne pas garder V6B tel quel, ne pas jeter l'insight momentum)
- **Ne pas garder** : le systeme complet ne trade pas ; la version qui trade (SLM) n'est pas robuste 3 ans
  et n'impressionne que via un risque gonfle. En l'etat, pas deployable.
- **Ne pas rejeter en bloc** : l'experience a produit un **vrai acquis** = la confirmation **momentum
  (RSI+MACD)** ameliore les entrees structure+liquidite (PF + win rate, 2 paires, 12 mois). C'est le
  meilleur signal d'entree trouve a ce jour.
- **Regle respectee** : on n'optimise pas pour forcer le 3 ans, et on ne se laisse pas berner par le +45 %.

## Reponses aux 10 questions
1. Comite > MM pour l'entree ? **Non en version complete** (0 trade). La valeur vient de l'ablation, pas du comite plein.
2. Module a plus forte valeur ? **Momentum (confirmation).**
3. Module destructeur ? Les modules qualite/confirmation a faible poids qui diluent le score sous 75 (=> FULL ne trade pas).
4. Liquidite ameliore le win rate ? **Oui** (GBPUSD 57.8 % en SL).
5. Momentum ameliore le timing ? **Oui** (meilleure decouverte) — mais 12 mois seulement.
6. Volume aide ? **Non demontre.**
7. TP partiels ameliorent le PF ? **Non isolable a 1000 $** (lot 0.01 non divisible ; limite documentee).
8. Trailing coupe trop tot ? Non isole proprement ici ; staged exit identique partout.
9. XAU module separe ? **Indetermine** (0 trade en FULL) ; params Gold conserves mais non valides.
10. Garder V6B ? **Non en l'etat -> AMELIORER** (capitaliser le momentum, abandonner le comite complet).

## Suite recommandee (conclusion transversale V4A/V5A/V6B)
Trois fois de suite, une entree structure (retest), meme amelioree par le momentum, est **positive sur
12 mois et negative sur 3 ans**. Le probleme n'est plus "trouver un meilleur filtre" : c'est que **l'edge
structure H1 est intrinsequement dependant de la periode**. Deux pistes honnetes :
1. **Tester l'entree gagnante (Structure+Liquidite+Momentum, risque fixe) sur H4/D1** — moins de bruit,
   couts relatifs plus faibles : la seule dimension jamais essayee. C'est le test le plus prometteur restant.
2. Si H4/D1 ne tient pas non plus en 3 ans -> conclure qu'il n'y a pas d'edge robuste exploitable avec ces
   outils sur ce marche, et arreter d'empiler des versions H1.
