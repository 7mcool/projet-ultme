# REPORT_V5A_SYNERGY_RESULTS — Verdict V5A_SYNERGY_TRADER

Backtests H1, depot 1000 $, modelisation 1-min OHLC. Net% = (finalBalance - 1000) / 10. Net% est lu sur
la **balance finale du testeur** (source autoritaire) ; les clotures partielles etant journalisees a 0 dans
le CSV, on ne derive pas le net du CSV pour la version etagee.

## Resultats 12 mois (2025.06.01 -> 2026.06.01) — toutes majeures + or

| Paire | finalBalance | Net% | Trades | Verdict |
|-------|-------------:|-----:|------:|:-------:|
| **USDCHFm** | 1076.18 | **+7.62** | 70 | ✅ seul positif |
| XAUUSDm | 933.62 | -6.64 | 6 | trades insuffisants |
| GBPUSDm | 938.45 | -6.16 | 111 | ❌ |
| EURUSDm | 914.82 | -8.52 | 74 | ❌ |
| NZDUSDm | 912.79 | -8.72 | 92 | ❌ |
| USDJPYm | 894.56 | -10.54 | 91 | ❌ |
| USDCADm | 893.48 | -10.65 | 120 | ❌ |
| AUDUSDm | 893.07 | -10.69 | 101 | ❌ |

**1 paire positive sur 8.** Aucune ne valide le critere GARDER (PF > 1.10 sur >= 2 paires, net positif,
DD < 15 %, resultat coherent). Inutile et contraire a la regle d'aller en 3 ans : **12 mois n'est pas
prometteur**.

## V5A est PIRE que la base V4A sur les paires de reference (12 mois)

| Paire | V4A (retest seul, filtre session dur, 2R) | V5A SYNERGY (etage) |
|-------|------------------------------------------:|--------------------:|
| USDJPYm | **+3.82 % / PF 1.11 / Win 41.7 % / 72 tr** | -10.54 % / 91 tr |
| GBPUSDm | -2.50 % / PF 0.90 / Win 35.6 % / 87 tr | -6.16 % / 111 tr |

Ajouter contexte multi-TF + ADX + RSI/MACD + sortie etagee a **degrade** le seul edge connu du projet.

## DIAGNOSTIC : quel bloc detruit le resultat ?

Test d'isolation `EA_V5A_DIAG_FIXED2R` (meme CONTEXTE + SIGNAL + CONFIRMATION, mais **sortie plate SL/2R**,
staged exit OFF) vs la version etagee, 12 mois :

| Paire | V5A etage | V5A sortie plate 2R | V4A (reference) |
|-------|----------:|--------------------:|----------------:|
| USDJPYm | -10.54 % | -6.40 % (PF 0.83, Win 31.8 %, 107 tr) | +3.82 % (PF 1.11, Win **41.7 %**, 72 tr) |
| GBPUSDm | -6.16 % | -10.30 % (PF 0.66, Win 28.3 %, 106 tr) | -2.50 % (PF 0.90, Win 35.6 %, 87 tr) |

### Lecture du diagnostic
1. **La SORTIE etagee n'est PAS le destructeur principal.** En sortie plate 2R c'est toujours negatif
   (USDJPY -6.4 %, GBPUSD -10.3 %). Retirer l'etagement aide un peu USDJPY (-10.5 -> -6.4) mais empire
   GBPUSD (-6.2 -> -10.3) : **effet nul a negatif, secondaire.**
2. **Le destructeur est la SELECTION D'ENTREE (blocs SIGNAL + CONTEXTE via le scoring).** Preuve :
   - Le **win rate s'effondre** vs V4A : USDJPY 41.7 % -> **31.8 %**. La synergie prend des entrees
     **moins precises**, pas plus.
   - Le **nombre de trades AUGMENTE** : 72 (V4A) -> 91-107 (V5A). Les « filtres » laissent passer **plus**
     de trades, et les trades en plus sont perdants.
3. **Cause mecanique** : V4A devait son edge a une **contrainte dure** = filtre session (Londres/Overlap
   uniquement) + retest pur (score 100). V5A a **remplace cette contrainte dure par un score souple** ou la
   session ne pese que 5/100. Resultat : des retests hors Londres/Overlap (de moins bonne qualite) passent
   le seuil 75, le win rate baisse, le nombre de trades monte, l'edge disparait.
4. **Confirmation (RSI/MACD) et contexte multi-TF n'ont PAS ajoute de precision** : le win rate a baisse,
   pas monte. Empiler des filtres « intelligents » via un score a **dilue** le seul filtre qui comptait.

## VERDICT : **REJETER V5A_SYNERGY_TRADER**
Echoue le critere GARDER (1/8 positif, aucun PF > 1.10 robuste) et **regresse** par rapport a V4A. Le
scoring « synergie » a affaibli la contrainte dure (session) qui donnait sa precision a V5/V4A.

**Conformement a la regle : on n'optimise pas aveuglement.** Le bloc identifie comme destructeur est la
**SELECTION D'ENTREE (SIGNAL + CONTEXTE en scoring souple)**, pas la sortie. Lecon (recurrente dans ce
projet) : **plus de filtres via un score souple != plus d'edge** ; ca dilue la contrainte qui marche.

## Reponses aux questions du cahier des charges
- **V5A ameliore-t-elle la precision des entrees et le PF ?** NON. Win rate 41.7 % -> 31.8 % (USDJPY),
  PF 1.11 -> 0.83. Precision et PF ont **baisse**.
- **Quel bloc detruit le resultat ?** La selection d'entree par score souple (qui noie le filtre session
  dur de V4A). La sortie etagee est secondaire (effet nul/negatif). Confirmation et contexte n'aident pas.

## Limite technique documentee (clotures partielles)
A 1000 $ et lot min 0.01, le lot calcule est souvent 0.01 (non divisible) -> **vrais partiels impossibles**.
La version etagee bascule alors sur break-even + trailing seuls. Les partiels ne sont reellement exerces
qu'avec un lot >= 3 x lot min. Le profit des lignes PARTIAL_TPx est journalise a 0 (limite du journal) :
le net autoritaire reste la balance finale du testeur. Cette limite n'affecte pas le verdict (le DIAG sans
partiel, donc CSV propre, confirme la meme conclusion).

## Prochaine hypothese recommandee
Puisque c'est la **selection d'entree** qui pose probleme (pas la sortie, pas le R:R, pas les indicateurs) :
ne pas chercher a « ajouter » des filtres. **Revenir a la contrainte dure qui marchait** et chercher
POURQUOI elle n'est specifique qu'a USDJPY :
1. Reprendre V4A **tel quel** (filtre session dur + retest pur) comme socle — c'est le seul edge mesure.
2. Utiliser **EA_V5_RESEARCH** (deja construit, ne trade pas) pour MESURER, paire par paire et session par
   session, quel sous-type de retest gagne vraiment — au lieu de deviner avec un score. Decision data-driven.
3. Si la recherche ne fait ressortir aucun setup gagnant generalisable (>= 2 paires, hors USDJPY) ->
   conclure que l'edge structure H1 est intrinsequement mono-paire, et reconsiderer le **timeframe** (H4/D1,
   moins de bruit, couts relatifs plus faibles) plutot que d'empiler des blocs sur H1.
