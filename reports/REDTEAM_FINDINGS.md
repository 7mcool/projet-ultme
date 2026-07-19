# RED-TEAM FINDINGS — audit adversarial de la session (2026-06-23)

> But : ne pas se mentir. On cherche activement le surajustement, le multiple-testing, les petits
> échantillons, la fuite, l'in-sample déguisé. Dur mais juste. Sources lues : `tools/train_filter.py`,
> `portfolio_filtered.py`, `portfolio_sizing.py`, `regime_sizing.py`, `portfolio_risk_scale.py`,
> `build_dataset.py`, `replay_ai_oos.py`, `reports/PORTFOLIO_B_LOCKED.md`, `ONNX_FILTER_INTEGRATION.md`,
> memory `ai-news-architecture.md`.

## TL;DR verdicts

| # | Claim | Verdict |
|---|---|---|
| 1 | Filtre USDJPY/USDCHF marche | **FRAGILE** (USDJPY défendable, USDCHF à re-tester) |
| 2 | B+ PF 1.31 OOS | **FRAGILE** (porté par TEST, dépend du split unique) |
| 3 | news→2% double le rendement à DD égal | **À RE-TESTER** (seuil/multiplicateur non balayés) |
| 4 | sizing news-aware OOS-validé | **FRAGILE** (même cause que #3, mais signe cohérent) |

Un fil rouge traverse les 4 : **le split unique 2025-02-01** sert à la fois de TEST OOS *et* de
fenêtre où l'on choisit des choses (seuil de proba, multiplicateur). C'est la même structure que la
session a elle-même qualifiée de « mirage du split unique » quand elle réfutait le filtre poolé
(memory ligne 24). On l'a réhabilitée dès qu'elle donnait le résultat voulu. À surveiller de très près.

---

## 1) « Filtre USDJPY/USDCHF marche » — FRAGILE

### Ce qui est solide
- USDJPY est **triple-confirmé** par 3 méthodes indépendantes (XGBoost walk-forward AUC 0.60-0.61,
  DeepSeek-OOS +22/+15 DEV/TEST, holdout PF 2.09). Que 3 angles convergent réduit la probabilité de bruit pur.
- XGBoost est volontairement bridé (`max_depth=3`, `min_child_weight=5`, `reg_lambda=1`) — bon réflexe anti-overfit.
- Le walk-forward `TimeSeriesSplit` est correctement causal (train passé → predict futur, pas de fuite temporelle).

### Les failles
- **Multiple-comparison NON corrigé, et la session le sait.** 12 paires testées, 2 retenues. La memory
  (ligne 28) écrit noir sur blanc : « 2/12 « bonnes » peut être du multiple-testing ». Sous H0 (aucun edge),
  trouver 2 paires sur 12 à AUC ≥ 0.55 par hasard n'est pas rare. **Le rapport `PORTFOLIO_B_LOCKED.md` ne
  porte PAS ce caveat** — il dit « le filtrage N'EST PAS mort », ce qui sur-vend. Le headline a perdu l'honnêteté de la note interne.
- **USDCHF est faible.** AUC 0.55 (à peine > 0.50), n=293 mais surtout **double-confirmé seulement**
  (XGBoost + DeepSeek). La memory elle-même le classe « candidat … risque multiple-testing ». L'inclure dans
  un portefeuille « verrouillé » est prématuré.
- **AUC 0.60 sur n≈277 a une barre d'erreur large.** IC 95 % d'une AUC à ce n est environ ±0.07-0.08 →
  l'intervalle frôle 0.52-0.53. « AUC 0.60 > 0.55 » n'est pas un franchissement net une fois l'incertitude prise en compte.
- **5-fold walk-forward sur 277 trades = ~55 trades/pli OOS.** Les premiers plis s'entraînent sur ~46-90
  trades. C'est très peu pour 14-15 features (ratio features/obs ~1:4 sur les premiers folds) — risque de
  folds précoces non informatifs qui diluent ou gonflent l'AUC agrégée selon le tirage.
- **Holdout TEST n=24-39 « acceptés » : non fiable.** Un PF 2.09 sur ~30 trades peut basculer avec 2-3
  trades. C'est exactement le régime de bruit. **Et le seuil est optimisé SUR DEV puis appliqué à TEST**
  (`train_filter.py` l.50-57) — la session a qualifié ce protocole exact de « mirage » pour le cas poolé
  (memory l.24). Réutiliser le protocole réfuté pour valider USDJPY est une **incohérence méthodologique majeure**.
- **`pair` est une feature du modèle (l.15).** Sur un dataset poolé, le modèle peut mémoriser « pair=USDJPY → plus
  fiable » sans vrai signal généralisable — un quasi-lookup d'ID. À vérifier que l'AUC par-paire est mesurée
  sur modèle entraîné PAR paire (pas poolé avec `pair` en feature).

### Test additionnel qui tranche
1. **Permutation test / multiple-comparison** : ré-entraîner le pipeline par-paire sur 200 shuffles du label
   `win` ; compter combien de paires/12 atteignent AUC ≥ 0.60 sous H0. Si ≥2 arrive souvent par hasard → c'est du bruit.
2. **Walk-forward purgé multi-split** (pas un seul holdout) : 4-5 origines glissantes, rapporter la
   distribution du PF filtré, pas une valeur unique. Si le PF médian reste > brut → solide.
3. **USDJPY uniquement** : exiger la triple-confirmation ; **mettre USDCHF en quarantaine** jusqu'à un 3e angle indépendant.

### Risque si on déploie quand même
USDJPY seul filtré : risque modéré (triple-confirmé), mais on déploie un PF gonflé par ~30 trades TEST.
USDCHF filtré : risque réel de déployer du bruit — en live le filtre pourrait *retirer* des trades gagnants
et faire pire que « prendre tout ». Coût asymétrique : on réduit le volume (déjà mince) pour un edge non prouvé.

---

## 2) « B+ PF 1.31 OOS » — FRAGILE

### Les faits du tableau (PORTFOLIO_B_LOCKED.md l.56-61)
- GLOBAL : +64 %, DD 16.6 %, PF 1.31
- DEV (OOS) : **+12 %, PF 1.10**
- TEST (OOS) : **+46 %, PF 2.10, DD 5.4 %**

### Les failles
- **Le +64 % est porté par TEST, point.** DEV fait +12 % à PF 1.10 sur ~3 ans ; TEST fait +46 % à PF 2.10
  sur ~16 mois. **Quasi tout l'« amélioration » vient de la fenêtre TEST** — celle qui est aussi la plus
  courte, la plus récente, et celle où le filtre/sizing ont été choisis ou validés. Un PF 2.10 sur 16 mois
  avec DD 5.4 % est **anormalement beau** ; en backtest de portefeuille ça sent le régime favorable, pas un edge stable.
- **DEV PF 1.10 < B brut DEV.** Si le brut fait PF 1.16 GLOBAL et que B+ DEV ne fait que 1.10, alors **dans
  la moitié DEV le « B+ » n'améliore rien, voire dégrade**. L'amélioration nette du GLOBAL est un artefact de
  l'agrégation DEV(médiocre)+TEST(spectaculaire). PF 1.31 GLOBAL ≠ « edge à 1.31 », c'est « 1.10 puis 2.10 ».
- **5 ans = 1 à 2 cycles macro au plus.** Pas de cycle de taux complet indépendant, un seul régime USD
  majeur. « OOS dans les deux moitiés » sonne robuste mais les deux moitiés partagent le même méga-régime
  2021-2026 (resserrement Fed). Aucune crise de type 2008/2015-CHF/2020 dans l'échantillon.
- **DD 16.6 % est un plancher optimiste** (cohérent avec le constat memory `exits-portfolio-findings` :
  « DD plancher optimiste »). Le backtest ne modélise ni slippage news, ni gaps, ni le CHF (rappel 2015 :
  CHF a déjà fait sauter des comptes). Le sizing news-aware *augmente* l'exposition près des HIGH → le vrai DD live sera pire.

### Test additionnel qui tranche
- **Rapporter B brut DEV/TEST côte-à-côte avec B+ DEV/TEST.** Si B+ ne bat pas B brut *dans DEV*, le 1.31
  est mort (amélioration = pur TEST). C'est le test décisif et il est trivial à produire (`portfolio_filtered.py` sort déjà DEV/TEST).
- **Walk-forward portefeuille multi-origines** au lieu d'un split. Distribution de PF, pas un point.
- **Stress slippage** : re-simuler avec +0.5 à +1.0 pip de slippage sur les trades `dist_news ≤ 90` (où le sizing monte).

### Risque si on déploie quand même
On annonce 1.31 / +64 % et on vit 1.10-1.16 (le DEV, plus représentatif) avec un DD live > 16.6 %.
Déception gérable financièrement, mais **érode la confiance dans le process** : on aura « atteint le PF 1.3 »
en relâchant la rigueur qu'on s'imposait. Le coût est épistémique avant d'être monétaire.

---

## 3) « news→2% double le rendement à DD égal » — À RE-TESTER

### Source : `regime_sizing.py`
Règle `news →2%` : `0.02 if dist_news<=90 else 0.01`. Comparé via Calmar en DEV/TEST.

### Les failles
- **Le seuil 90 min est un nombre magique, jamais balayé.** Il vient de la Phase B (« news = carburant »,
  ≤90 min = meilleurs trades) — donc **choisi a posteriori sur les mêmes données**. Aucune robustesse testée
  à 60/120/150 min. Si l'effet n'existe qu'à 90 et s'effondre à 75 ou 110, c'est du surajustement de seuil.
- **Le multiplicateur 2× est fixe et non justifié.** Pourquoi 2× et pas 1.5× ou 3× ? Et 2× sur le risque
  signifie **DD attendu ~2× sur le sous-ensemble news**. « DD égal » au global tient seulement parce que les
  trades news sont une minorité ET ont bien performé in-sample — fragile.
- **Taille d'échantillon news.** `build_dataset.py` logge « signaux ≤90min ». Sur B (~518-783 trades selon
  le périmètre), la part ≤90 min (≈201/783 mentionné dans la tâche, soit ~26 %) répartie en BUY/SELL,
  DEV/TEST et par paire → **chaque cellule est mince**. Un Calmar TEST 3.91→5.52 sur ce sous-ensemble est sensible à quelques trades.
- **Pas de coût de slippage news modélisé** — or doubler le risque *précisément quand le spread explose*
  (annonces HIGH) est le pire moment pour sous-estimer le slippage. Le backtest favorise mécaniquement cette règle.
- **Calmar comme juge** masque que le DD du sous-portefeuille news double ; on regarde l'agrégat.

### Test additionnel qui tranche
- **Sweep du seuil** {30,45,60,90,120,150,180} × **multiplicateur** {1.25,1.5,1.75,2.0,2.5} : tracer la
  surface net%/DD. Un edge réel est un **plateau** (robuste autour de 90/2×) ; un pic isolé = surajustement.
- **Re-simuler avec slippage news** (+spread sur ≤90 min) — si l'avantage survit, c'est crédible.
- **DEV/TEST par sweep** : l'optimum doit être le même région en DEV et en TEST, sinon c'est du fit.

### Risque si on déploie quand même
On double le risque au pire moment de liquidité. En live, slippage + gaps news peuvent transformer le
« +91 % à DD 17.3 % » en DD nettement supérieur et rendement bien moindre. **C'est la règle la plus
dangereuse à déployer telle quelle** car elle augmente l'exposition là où le backtest ment le plus.

---

## 4) « sizing news-aware OOS-validé » — FRAGILE

### Source : `portfolio_sizing.py` / `portfolio_filtered.py`
Mult `news-aware` = `1.3 if news<=90 else 0.9` (≠ le 2× de #3 ; deux paramétrisations coexistent dans le code → incohérence à clarifier).

### Ce qui est honnête
- La règle bat le plat **en DEV ET en TEST** (Calmar 0.33→0.66 et 3.91→5.52) — le double-OOS est exigé
  avant rétention, c'est la bonne discipline.
- Le **signe est cohérent** avec la Phase B (news = carburant, mesuré indépendamment, et même *inversé* par
  rapport à l'intuition « éviter les news »). Que deux analyses séparées pointent dans le même sens est rassurant.
- Vol-parité a été **rejetée** (bruit) — preuve qu'on ne garde pas tout ce qu'on teste.

### Les failles
- **Même dépendance au couple (90 min, multiplicateur) que #3**, jamais balayée. 1.3/0.9 vs 2.0/1.0 :
  deux versions du même levier dans deux scripts → laquelle est « validée » ? À unifier et re-mesurer.
- **`dist_news` au runtime** : le filtre déployable a été ré-entraîné *sans* `dist_news` (AUC 0.61) pour
  éviter la dépendance calendrier — mais le **sizing news-aware, lui, EN DÉPEND**. Donc la brique « validée »
  exige le calendrier live fiable (cf. `ONNX_FILTER_INTEGRATION.md` « piège dist_news »). Validé en backtest
  offline ≠ déployable. **Le pipeline live de `dist_news` n'est pas prouvé.**
- **Seul ~26 % des trades sont concernés** ; l'effet repose sur une minorité → variance élevée du résultat.

### Test additionnel qui tranche
- **Unifier la paramétrisation** (un seul mult, un seul seuil) puis **sweep** comme #3.
- **Simuler la chaîne `dist_news` live** : rejouer le sizing en utilisant un `dist_news` calculé depuis le
  calendrier *tel qu'il serait disponible en live* (avec révisions/retards), pas l'historique parfait offline.
- **Placebo** : appliquer le même mult à un `dist_news` permuté aléatoirement → l'avantage doit disparaître.

### Risque si on déploie quand même
Plus modéré que #3 (mult 1.3 < 2.0, plus prudent), mais on dépend d'un flux calendrier live non validé ;
si `dist_news` est faux en live (retard de feed, fuseau, révision), le sizing applique le 1.3 au mauvais
moment → bruit ajouté au lieu d'edge.

---

## Recommandations transverses (ordre de priorité)

1. **Produire le tableau B brut vs B+ en DEV ET TEST séparés.** Test n°1, trivial, décisif. Si B+ ne bat pas
   B brut *dans DEV*, le PF 1.31 et le +64 % tombent. À faire avant toute autre validation.
2. **Permutation/multiple-comparison test** sur la sélection de paires (combien de 2/12 par hasard). Décide si USDJPY/USDCHF sont du signal ou du tirage.
3. **Sweeps de robustesse** (seuil news × multiplicateur) avec surface DEV/TEST — distinguer plateau (edge) de pic (fit).
4. **Mettre USDCHF en quarantaine** jusqu'à triple-confirmation ; ne verrouiller que USDJPY filtré.
5. **Remplacer le split unique par un walk-forward multi-origines** pour TOUTES les claims OOS — un point n'est pas une distribution.
6. **Stress slippage news** sur #3 et #4 (le backtest ment le plus là où le sizing monte).
7. **Honnêteté du headline** : reporter dans `PORTFOLIO_B_LOCKED.md` les caveats déjà présents en memory
   (multiple-testing, holdout = mirage de split unique, DD plancher optimiste). Le rapport sur-vend par rapport à la note interne.

## Verdict global
La session a fait du **vrai bon travail** (walk-forward causal, double-OOS exigé, vol-parité/scalping/grid
rejetés, ML bridé). Mais les 4 claims partagent une **fragilité commune** : un **split unique** sert
simultanément de juge OOS et de fenêtre de choix, sur des **sous-échantillons minces** (TEST 24-39, news ~26 %),
avec une **sélection 2/12 non corrigée** et un **slippage news non modélisé**. Rien n'est « faux » — mais
« PF 1.31 OOS » et « news double le rendement » sont **présentés avec plus de certitude que les données n'en
portent**. Le risque n'est pas de perdre gros (risque 1 % plat = robuste) ; c'est de **se convaincre d'avoir
franchi le PF 1.3 alors qu'on a surtout capté une fenêtre TEST favorable**. Le plus important reste vrai et
non contredit : l'edge de base (~PF 1.16, portefeuille décorrélé, risque 1 %) tient. Les sur-couches ML/sizing
sont **prometteuses mais non encore prouvées** au standard que la session s'imposait elle-même.
