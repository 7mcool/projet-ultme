# ANNEXE — Étude 16 jours shadow OMNI : dossier intégral par dimension

> Généré par le workflow wf_4991650b-105 (2026-07-14). Pour chaque dimension : findings de
> l'analyste + verdict du vérificateur adverse (recalcul indépendant) + caveats. Rapport
> principal : reports/ETUDE_SHADOW_16J.md

## Dimension « Trading Central (biais/score/fraîcheur) »

### [forte] Le gradient global est monotone et reproduit exactement le prior : ALIGNED > NEUTRAL > CONTRA

**Chiffres** : ALIGNED n=115 sum +24.83R avg +0.216 PF 1.491 win 53.0% t=1.99 ; NEUTRAL n=559 sum -70.78R avg -0.127 PF 0.789 ; CONTRA n=75 sum -31.02R avg -0.414 PF 0.417 win 22.7% t=-3.66. Welch ALIGNED vs NEUTRAL t=2.90, vs CONTRA t=4.02. Bootstrap IC95% moyenne ALIGNED [+0.010, +0.434], P(mean>0)=0.98

**Actionnable** : le gradient existe ; mais voir findings 2-3 avant d'en faire un multiplicateur de sizing

**Vérification adverse — CONFIRME** : Recalcul independant identique : ALIGNED n=115 sum +24.83R avg +0.2159 PF 1.491 win 53.0% t=1.99 ; NEUTRAL n=559 sum -70.78R avg -0.1266 PF 0.789 ; CONTRA n=75 sum -31.02R avg -0.4136 PF 0.417 win 22.7% t=-3.66. Welch ALIGNED vs NEUTRAL t=2.89 (annonce 2.90, arrondi), vs CONTRA t=4.02. Bootstrap 10k (seed 42) IC95% moyenne ALIGNED [+0.010, +0.434], P(mean>0)=0.980. Base saine : 749 resolus exactement (TP/SL/EXPIRED, 0 BOTH_HIT), 0 result_r NaN, 115+559+75=749. Ecart-types : ALIGNED 1.162, NEUTRAL 1.125, CONTRA 0.978.

### [forte] MAIS la jambe ALIGNED n'est PAS pleinement structurelle : clusterisée par jour elle n'est plus significative, et le 07-09 porte 59% du gain

**Chiffres** : t clusterisé par jour = 1.30 (9 jours ALIGNED, 7 positifs). Jour 07-09 seul = +14.75R (59% des +24.83R) ; sans 07-09 : n=96 PF 1.212 t=0.87 ; sans top-2 jours : n=84 avg +0.065 PF 1.128 t=0.51. ALIGNED du 07-10 au 07-13 = -1.74R/18 (PF 0.841). Le 07-09 les 19 trades ALIGNED étaient UN seul pari macro anti-USD (BUY AUD/EUR/GBP/NZD + SELL USDCAD/USDCHF, tous gagnants)

**Actionnable** : corriger le t-stat pour le clustering intra-jour (les paris USD simultanés comptent pour 1) ; ne pas dimensionner un mult_tc>1 sur la foi du PF 1.49 brut

**Vérification adverse — AJUSTE** : Stats confirmees : t sur moyennes journalieres = 1.30 (9 jours, 7 positifs) ; 07-09 = +14.75R sur 19 trades = 59% des +24.83R ; sans 07-09 n=96 PF 1.212 t=0.87 ; sans top-2 jours (07-09+06-30) n=84 avg +0.0651 PF 1.128 t=0.51 ; ALIGNED 07-10 a 07-13 = -1.74R/18 PF 0.841. Le pari anti-USD est reel (BUY AUD/EUR/GBP/NZD + SELL USDCAD/USDCHF). DEUX corrections : (1) 'tous gagnants' est FAUX — 3 perdants a -1R sur 19 (USDCAD SELL, GBPUSD BUY, EURUSD BUY), 16/19 gagnants ; (2) le t clusterise depend de la methode : moyennes journalieres = 1.30, mais cluster-robust CR0 = 2.00 (limite significatif). La conclusion 'non significatif apres clustering' est donc methode-dependante, pas un fait unique.

### [moyenne] Concentration par paires : 87% de la somme ALIGNED vient de 3 paires (AUDUSD, USDCHF, USDJPY)

**Chiffres** : AUD+CHF+JPY : n=32 sum +21.63R PF 4.00 win 75% t=3.73 ; les 5 autres paires alignables : n=83 sum +3.20R avg +0.039 PF 1.074 t=0.30 (bruit). Leave-one-symbol-out reste positif (pire cas sans AUD : PF 1.353) mais aucune paire hors top-3 ne dépasse PF 1.18 seule. BTCUSD et XAGUSD n'ont JAMAIS |tcb|>=0.5 (0 ALIGNED/CONTRA sur 137 résolus)

**Actionnable** : ne pas extrapoler l'effet ALIGNED aux paires hors AUD/CHF/JPY ; TC est muet sur BTC/XAG (le flux TC n'y produit pas de biais fort)

**Vérification adverse — CONFIRME** : AUD(+8.39R/15) + CHF(+7.37R/11) + JPY(+5.86R/6) = n=32 sum +21.63R avg +0.676 PF 4.001 win 75.0% t=3.73 = 87% de +24.83R. Les 5 autres paires alignables : n=83 sum +3.20R avg +0.0386 PF 1.074 t=0.30 (bruit confirme). LOSO tout positif, pire cas sans AUDUSD PF 1.353 (puis sans USDCHF 1.353->1.361). Aucune paire hors top-3 > PF 1.18 seule : GBPUSD 1.179, NZDUSD 1.102, XAU 1.089, USDCAD 1.025, EURUSD 1.008. BTCUSD+XAGUSD : 137 resolus, 0 avec |tcb|>=0.5 — confirme. Reserve d'usage : n par paire tres petits (JPY n=6, CHF n=11).

### [forte] Le coeur robuste du gradient est GOOD+ALIGNED (en excluant STRONG), qui survit à tous les stress-tests

**Chiffres** : GOOD+ALIGNED : n=90 sum +30.77R avg +0.342 PF 1.917 t=2.86 ; t clusterisé jour = 2.27, 7/9 jours positifs ; sans 07-09 : PF 1.653 t=2.03 ; sans top-2 jours : n=65 PF 1.602 t=1.73. C'est le seul segment TC positif qui reste significatif après clustering

**Actionnable** : si un filtre/mult TC est embarqué, c'est TCscore=GOOD ET ALIGNED — pas ALIGNED brut

**Vérification adverse — AJUSTE** : Confirme : n=90 sum +30.77R avg +0.3419 PF 1.917 t=2.86 ; t moyennes journalieres = 2.27 (7/9 jours positifs, CR0=2.59) ; sans 07-09 : n=77 PF 1.653 t=2.03. MAIS le stress-test 'sans top-2 jours n=65 PF 1.602 t=1.73' retire les top-2 jours de l'ALIGNED GLOBAL (07-09 + 06-30), pas ceux du segment lui-meme : les vrais top-2 jours de GOOD+ALIGNED sont 07-09 (+10.18R) et 07-08 (+6.43R), et sans eux n=71 avg +0.1994 PF 1.464 t=1.49 — NON significatif. 'Survit a tous les stress-tests' est exagere ; il survit au clustering et au retrait de 07-09, pas au retrait correct de ses 2 meilleurs jours.

### [moyenne] CONTRE-PRIOR — TCscore STRONG (= TCconf 80-100) est mesuré NÉGATIF, même aligné

**Chiffres** : STRONG total : n=47 sum -19.61R avg -0.417 PF 0.435 t=-2.78 ; STRONG+ALIGNED : n=25 (<30) sum -5.94R PF 0.651 ; STRONG+CONTRA : n=22 sum -13.67R PF 0.227 win 18%. TCconf est collinéaire au score (conf 0=WATCH_ONLY, 69-79=GOOD, 80-100=STRONG) donc conf n'apporte RIEN d'indépendant. ALIGNED conf 70-79 : +19.43R/52 PF 2.01 vs conf 80-100 : -5.94R/25 PF 0.65

**Actionnable** : retirer tout boost de risque sur conf élevée ; traiter STRONG comme un drapeau de prudence (possible sur-extension du mouvement quand TC est le plus confiant)

**Vérification adverse — CONFIRME** : STRONG total : n=47 sum -19.61R avg -0.4172 PF 0.435 t=-2.78. STRONG+ALIGNED : n=25 (<30) sum -5.94R PF 0.651 t=-1.01. STRONG+CONTRA : n=22 (<30) sum -13.67R PF 0.227 win 18.2% t=-3.57. Collinearite verifiee par crosstab PARFAITE : WATCH_ONLY <-> conf=0 (148), GOOD <-> conf 69-77 (143), STRONG <-> conf=100 exactement (47) — detail : STRONG n'est pas 'conf 80-100' mais conf=100 uniquement dans ces donnees. ALIGNED conf 70-79 : +19.43R/52 PF 2.009 vs conf 100 : -5.94R/25 PF 0.651. Reserve : jambes STRONG+ALIGNED et STRONG+CONTRA sous n=30, le signe negatif de STRONG total (n=47, t=-2.78) est lui solide.

### [forte] Fraîcheur TCage : gradient monotone, l'edge ALIGNED se périme après 4h ; le combo GOOD+ALIGNED+frais<2h est le meilleur segment

**Chiffres** : ALIGNED <2h : n=58 +17.70R PF 1.786 t=2.08 ; 2-4h : n=47 +9.27R PF 1.426 t=1.12 ; >=4h : n=10 (<30) -2.13R PF 0.659. GOOD+ALIGNED+<2h : n=43 +21.33R avg +0.496 PF 2.705 t=3.06, et sans 07-09 : n=33 PF 2.413 t=2.35. Symétriquement CONTRA frais <2h est le pire : n=36 -23.46R PF 0.204 win 11.1% t=-4.90

**Actionnable** : n'utiliser le biais TC que s'il a moins de 4h (idéalement <2h) ; un TC frais et contraire est le meilleur veto mesuré

**Vérification adverse — CONFIRME** : TCage parse sur 338/749 resolus mais couverture 100% des 115 ALIGNED (logique : |tcb|>=0.5 => donnees TC presentes). ALIGNED <2h : n=58 +17.70R PF 1.786 t=2.08 ; 2-4h : n=47 +9.27R PF 1.426 t=1.12 ; >=4h : n=10 (<30, tres fragile) -2.13R PF 0.659 t=-0.55. Monotone confirme mais la 'peremption a 4h' repose sur 10 trades. GOOD+ALIGNED+<2h : n=43 +21.33R avg +0.4960 PF 2.705 t=3.06 ; sans 07-09 n=33 PF 2.413 t=2.35 — exact. CONTRA <2h : n=36 -23.46R avg -0.652 PF 0.204 win 11.1% t=-4.90 — exact. Tous les chiffres annonces reproduits a l'identique.

### [moyenne] ALIGNED x session : l'effet vit à New York (et tient sans 07-09), il est absent/négatif à London

**Chiffres** : ALIGNED NewYork : n=44 +20.71R avg +0.471 PF 2.403 t=2.67 ; sans 07-09 : n=40 PF 1.997 t=1.98. Asia_Sydney_Tokyo : n=29 +7.74R PF 1.595. London : n=18 (<30) -3.20R PF 0.698. NEUTRAL NY est négatif (-18.79R/66) donc c'est bien une interaction TC x session, pas un effet session seul

**Actionnable** : pondérer le mult TC par session : plein effet NY, nul à London

**Vérification adverse — AJUSTE** : NY confirme exactement : n=44 +20.71R avg +0.4707 PF 2.403 t=2.67 ; sans 07-09 n=40 PF 1.997 t=1.98. London n=18 (<30) -3.20R PF 0.698. NEUTRAL NY = -18.79R/66 t=-2.23 (interaction confirmee). MAIS le chiffre 'Asia_Sydney_Tokyo n=29 +7.74R PF 1.595' ne compte que l'etiquette de session brute 'Asia_Sydney_Tokyo' et OMET les sessions Sydney et Tokyo (n=8, -2.66R) : l'Asie reellement fusionnee = n=37 +5.08R PF 1.279 t=0.70 (bruit). Overlap_London_NewYork (n=16, +2.24R PF 1.320) absent du recit. La conclusion directionnelle NY-vs-London tient ; la jambe asiatique est plus faible qu'annonce.

### [forte] La jambe la plus STRUCTURELLE du gradient est CONTRA (éviter), pas ALIGNED (favoriser)

**Chiffres** : CONTRA : n=75 -31.02R PF 0.417, négatif 7/9 jours, leave-one-symbol-out toujours PF<=0.531 (aucune paire ne porte l'effet), négatif sur 3 des 4 blocs de 4 jours (le bloc positif n=1). EURUSD CONTRA : 12 trades 0 gagnant (-11.43R) ; NZDUSD CONTRA : 9/9 SL (-9.00R)

**Actionnable** : le veto CONTRA (skip ou risque réduit quand TC frais s'oppose au trade) est la partie la plus défendable et la plus diversifiée du signal TC

**Vérification adverse — CONFIRME** : CONTRA n=75 -31.02R PF 0.417 : negatif 7/9 jours (les 2 jours positifs = 07-03 n=1 et 07-07 n=5). LOSO : PF max 0.531 (sans EURUSD), min 0.299 — aucune paire ne porte l'effet, confirme. Blocs calendaires de 4 jours : -12.41 / +1.50 / -9.11 / -11.00 => 3/4 negatifs et le bloc positif = 1 seul trade (07-03), exactement comme annonce (nota : en blocs de 4 jours DE MARCHE, 4/4 negatifs — encore plus fort). EURUSD CONTRA 12 trades 0 gagnant -11.43R ; NZDUSD CONTRA 9/9 SL_HIT -9.00R. Comparaison de robustesse ALIGNED vs CONTRA fondee : ALIGNED depend de 07-09 (59%) et de 3 paires (87%), CONTRA est negatif partout (paires, jours, blocs). Reserve : sous-groupes paires CONTRA sous n=30.

**Caveats de la dimension** : Fenêtre courte : 16 jours, dont seulement 9 jours contenant des trades ALIGNED — toute conclusion temporelle est fragile. Les signaux shadow sont corrélés intra-jour (le 07-09, 19 trades ALIGNED = un unique pari macro anti-USD) : le t=1.99 au niveau signal surestime la significativité ; le t clusterisé par jour (1.30 pour ALIGNED brut) est plus honnête. Les segments raffinés (GOOD+ALIGNED, +<2h, +NY) ont été choisis a posteriori sur ces mêmes données : risque de surajustement, aucune correction de multiplicité — à confirmer out-of-sample avant tout embarquement. n<30 sur plusieurs cellules : STRONG+ALIGNED (25), ALIGNED>=4h (10), ALIGNED London (18), ALIGNED Sydney/Tokyo (5/3), CONTRA par paire. TCscore/conf/age n'existent que sur 360/789 lignes (le reste tombe en NEUTRAL par tcb faible ou WATCH implicite) ; TCconf est quasi parfaitement collinéaire à TCscore donc non testable indépendamment. EXPIRED compte close_r comme result_r (86 cas) ; 40 PENDING_MORE_BARS exclus. R brut sans coûts de spread différenciés par paire.

---

## Dimension « Biais H4 (htf_bias) »

### [forte] Prior contra confirmé au chiffre près mais mal calibré : le contre-biais est perdant vs 0, PAS significativement pire que l'aligné (lui aussi négatif)

**Chiffres** : CONTRA n=180, sum -35.95R, avg -0.1997R, PF 0.677, win 34.4%, t=-2.47 vs 0 ; ALIGNED n=204, avg -0.0529R, PF 0.908, t=-0.65 ; Welch CONTRA vs ALIGNED t=-1.28 (NS). Avant 09/07 seulement : Welch t=-2.49 (n=82 vs 119)

**Actionnable** : Le contra seul est un mauvais critère de porte : il faut regarder AVEC quoi il se croise (TC, symbole, famille), pas le bloquer en bloc

**Vérification adverse — AJUSTE** : Chiffres exacts recalculés : CONTRA n=180, sum -35.95R, avg -0.1997, PF 0.677, win 34.4%, t=-2.47 (p=0.0145) ; ALIGNED n=204, avg -0.0529, PF 0.908, t=-0.65 ; Welch t=-1.283 p=0.200 (NS) ; pre-09/07 Welch t=-2.495 p=0.013 (n=82 vs 119). MAIS la non-significativité globale est un artefact du seul jour 09/07 : en l'excluant, CONTRA n=140 avg -0.4652 vs ALIGNED n=189 avg -0.0291, Welch t=-3.74 p=0.0002 — le contra EST significativement pire que l'aligné hors ce jour. La calibration 'pas pire que l'aligné' ne tient qu'en incluant la journée de retournement.

### [moyenne] LA réponse pour la porte d'exécution : quand TC est aligné, le contre-biais H4 n'est PLUS toxique — il est même positif

**Chiffres** : TC_ALIGNED & CONTRA : n=35, sum +10.03R, avg +0.287R, PF 1.704, win 57.1%, t=+1.44 ; sans le jour 09/07 : n=20, avg -0.091R, PF 0.851 (neutre, pas toxique). Et retirer les contra de TC_ALIGNED DÉGRADE la poche : TC_ALIGNED global PF 1.491 (n=115, t=1.99) vs TC_ALIGNED sans contra PF 1.408 (n=80)

**Actionnable** : NE PAS ajouter de veto htf_bias par-dessus la porte TC_ALIGNED : ça coûterait ~+10R et abaisserait le PF de la poche. n=35, à re-mesurer, mais aucun signe de toxicité

**Vérification adverse — AJUSTE** : Chiffres exacts : TC_ALIGNED & CONTRA n=35 (<30 à peine dépassé), sum +10.03R, avg +0.2866, PF 1.704, win 57.1%, t=1.44 (p=0.159, NS) ; sans 09/07 n=20, avg -0.0912, PF 0.851 ; TC_ALIGNED global PF 1.491 (n=115, t=1.99) vs sans contra PF 1.408 (n=80). MAIS le 'positif' vient entièrement du 09/07 : ce seul jour = 15 trades, +11.86R, soit plus que le total (+10.03R) ; hors 09/07 la poche est négative (-1.82R/20). Le t=1.44 est NS et l'écart PF 1.491 vs 1.408 est trivial et porté par le même jour. Verdict soutenable : 'pas toxique' (neutre) oui ; 'même positif' et 'LA réponse' = surinterprétation d'un n=35 dominé par une journée.

### [moyenne] Le vrai poison est le DOUBLE contra (contre-biais H4 ET TC opposé au trade) : quasi tout perd, stable sur les deux périodes

**Chiffres** : TC_CONTRA & CONTRA : n=33, sum -20.78R, avg -0.630R, PF 0.210, win 15.2%, t=-4.59. Avant 09/07 : avg -0.576 (n=17, t=-3.19) ; après : avg -0.687 (n=16, t=-3.22). EURUSD 0/6, USDJPY 0/2, USDCHF 0/3, NZD 0/2 gagnants

**Actionnable** : Candidat n°1 de veto d'exécution : bloquer les signaux où htf_bias ET TCbias(|>=0.5|) sont tous deux opposés au sens — économie mesurée ~21R sur 33 trades, cohérente dans le temps (n=33, à confirmer)

**Vérification adverse — CONFIRME** : Recalculé exactement : n=33, sum -20.78R, avg -0.6298, PF 0.210, win 15.2%, t=-4.59 (p=0.0001). Pre-09/07 : n=17, avg -0.5757, t=-3.19 ; >=09/07 : n=16, avg -0.6874, t=-3.22 ; même 10/07->fin seul : n=15, avg -0.6665, t=-2.93. EURUSD 0/6, USDJPY 0/2, USDCHF 0/3, NZDUSD 0/2 gagnants — exact. Seule nuance : USDCAD 3/5 gagnants (+0.51R) et GBPUSD +0.32R, donc 'quasi tout' plutôt que 'tout' ; n=33 reste petit mais l'effet est le plus fort et le plus stable du tableau. Aucun angle de réfutation trouvé.

### [forte] La toxicité du contra est concentrée sur les MÉTAUX ; hors métaux le contra n'est plus significatif

**Chiffres** : XAUUSD contra : n=18, -15.70R, avg -0.872, 0% win, t=-12.25 ; XAGUSD contra : n=15, -11.04R, avg -0.736, PF 0.151. Métaux = 74% de la perte contra totale (-26.74R sur -35.95R). Contra hors métaux : n=147, avg -0.063R, PF 0.889, t=-0.67 (NS). Ces contra métaux sont presque tous TC_NEUTRAL (XAU 15/18, XAG 15/15)

**Actionnable** : Veto ciblé « contra sur XAU/XAG » (jamais couvert par la porte TC car TC neutre dessus) : économie ~27R/33 trades — bien plus efficace qu'un veto contra global

**Vérification adverse — REFUTE** : Les chiffres bruts sont exacts (XAUUSD contra n=18, -15.70R, avg -0.872, 0% win, t=-12.25 ; XAGUSD n=15, -11.04R, PF 0.151 ; métaux = -26.74R soit 74.4% de -35.95R ; hors métaux n=147, avg -0.0626, PF 0.889, t=-0.67 NS ; TC_NEUTRAL XAU 15/18, XAG 15/15 — tout confirmé, n<30 pour chaque métal). MAIS la CONCLUSION est réfutée par l'exclusion du 09/07 que la conclusion 'stabilité temporelle' de la même étude impose : hors 09/07, contra hors métaux = n=114, sum -40.58R, avg -0.356, PF 0.477, t=-3.73 (très significatif), et les métaux ne pèsent plus que 37.7% de la perte (-24.54R sur -65.13R). La 'non-significativité hors métaux' est un artefact du jour de retournement (+31.4R hors métaux ce jour-là), pas une concentration réelle sur les métaux. Les métaux sont bien les pires (avg -0.944 hors 09/07) mais la toxicité est large.

### [forte] Stabilité temporelle : le contra est toxique de façon stable SAUF le seul jour 09/07 (journée de retournement) qui fabrique l'illusion d'une guérison

**Chiffres** : Avant 09/07 : n=82, avg -0.476R, PF 0.334, t=-4.68 ; jour 09/07 seul : n=40, +29.18R, avg +0.729, PF 4.35, win 72.5% ; du 10/07 à la fin : n=58, -26.10R, avg -0.450, PF 0.407, t=-3.40. Le split naïf avant/après 09/07 donnait contra « redevenu neutre » (+0.031, n=98) — entièrement dû à ce seul jour

**Actionnable** : Ne pas conclure « le contra s'est réparé le 09/07 » (contrairement au pattern SCALP) ; hors jour de retournement il perd ~-0.46R/trade des deux côtés de la date

**Vérification adverse — CONFIRME** : Recalculé exactement : avant 09/07 n=82, avg -0.4759, PF 0.334, t=-4.68 ; jour 09/07 seul n=40, +29.18R, avg +0.7294, PF 4.354, win 72.5% ; 10/07->fin n=58, -26.10R, avg -0.4501, PF 0.407, t=-3.40. Split naïf >=09/07 : avg +0.0314 (n=98, PF 1.058) — la 'guérison' disparaît dès qu'on isole le jour. Les deux périodes hors 09/07 sont quasi identiques (-0.476 vs -0.450). C'est la conclusion la plus robuste du lot et elle invalide mécaniquement les lectures 'métaux' (C4) et 'SCALP neutre' (C6).

### [moyenne] Par famille : contra toxique pour MEANREV et TREND, neutre pour SCALP

**Chiffres** : MEANREV contra : n=23, -13.23R, avg -0.575, t=-3.11 (vs MEANREV aligné +9.51R/8, n<30) ; TREND contra : n=49, -14.68R, avg -0.300, t=-2.07 ; CHOCH contra : n=24, -6.54R, avg -0.273, t=-1.34 (n<30) ; SCALP contra : n=84, -1.49R, avg -0.018, PF 0.968 (neutre)

**Actionnable** : Si veto contra par famille : MEANREV d'abord (contredire un biais H4 en mean-reversion = -0.58R/trade), TREND ensuite ; inutile sur SCALP

**Vérification adverse — AJUSTE** : Chiffres exacts : MEANREV contra n=23, -13.23R, avg -0.5754, t=-3.11 (n<30 ; aligné +9.51R/8, n<30) ; TREND n=49, -14.68R, avg -0.2996, t=-2.07 ; CHOCH n=24, -6.54R, avg -0.2727, t=-1.34 (n<30) ; SCALP n=84, -1.49R, avg -0.0177, PF 0.968. MAIS 'SCALP neutre' est le même artefact 09/07 : SCALP contra hors 09/07 = n=60, -22.52R, avg -0.3754, PF 0.469, t=-2.74 (toxique) ; le jour 09/07 seul = n=24, +21.03R, avg +0.876. Le contra est donc toxique pour TOUTES les familles hors journée de retournement ; l'ordre de sévérité (MEANREV pire) tient.

### [forte] Asymétrie BUY/SELL globale = artefact de période, pas un effet direction réel

**Chiffres** : Global : SELL avg -0.159R (n=318, t=-2.54) vs BUY -0.061R (n=431, t=-1.12). Mais NA+SELL W27 (avant que htf_bias soit loggé) = -28.0R sur 133 trades. Sur la période où htf_bias existe (dès 06/07) : BUY avg -0.1152 (n=240) vs SELL -0.1170 (n=177) — identiques. Dans le contra : DOWN+BUY -0.249 (n=111, t=-2.43) pire que UP+SELL -0.121 (n=69, t=-0.91)

**Actionnable** : Rien sur BUY/SELL en soi ; la faiblesse SELL est un effet semaine W27. Si on pondère le contra, DOWN+BUY est le côté le plus sale

**Vérification adverse — CONFIRME** : Recalculé exactement : SELL global avg -0.1593 (n=318, t=-2.54) vs BUY -0.0611 (n=431, t=-1.12) ; n résolus total 749. NA+SELL W27 (avant loggage htf_bias, 1er log 06/07 02:19) = -28.0R sur 133 trades — exact. Sur les lignes où htf_bias est loggé : BUY avg -0.1152 (n=240) vs SELL -0.1170 (n=177) — identiques, exact. DOWN+BUY -0.2489 (n=111, t=-2.43) vs UP+SELL -0.1207 (n=69, t=-0.91) — exact, mais noter que la différence DOWN+BUY vs UP+SELL n'est elle-même pas significative (Welch t=-0.77, p=0.45) : 'pire' n'est que descriptif. La conclusion principale (artefact de période) tient.

### [faible] FLAT explicite : trop petit pour conclure, mais FLAT+SELL est le pire combo brut du tableau

**Chiffres** : FLAT+BUY : n=21, +7.33R, avg +0.349, PF 1.81 (n<30) ; FLAT+SELL : n=12, -8.93R, avg -0.744, PF 0.144, win 8.3% (n<30). NA (non loggé, W26-W27) : NA+BUY +1.32R/191 ; NA+SELL -29.94R/141

**Actionnable** : Rien pour l'instant (n<30 des deux côtés) ; à surveiller quand le volume FLAT grossira

**Vérification adverse — CONFIRME** : Recalculé exactement : FLAT+BUY n=21, +7.33R, avg +0.349, PF 1.814 (n<30) ; FLAT+SELL n=12, -8.93R, avg -0.7445, PF 0.144, win 8.3%, t=-3.56 (n<30) ; NA+BUY +1.32R/191 ; NA+SELL -29.94R/141 (avg -0.212, t=-2.30). FLAT+SELL est bien le pire combo htf_bias×dir brut (vs DOWN+BUY -0.249, UP+SELL -0.121, DOWN+SELL -0.036, UP+BUY -0.068). Les réserves n<30 sont correctement annoncées dans la conclusion elle-même. Intégrité données vérifiée : 40 PENDING_MORE_BARS portent un result_r mais sont bien exclus des 749 résolus ; 0 doublon signal_id ; EXPIRED result_r=close_r partout.

**Caveats de la dimension** : 1) htf_bias n'est loggé que depuis le 06/07 02:19 (457/789 lignes) : toute la dimension CONTRA/ALIGNED repose sur ~8 jours ; les 332 lignes NA (W26-W27, dont NA+SELL -29.94R) sont un artefact de logging, pas un régime FLAT. 2) Signaux groupés (10 paires, mêmes heures) : les trades d'un même jour sont corrélés, les t-stats sont optimistes (le 09/07, 40 trades contra gagnent quasi tous ensemble — c'est ~1 observation de marché, pas 40). 3) Le rebond contra du 09/07 est partiellement confondu avec le fix SCALP du même jour (24 des 40 contra du 09/07 sont SCALP, +21.03R) — mais CHOCH (+3.04/5) et TREND (+5.11/11) contra ont aussi gagné ce jour-là : c'est surtout un jour de retournement. 4) Cellules clés sous-échantillonnées : TC_ALIGNED&CONTRA n=35, TC_CONTRA&CONTRA n=33, FLAT+BUY n=21, FLAT+SELL n=12, MEANREV aligné n=8 — tout n<30 signalé. 5) EXPIRED (86) porte close_r comme result_r conformément à la consigne ; 40 PENDING_MORE_BARS exclus. 6) TC_ALIGNED global recoupe exactement le prior (PF 1.491, n=115) — validation croisée du parsing. 7) setup_family absent sur 324 lignes (période pré-06/07) : les coupes par famille ne couvrent que la période récente.

---

## Dimension « Familles de setup »

### [forte] Aucune famille n'est positive en brut sur la fenêtre ; TREND est la pire, CHOCH la moins mauvaise

**Chiffres** : CHOCH -1.88R/44 (PF 0.92, win 40.9%) ; SCALP -11.05R/190 (PF 0.90) ; MEANREV -3.65R/34 (PF 0.82) ; TREND -22.26R/157 (PF 0.76, win 36.9%) ; sans_tag (pré-v2, 06/28-07/05) -38.12R/324 (PF 0.80). Total résolus 749, sum -77.0R

**Actionnable** : Aucune famille ne mérite promotion en l'état ; l'edge éventuel est dans des sous-ensembles (TC-aligné, sessions), pas dans la famille brute

**Vérification adverse — CONFIRME** : Recalcul independant sur resolus (TP_HIT/SL_HIT/EXPIRED, aucun BOTH_HIT_SAME_BAR ; 40 PENDING_MORE_BARS exclus, repartis 15 SCALP/14 TREND/6 MEANREV/5 CHOCH donc pas de biais d'exclusion) : total n=749 sum=-76.97R. CHOCH -1.88R/44 (PF 0.924, win 40.9%) ; SCALP -11.05R/190 (PF 0.900) ; MEANREV -3.65R/34 (PF 0.823) ; TREND -22.26R/157 (PF 0.764, win 36.9%) ; sans_tag -38.12R/324 (PF 0.800). Tous les chiffres annonces sont exacts. EXPIRED porte bien close_r=result_r (verifie). Seule imprecision mineure : sans_tag court du 06/28 au 07/10 (1 signal le 10/07), pas seulement 06/28-07/05 (323/324 avant le 05/07 inclus). Par PF, TREND est bien la pire des familles taguees et CHOCH la moins mauvaise ; en avg/trade CHOCH -0.043 > SCALP -0.058 > MEANREV -0.108 > TREND -0.142. n<30 seulement pour aucune famille sauf MEANREV n=34 limite.

### [forte] CONTREDIT LE PRIOR : le redressement SCALP 'après 09/07' est l'artefact d'UN seul jour (09/07, journée tendance USD) ; hors ce jour SCALP reste perdant

**Chiffres** : Prior reproduit exactement : avant 09/07 -25.63R/82 (PF 0.535, win 28%) vs après +14.58R/108 (PF 1.265). Mais 09/07 seul = +20.24R/37 (PF 2.71, win 64.9%, 26 BUY/11 SELL, gains AUD/EUR/GBP/NZD/CAD/CHF) ; du 10/07 au 14/07 SCALP = -5.66R/71 (PF 0.87, win 38%)

**Actionnable** : Ne pas conclure à un fix SCALP au 09/07 : pas de changement de régime durable, retirer 09/07 de toute validation ; SCALP brut reste négatif

**Vérification adverse — CONFIRME** : Reproduit exactement : SCALP avant 09/07 = -25.63R/82 (PF 0.535, win 28.0%) ; >=09/07 = +14.58R/108 (PF 1.265, win 47.2%). Le 09/07 seul = +20.24R/37 (PF 2.709, win 64.9%, 26 BUY / 11 SELL) ; gains par symbole : AUDUSD +6.80, EURUSD +4.48, USDCAD +3.50, NZDUSD +3.00, USDCHF +2.41, GBPUSD +2.21 (pertes JPY/XAG/XAU) — coherent avec une journee directionnelle USD. Du 10/07 au 14/07 : -5.66R/71 (PF 0.869, win 38.0%). SCALP HORS 09/07 sur toute la fenetre : -31.29R/153 (PF 0.682, win 32.7%). La refutation du prior est fondee : le '+14.6R apres' vient a 139% d'un seul jour ; n=37 pour ce jour (<30 non, mais concentre sur 1 seule journee = 1 observation de regime).

### [moyenne] SCALP TC-ALIGNED est positif et c'est le sous-ensemble le plus robuste de l'étude : il survit au retrait du jour faste et aux deux périodes

**Chiffres** : +18.36R/44 (PF 2.13, win 61.4%, sd 1.20) ; avant 09/07 +6.54R/21 (PF 1.71) ; après +11.82R/23 (PF 2.69) ; HORS 09/07 +11.79R/32 (PF 1.89, win 56.2%, 5 jours positifs sur 6)

**Actionnable** : Oui, SCALP TC-aligné est positif — candidat #1 à forward-tester isolément ; n=44 (<50) et sous-périodes n<30, à confirmer sur plus de volume

**Vérification adverse — AJUSTE** : Chiffres R tous exacts : SCALP ALIGNED +18.36R/44 (PF 2.128, win 61.4%, sd 1.20) ; avant 09/07 +6.54R/21 (PF 1.705) ; apres +11.82R/23 (PF 2.689) ; HORS 09/07 +11.79R/32 (PF 1.888, win 56.2%, sd 1.28). MAIS le comptage de jours est faux : hors 09/07 il y a 5 jours de trading distincts, dont 4 positifs (06/07 +5.72, 07/07 -2.27, 08/07 +3.09, 10/07 +1.90, 13/07 +3.35) — pas '5 sur 6'. Attention aussi aux effectifs : n=44 total mais sous-periodes n=21/23/32, toutes <30 sauf hors-09/07 a 32 limite ; avec sd~1.2-1.3 l'avg +0.37 hors 09/07 reste fragile (t approx 1.6). Directionnellement la conclusion tient, le detail 5/6 jours est a corriger en 4/5.

### [moyenne] L'edge TC ALIGNED global (prior PF 1.49 n=115 confirmé au chiffre près) NE survit PAS dans toutes les familles : concentré dans SCALP, absent voire négatif dans TREND et CHOCH

**Chiffres** : Global ALIGNED +24.83R/115 (PF 1.491, win 53.0%) — prior exact. Par famille : SCALP +18.36R/44 (PF 2.13) ; sans_tag +5.77R/33 (PF 1.38) ; TREND -0.55R/31 (PF 0.97) et hors 09/07 -8.73R/24 (PF 0.45) ; CHOCH -1.75R/5 ; MEANREV +3.00R/2 (n négligeable). ALIGNED global hors 09/07 tombe à +10.09R/96 (PF 1.21)

**Actionnable** : Ne pas appliquer de boost TC uniforme : conditionner l'usage du TC-aligné à la famille (SCALP oui, TREND/CHOCH non prouvé, plutôt négatif)

**Vérification adverse — CONFIRME** : Regle d'alignement reproduite (|TCbias|>=0.5, sens ; 0 TCbias manquant sur les resolus). Global ALIGNED +24.83R/115 (PF 1.491, win 53.0%) — prior reproduit au chiffre pres. Par famille : SCALP +18.36R/44 (PF 2.128) ; sans_tag +5.77R/33 (PF 1.379) ; TREND -0.55R/31 (PF 0.965, win 45.2%) et hors 09/07 -8.73R/24 (PF 0.448, win 29.2%, n<30) ; CHOCH -1.75R/5 (n<30, negligeable) ; MEANREV +3.00R/2 (n negligeable). ALIGNED global hors 09/07 = +10.09R/96 (PF 1.212, win 46.9%). Tous les chiffres annonces exacts. Nuance : SCALP (44) + sans_tag (33) portent 24.13R des 24.83R ; TREND ALIGNED n'est negatif franc que hors 09/07 (sur n=24).

### [forte] TC CONTRA est toxique dans TOUTES les familles sans exception

**Chiffres** : Global -31.02R/75 (PF 0.42, win 22.7%) ; SCALP -7.36R/26 (PF 0.59) ; TREND -8.23R/15 (PF 0.20) ; sans_tag -10.91R/24 (PF 0.41) ; CHOCH -2.90R/7 ; MEANREV -1.62R/3

**Actionnable** : Veto ou malus fort sur CONTRA quelle que soit la famille — c'est le filtre négatif le plus consistant de la dimension

**Vérification adverse — CONFIRME** : Global CONTRA -31.02R/75 (PF 0.417, win 22.7%, avg -0.414, sd 0.98) — exact. Par famille : SCALP -7.36R/26 (PF 0.588) ; TREND -8.23R/15 (PF 0.203) ; sans_tag -10.91R/24 (PF 0.408) ; CHOCH -2.90R/7 (PF 0.421) ; MEANREV -1.62R/3 (PF 0.00, 0 gagnant). Tous exacts. Reserve statistique honnete : chaque cellule famille est n<30 (26/15/24/7/3), mais le signe est unanime sur 5 familles sur 5 et le global n=75 est net (avg -0.41R, t approx -3.7). Aucune refutation trouvee.

### [moyenne] Famille x session : TREND-London est la pire poche de tout le dataset ; TREND-Asia est la seule poche TREND positive (portée par USDJPY)

**Chiffres** : TREND-London -21.97R/35 (PF 0.196, win 14.3%) ; TREND-Asia +13.24R/54 (PF 1.53, win 53.7%), dont USDJPY +12.27R/12 (PF 7.1). SCALP-London -15.20R/42 (PF 0.50) mais l'hémorragie est pré-09/07 (-14.55R/21 avant vs -0.65R/21 après). Sydney : CHOCH+MEANREV = 8 trades, 8 SL (-8.00R)

**Actionnable** : Couper ou pénaliser TREND pendant London ; TREND-Asia à surveiller (concentration USDJPY = fragile) ; éviter CHOCH/MEANREV en Sydney (n=8, indicatif)

**Vérification adverse — CONFIRME** : Precision de nommage : la session s'appelle 'Asia_Sydney_Tokyo' dans le CSV (distincte des labels 'Sydney' et 'Tokyo'). TREND-London -21.97R/35 (PF 0.196, win 14.3%, avg -0.628) — exact, et c'est bien la pire poche famille-x-session en somme (2e : sans_tag-Overlap -19.81R/75, mais avg -0.26 seulement) et la pire en avg parmi les poches n>=30. TREND-Asia_Sydney_Tokyo +13.24R/54 (PF 1.529, win 53.7%) — exact, seule cellule TREND positive (NY -8.24/36, Overlap -2.79/17, Sydney -1.50/4, Tokyo -0.99/11 toutes negatives) ; USDJPY y fait +12.27R/12 (PF 7.13, win 83.3%) soit 93% de la poche — 'portee par USDJPY' confirme mais n=12 <30. SCALP-London -15.20R/42 (PF 0.498) exact ; avant 09/07 -14.55R/21 vs apres -0.65R/21 exact (n=21 chacun, <30). Sydney CHOCH+MEANREV : 8 trades, 8 SL_HIT, -8.00R exact (n=8, <30).

### [moyenne] AUTO_FB (fallback) ne dégrade PAS la qualité vs setup direct — il fait même mieux ; le CHOCH direct est asymétrique DN>UP

**Chiffres** : AUTO_FB -0.0695R/350 (PF 0.88) vs DIRECT -0.1936R/75 (PF 0.68). TREND_BREAKOUT direct -8.79R/34 (PF 0.56) vs AUTO_FB_TREND -13.47R/123 (PF 0.82, avg -0.11). CHOCH direct : CHOCH_DN +5.32R/19 (PF 1.59, win 52.6%) vs CHOCH_UP -9.04R/20 (PF 0.39, win 20%)

**Actionnable** : Pas de raison de sous-pondérer les signaux AUTO_FB ; l'asymétrie CHOCH DN/UP (n<30 chacun) reflète probablement le régime directionnel de la fenêtre, ne pas coder de biais SELL dessus

**Vérification adverse — CONFIRME** : Piege de cle detecte : ces tags ne sont PAS dans setup_family (qui ne contient que SCALP/TREND/CHOCH/MEANREV) mais dans setup_reason= — recalcul fait sur cette cle. AUTO_FB* : n=350, avg -0.0695R (PF 0.881, win 39.1%) vs DIRECT n=75, avg -0.1936R (PF 0.683, win 33.3%) — exacts. TREND_BREAKOUT direct -8.79R/34 (PF 0.563) vs AUTO_FB_TREND -13.47R/123 (PF 0.818, avg -0.110) — exacts. CHOCH_DN direct +5.32R/19 (PF 1.591, win 52.6%) vs CHOCH_UP direct -9.04R/20 (PF 0.385, win 20.0%) — exacts. Reserves : DIRECT n=75 et CHOCH_DN/UP n=19/20 (<30) ; l'ecart AUTO_FB vs DIRECT (-0.07 vs -0.19, sd~1.13) n'est pas statistiquement significatif (t approx 0.9) — 'ne degrade pas' est defendable, 'fait mieux' est directionnel seulement.

### [moyenne] Le prior contre-biais H4 (-0.20R) tient dans les familles directionnelles (CHOCH/MEANREV/TREND) mais PAS dans SCALP, où il est quasi nul

**Chiffres** : SCALP contre-biais -0.0177R/84 (PF 0.97) vs avec-biais -0.1324R/91 (PF 0.78) — le contre fait MIEUX que l'avec dans SCALP. CHOCH contre -0.273R/24 ; MEANREV contre -0.575R/23 (PF 0.27) ; TREND contre -0.300R/49. MEANREV avec-biais +9.51R/8 (avg +1.19, n minuscule)

**Actionnable** : Si un filtre contre-biais H4 est déployé, l'appliquer aux familles structurelles/directionnelles seulement, pas au SCALP momentum

**Vérification adverse — CONFIRME** : Prior global reproduit exactement : contre-biais (DOWN+BUY ou UP+SELL) n=180, sum -35.95R, avg -0.1997R. Par famille : SCALP contre -1.49R/84 (avg -0.0177, PF 0.968) vs SCALP avec-biais -12.05R/91 (avg -0.1324, PF 0.783) — le contre fait effectivement MIEUX que l'avec dans SCALP, chiffres exacts. CHOCH contre -6.54R/24 (avg -0.273, n<30) ; MEANREV contre -13.23R/23 (avg -0.575, PF 0.272, n<30) ; TREND contre -14.68R/49 (avg -0.300). MEANREV avec-biais +9.51R/8 (avg +1.189, PF 10.5) — n=8 minuscule comme annonce. Note adverse : dans SCALP l'ecart contre/avec (-0.018 vs -0.132, sd~1.15) n'est pas significatif (t approx 0.66) ; la conclusion 'quasi nul dans SCALP' est correcte mais ne prouve pas une inversion. htf_bias manquant/NA sur 332 resolus (sans_tag surtout) — exclus des deux groupes, coherent avec n=180.

**Caveats de la dimension** : (1) setup_family n'existe que depuis le 06/07 (v2.x) : les 324 signaux 'sans_tag' couvrent 28/06→05/07, donc l'analyse par famille ne porte que sur ~9 jours et 425 signaux résolus tagués — fenêtre très courte, aucune valeur OOS. (2) Un seul jour (09/07, forte tendance pro-USD) pèse ~+20R et bascule plusieurs agrégats (SCALP après, ALIGNED global) ; toute conclusion doit être vérifiée hors ce jour, ce qui a été fait ici. (3) Cellules à n faible partout : CHOCH ALIGNED n=5, MEANREV ALIGNED n=2, CHOCH_DN/UP n=19/20, sous-périodes SCALP ALIGNED n=21/23, TREND-Asia porté par 12 trades USDJPY — indicatif seulement, n<30 signalé. (4) Signaux shadow non exécutés : pas de slippage/coût réel déduit ; EXPIRED compte close_r comme result_r (86 cas). (5) Le champ tf vaut PERIOD_H1 pour les 10 symboles y compris BTCUSD/XAGUSD, contrairement à l'énoncé (H4) — soit le log tf est erroné, soit l'énoncé ; n'affecte pas les calculs en R. (6) Comparaisons multiples nombreuses sans correction statistique : les poches extrêmes (TREND-London PF 0.196, Sydney 8/8 SL) peuvent être du bruit de sélection. Scripts : C:/Users/hp/AppData/Local/Temp/claude/C--Users-hp-Documents-PROJET-ULTME/be24203e-38f9-4287-aed2-ff7c5da09bdb/scratchpad/etude_work/setup_family.py et setup_family_followup.py

---

## Dimension « Sessions / heures / jours »

### [forte] Seule la session Asia_Sydney_Tokyo (23h-05h serveur) est positive ; Sydney (21-22h) est toxique et ce n'est pas que le dimanche

**Chiffres** : Asia +12.09R, n=241, avg +0.050, PF 1.094 | Sydney -19.94R, n=45, avg -0.443, PF 0.389, win 24.4% ; Sydney hors dimanche reste -11.10R, n=31, avg -0.358 | h22 négative 8 jours sur 10 (-13.05R, n=28)

**Actionnable** : Couper ou diviser le risque sur les entrées 21-22h (réouverture Sydney) ; c'est structurel, pas un artefact d'un seul jour

**Vérification adverse — CONFIRME** : Recalcul independant sur 749 resolus (statuts TP/SL/EXPIRED, 40 PENDING_MORE_BARS exclus) : Asia_Sydney_Tokyo +12.09R n=241 avg +0.0502 PF 1.094 win 44.8% — seule session a somme positive (London -33.18/167, NY -12.25/137, Overlap -18.70/129, Tokyo -4.99/30). Sydney = uniquement heures 21-22 : -19.94R n=45 avg -0.4430 PF 0.389 win 24.4% ; hors dimanche -11.10R n=31 avg -0.3579 PF 0.487 ; dimanche seul -8.84/14. h22 : -13.05R n=28 avg -0.4662, negative 8 jours sur 10 (recompte exact). Tous les chiffres annonces se reproduisent. Reserve : n=45/31/28 <50 (n=28 <30 pour h22) et l'avantage Asia est mince (avg +0.05, std 1.18) — le signe positif d'Asia tient a peu de choses, mais la toxicite Sydney est nette.

### [forte] Le bloc pré-Londres 07-09h est le pire bloc horaire et il est robuste (négatif avant ET après le drift du 09/07)

**Chiffres** : -28.85R, n=104, avg -0.277, PF 0.592, win 28.8% ; avant 09/07 : -0.247/79 ; après : -0.374/25 ; porté par SCALP (-0.880, n=19, PF 0.03) et TREND (-0.622, n=26, PF 0.19), CHoCH quasi neutre (-0.043, n=11)

**Actionnable** : Bloc 07-09h à éviter pour SCALP/TREND ; négatif 9 jours sur 13

**Vérification adverse — AJUSTE** : Les chiffres annonces sont exacts : 07-09h -28.85R n=104 avg -0.2774 PF 0.592 win 28.8% ; avant 09/07 -0.2469/79, apres -0.3739/25 (n=25 <30) ; SCALP -0.8799/19 PF 0.032, TREND -0.6220/26 PF 0.193, CHoCH -0.0425/11 (n=11, non significatif). La robustesse avant/apres est confirmee. MAIS 'pire bloc horaire' est REFUTE : le balayage des 24 blocs glissants de 3h montre que 11-13h est pire a la fois en somme (-33.90R n=78) et en moyenne (-0.4347 vs -0.2774), et 11-13h est lui aussi robuste (avant -0.4236/60, apres -0.4716/18). 07-09h est le pire en R total parmi... non, 2e pire en somme, 3e pire en avg. Conclusion a reformuler : 07-09h est UN mauvais bloc robuste, pas LE pire.

### [moyenne] Au sein du segment TC-ALIGNED, l'edge se concentre sur New York (16-20h) et survit au retrait du meilleur jour ; il est ABSENT en session London

**Chiffres** : ALIGNED global +24.83R, n=115, PF 1.49 (prior confirmé exactement). ALIGNED×NY : +20.71R, n=44, avg +0.471, PF 2.40, win 63.6%, positif 5/7 jours et 7/8 symboles ; sans le 09/07 : +14.72R, n=40, avg +0.368, PF 2.00 ; bloc 17-20h : +15.22R, n=29, avg +0.525, PF 2.60. ALIGNED×London : -3.20R, n=18, avg -0.178, PF 0.70 ; ALIGNED×07-09h : -5.06R, n=10 (2 gagnants/10)

**Actionnable** : Si on trade le filtre TC_ALIGNED, le fenêtrer : privilégier 16-20h (et Asie 00-06h : +6.90R, n=27, avg +0.256), ne PAS présumer l'edge en London ni en pré-Londres (n<30 sur ces poches)

**Vérification adverse — CONFIRME** : Regle ALIGNED reproduite independamment (|TCbias|>=0.5 + sens) : global +24.83R n=115 avg 0.2159 PF 1.491 win 53.0% — prior exact. ALIGNED x session NewYork : +20.71R n=44 avg 0.4707 PF 2.403 win 63.6%, positif 5/7 jours, 7/8 symboles (seul XAU -0.24) ; sans le 09/07 (= aussi le meilleur jour) : +14.72R n=40 avg 0.3680 PF 1.997 ; h17-20 +15.22R n=29 avg 0.5249 PF 2.60. ALIGNED x London : -3.20R n=18 avg -0.1775 PF 0.698 ; ALIGNED x 07-09h : -5.06R n=10, 2 gagnants — tout exact. Reserves adverses : (1) la session NewYork = exactement h16-20, donc 'NY' et '16-20h' sont le MEME echantillon, pas deux confirmations ; (2) n=18 (London) et n=10 (07-09h) <30 ; (3) l'Overlap London-NY (13-15h) ALIGNED est legerement positif (+2.24/16), donc 'absent en London' ne vaut que pour la session London stricte (08-12h serveur cote label).

### [forte] Les signaux de la même heure gagnent/perdent ENSEMBLE, y compris entre symboles différents : la corrélation de risque intra-heure est mesurée et réelle

**Chiffres** : 63.7% des paires intra-heure ont le même signe vs 52.7% attendu si indépendants (1371 paires) ; 63.2% entre symboles DIFFÉRENTS (1352 paires) ; 69/169 clusters ≥2 tous du même signe vs 42.3 attendus. 91.5% des signaux (722/789) arrivent en cluster ≥2, max 15 signaux la même heure ; en ALIGNED : 26/64 heures ont ≥2 signaux simultanés (max 6) ; std du R total d'un cluster ≥3 = 3.69R

**Actionnable** : Plafonner le risque PAR HEURE (ou par cluster), pas par trade : 6 positions alignées simultanées à 1% = ~6% de risque quasi corrélé

**Vérification adverse — CONFIRME** : Recompte combinatoire independant sur les resolus : 1371 paires intra-heure, 873 de meme signe = 63.7% vs 52.7% attendu sous independance (win global 38.3% -> p^2+(1-p)^2 = 0.527) ; symboles differents : 854/1352 = 63.2% ; clusters >=2 : 69/169 entierement du meme signe vs 42.3 attendus. 722/789 = 91.5% des signaux en cluster >=2, max 15/heure ; ALIGNED : 26/64 heures avec >=2 simultanes, max 6 ; std du R total des clusters >=3 (n=128) = 3.69R (avg -0.38R). Tous les chiffres se reproduisent exactement. Reserve : la baseline 'independance' utilise le win rate global — une partie de l'exces peut venir d'effets heure-du-jour/jour partages plutot que de correlation pure inter-symboles, mais l'implication risque (les R d'une heure s'additionnent, pas se diversifient) tient.

### [moyenne] Le dimanche (réouverture week-end) est perdant sur les 3 dimanches observés

**Chiffres** : -18.45R, n=35, avg -0.527, PF 0.317, win 22.9% ; par date : 28/06 -2.62R, 05/07 -3.99R, 12/07 -11.84R ; samedi (BTC seul) -3.15R, n=4

**Actionnable** : Suspendre les entrées du dimanche (et samedi BTC) ; n=35 sur 3 dimanches seulement, mais cohérent avec la toxicité 21-22h

**Vérification adverse — CONFIRME** : Dimanche : -18.45R n=35 avg -0.5270 PF 0.317 win 22.9% — exact. Par date : 28/06 -2.62R (n=7), 05/07 -3.99R (n=9), 12/07 -11.84R (n=19) — exact, 3/3 negatifs. Samedi (BTCUSDm seul) : -3.15R n=4, 0 gagnant. Reserves : n=35 total et seulement 3 dimanches ; le 12/07 porte 64% de la perte avec 54% des trades — le verdict 'perdant chaque dimanche' est vrai mais l'ampleur est tiree par un seul dimanche ; n<30 par dimanche individuel.

### [forte] CONTREDIT la lecture prior : zone_retest et sig_gap_bars ne sont PAS des flags interprétables — ils n'ont été loggés que du 06/07 au 08/07, la pire fenêtre de la période

**Chiffres** : 204 lignes toutes entre 06/07 02:51 et 08/07 20:00 (3 jours à -45.5R cumulés) ; zone_retest=Y -38.30R/150 (avg -0.255) et =N -19.63R/54 (avg -0.364) sont TOUS DEUX très négatifs vs NaN -0.035/545 ; sig_gap_bars se dégrade avec l'écart (<=1 : -0.229/91 ; 2-3 : -0.249/61 ; 4-8 : -0.390/44 ; 9-24 : -0.596/8) mais même confound

**Actionnable** : Ne rien décider sur zone_retest/sig_gap_bars : c'est un artefact de fenêtre de logging, pas un effet mesuré ; re-mesurer quand le logging couvrira ≥2 semaines

**Vérification adverse — CONFIRME** : Confirme independamment : les 204 lignes portant zone_retest/sig_gap_bars vont toutes du 2026-07-06 02:51 au 2026-07-08 20:00. Cette fenetre = -45.54R sur 223 resolus (avg -0.204) — les '3 jours a -45.5R' sont exacts. zone_retest=Y -38.30R/150 avg -0.2554 et =N -19.63R/54 avg -0.3635, tous deux tres negatifs, vs NaN (hors fenetre) -0.0349/545 : l'ecart Y/N (0.11R) est petit devant l'ecart fenetre/hors-fenetre (0.25R), donc le flag mesure la fenetre, pas un effet propre. Gradient sig_gap exact : <=1 -0.2285/91 ; 2-3 -0.2495/61 ; 4-8 -0.3898/44 ; 9-24 -0.5962/8 (n=8, inexploitable) — meme confound. Lecture prudente validee ; a re-mesurer quand le logging couvrira une periode neutre.

### [faible] Jeudi +39.4R est le seul jour de semaine positif, mais 2 jeudis seulement — dont le 09/07 (jour du changement de régime SCALP)

**Chiffres** : Jeudi +39.38R, n=120, PF 1.89, win 58.3% ; 02/07 : +10.99R/62 ; 09/07 : +28.39R/58 ; sans le 09/07 il reste +10.99R. Mardi pire jour : -36.18R, n=148, avg -0.245

**Actionnable** : Rien : 2 occurrences de jeudi, impossible de séparer effet-jour et effet-régime ; à re-regarder à 6+ semaines

**Vérification adverse — CONFIRME** : Jeudi : +39.38R n=120 avg 0.3281 PF 1.890 win 58.3% — exact ; seul jour positif (lundi -22.33/205, mardi -36.18/148 avg -0.2445 = pire, mercredi -23.94/122, vendredi -12.30/115, week-end negatif). Par date : 02/07 +10.99R/62, 09/07 +28.39R/58 ; sans le 09/07 il reste +10.99R n=62 PF 1.442 — exact. Reserves adverses : 2 jeudis seulement (2 observations du 'jour'), et le 09/07 est le jour du retournement SCALP — 72% du gain jeudi vient de ce seul jour ; 'jeudi' comme facteur calendaire n'est pas etabli, c'est surtout '2 bons jours dont un exceptionnel'.

### [moyenne] La densité de signaux d'un jour ne prédit rien ; whiplash=Y confirmé légèrement positif, et il est le MEILLEUR sous-segment ALIGNED

**Chiffres** : corr(n signaux/jour, avg_r/jour) = 0.033 (16 jours) ; jours denses -0.102 vs calmes -0.089. Whiplash=Y : +1.71R, n=104, avg +0.017, PF 1.03 vs N -0.124/320 (prior +1.7R/104 confirmé) ; ALIGNED×whiplash=Y : +12.22R, n=22, avg +0.555, PF 2.87 (n<30). flip_bars 0-2 : -0.050/332 ; 3-5 : -0.258/47

**Actionnable** : Ne pas throttler sur la densité journalière ; garder whiplash=Y comme candidat de confluence avec ALIGNED (à re-tester, n=22)

**Vérification adverse — AJUSTE** : Densite : corr(n signaux 789/jour, avg_r/jour) = +0.033 sur 16 jours — reproduit exactement (avec n resolus/jour : -0.025 ; dans tous les cas ~0, non predictif) ; denses -0.102 vs calmes -0.089 (mediane 61) — exact. Whiplash=Y : +1.71R n=104 avg 0.0165 PF 1.03 vs N -0.1236/320 — exact. ALIGNED x whiplash=Y : +12.22R n=22 avg 0.5553 PF 2.873 — exact et bien le meilleur avg parmi les sous-segments ALIGNED testes (h17-20 0.5249, NY 0.4707, Asia 0.2668), mais n=22 <30. flip_bars 0-2 -0.0497/332, 3-5 -0.2584/47 — exact. AJUSTEMENT adverse : whiplash n'est logge que du 06/07 au 14/07 (464 lignes) — meme famille de confound que zone_retest. Il s'en sort mieux : Y bat N dans les deux sous-fenetres (avant 09/07 : -0.0921/54 vs -0.2355/168 ; apres : +0.1338/50 vs -0.0000/152), donc l'effet relatif Y>N est robuste, MAIS le signe absolu positif de Y depend du post-09/07 et le flag n'a jamais ete observe hors de cette quinzaine. 'Confirme legerement positif' doit devenir 'Y>N robuste intra-fenetre, positivite absolue fragile'.

**Caveats de la dimension** : 16 jours seulement (dont 2 jeudis, 3 dimanches) : tout effet jour-de-semaine est fragile. Heures = temps serveur MT5 (non converti UTC). La corrélation intra-heure démontrée (finding 4) signifie que le n effectif de chaque bucket horaire/session est nettement inférieur au n nominal — les PF par heure isolée (n 20-50) sont indicatifs, pas décisionnels. Les poches négatives du segment ALIGNED (London n=18, 07-09h n=10, Sydney n=5) sont sous n=30 : signal d'alerte, pas preuve. zone_retest/sig_gap_bars : fenêtre de logging de 3 jours seulement (06-08/07), inutilisables tels quels. BTCUSD/XAGUSD en H4 se concentrent sur certaines heures et polluent partiellement les buckets (samedi = BTC seul). EXPIRED compté à close_r conformément à la consigne ; 40 PENDING exclus des sommes. Période inclut le drift SCALP du 09/07 : les splits avant/après ont été vérifiés pour les findings principaux (07-09h et ALIGNED×NY tiennent des deux côtés).

---

## Dimension « Plans d'entrée A/B/C/D »

### [forte] CONTRE-PRIOR : a perimetre constant (memes 204 signaux, 06-08/07), A est le PIRE plan — l'ordre du prior s'inverse en C > B > A

**Chiffres** : Par signal (cancelled=0, denom 204) : C -0.1080 (fills 138, avg/fill -0.1596, PF 0.743) > B -0.1827 (fills 173, avg/fill -0.2154, PF 0.667) > A -0.2840 (PF 0.563, win 30.4%). Le prior 'A -0.103 > C -0.160 > B -0.215' comparait A global 16j a des B/C loggés seulement 3 jours (06-08/07), fenetre ou A sous-performe (-0.284 vs -0.103 global).

**Actionnable** : Ne plus citer 'A domine B/C' : sur leur fenetre commune les plans limites battent A. Prolonger le logging B/C (204 signaux = 3 jours seulement) avant tout choix definitif.

**Vérification adverse — CONFIRME** : Recalcule independamment : 204 signaux b_entry non-nuls, dates 2026.07.06 02:51 -> 2026.07.08 20:00, plan_exp=6h partout, zero statut non-resolu (A: 128 SL/48 TP/28 EXP tous resolus ; B: 173 filled + 31 cancelled = 204 ; C: 138 + 66 = 204 ; aucune fuite de result_r sur plans non resolus). Par signal (cancelled=0, denom 204) : C -0.1080 (avg/fill -0.1596, n=138, PF 0.743) > B -0.1827 (avg/fill -0.2154, n=173, PF 0.667) > A -0.2840 (n=204, PF 0.563, win 30.39%, std 1.044). L'explication du prior tient aussi : A global 16j = -0.1028 (n=749) mais A HORS fenetre plans = -0.0349 (n=545, PF 0.938) vs -0.2840 dans la fenetre — le prior comparait bien un A 16j a des B/C de 3 jours defavorables. Chiffres exacts au 4e decimal.

### [forte] Selection adverse des limites PROUVEE et massive — mais elle ne condamne pas B/C, le rabais de prix surcompense

**Chiffres** : A quand B FILLED : avg -0.3712, PF 0.474, win 26.6% (n=173) vs A quand B CANCELLED : avg +0.2030, PF 1.588, win 51.6% (n=31, limite). C encore plus net : A -0.5765 / PF 0.274 / win 18.1% (n=138 filled) vs +0.3277 / PF 1.934 / win 56.1% (n=66 cancelled). mfe_r de A : 1.436 (B annule) vs 1.136 (B rempli). Malgre cet ecart de -0.57R, B par signal (-0.183) reste meilleur que A (-0.284).

**Actionnable** : Le tri des fills est adverse (les limites ratent les meilleurs signaux) mais le rabais -0.19R/-0.39R paie plus qu'il ne coute. Piste : signal 'B annule a 6h' = proxy momentum positif (A avg +0.20, mais n=31).

**Vérification adverse — CONFIRME** : Recalcul exact : A quand B FILLED avg -0.3712, PF 0.474, win 26.59% (n=173) vs A quand B CANCELLED +0.2030, PF 1.588, win 51.61% (n=31 — sous 30 de peu, a traiter comme indicatif). C : A -0.5765 / PF 0.274 / win 18.12% (n=138) vs +0.3277 / PF 1.934 / win 56.06% (n=66). mfe_r de A : 1.4356 (B annule) vs 1.1362 (B rempli). Ecart conditionnel -0.5742R entre les deux populations, et pourtant B par signal (-0.1827) et C (-0.1080) > A (-0.2840) sur le meme denominateur 204. Les deux volets (selection adverse ET surcompensation) se verifient.

### [moyenne] Proxy D global (stop +0.35xATR) : bat A dans le scenario central, borne pessimiste = A — seul plan dont la borne optimiste passe au vert

**Chiffres** : Fill 79.4% (595/749). Par fill : opt +0.0055 (PF 1.010) / mid -0.0642 (PF 0.884) / pes -0.1339 (PF 0.779), std ~1.12-1.16. Par signal (nofill=0, n=749) : opt +0.0044 / mid -0.0510 / pes -0.1063 vs A -0.1028 (PF 0.825). OPT : TP 196 / SL 310 / EXP 89 ; PES : TP 163 / SL 351 / EXP 81 ; 33 cas ambigus TP-vs-SL font l'essentiel de l'intervalle. Sensibilite seuil : mid/signal -0.060 (0.10R), -0.051 (0.175R), -0.049 (0.25R), -0.068 (0.35R) = plateau, pas un artefact du seuil.

**Actionnable** : D merite le passage en shadow reel (v2.14 planD_entry deja prevu) pour lever l'ambiguite de sequencement que le retro ne peut pas trancher. Aucun plan ne rend le flux global positif.

**Vérification adverse — CONFIRME** : Reimplementation independante de la spec (fill si mfe_6h>=0.175R, TP 1.675R, SL 0.825R, bornes opt/pes sur l'ordre TP-vs-SL intra-fenetre, exp = r_24h-0.175) : fill 595/749 = 79.44%. Par fill : opt +0.0055 (PF 1.010, std 1.161) / mid -0.0642 (PF 0.884, std 1.106) / pes -0.1339 (PF 0.779, std 1.123). Par signal (n=749) : opt +0.0044 / mid -0.0510 / pes -0.1063 vs A -0.1028 (PF 0.825). OPT TP=196/SL=310/EXP=89 ; PES TP=163/SL=351/EXP=81 ; 33 cas ambigus TP-vs-SL qui expliquent 82.5R des 82.94R d'ecart opt-pes (99.5% — 'l'essentiel' est meme sous-vendu). Sensibilite mid/signal : -0.0601 (0.10R), -0.0510 (0.175R), -0.0491 (0.25R), -0.0677 (0.35R) = plateau confirme. Seule nuance : la borne pessimiste (-0.1063) est marginalement PIRE que A (-0.1028), pas strictement egale — l'ecart 0.0035R est negligeable et ne change pas la conclusion.

### [moyenne] Le non-fill de D est un filtre d'abandon temps-reel : sans +0.175R de MFE en 6h, A est quasi condamne

**Chiffres** : Signaux ou D ne remplit pas (mfe_6h<0.175) : n=154, A avg -0.8277, 89.0% SL_HIT, PF 0.082, win 8.4%. Signaux ou D remplit : A avg +0.0849, PF 1.168, win 46.1% (n=595). Partiellement tautologique (mfe conditionne le resultat) mais la condition est observable a t+6h, avant la resolution de A (bars_to_hit mediane bien au-dela).

**Actionnable** : Tester en demo une regle 'annuler/fermer A si MFE<0.175R apres 6h' — c'est la partie du signal D exploitable sans ordre stop.

**Vérification adverse — AJUSTE** : Les chiffres sont exacts : NOFILL n=154, A avg -0.8277 (std 0.556), SL_HIT 88.96% (137/154), PF 0.082, win 8.44% ; FILLED n=595, A +0.0849, PF 1.168, win 46.05%. MAIS la defense d'observabilite est refutee sur un point cle : bars_to_hit est en MINUTES, et parmi les NOFILL, la mediane de resolution est 239 min (< 6h), pas 'bien au-dela'. 95 des 143 NOFILL avec bars_to_hit (66.4%), tous SL_HIT, soit -95R des -127.5R totaux, sont DEJA resolus avant t+6h : un abandon decide a t+6h n'en sauve aucun. La valeur exploitable a t+6h se limite aux ~59 signaux restants (~-32.5R). Le diagnostic 'quasi condamne' est vrai ; l'usage comme filtre d'abandon A t+6h ne capture qu'environ un quart de la perte affichee (une regle continue 'stop-si-jamais-+0.175R' resterait partiellement tautologique). Mediane 414 min citee = tous resolus confondus, pas le sous-groupe pertinent.

### [moyenne] TC-ALIGNED : D est equivalent a A, pas meilleur — l'edge vient de l'alignement TC, pas du type d'entree

**Chiffres** : ALIGNED n=115 : A +0.2159, PF 1.491 (prior 1.49/115 confirme). D fill rate 84.3% (97 fills) ; par fill opt +0.2816 (PF 1.649) / mid +0.2300 (PF 1.53) / pes +0.1785 (PF 1.375) ; par signal opt 0.2375 / mid 0.1940 / pes 0.1506 — intervalle chevauche A. Stable sur les 2 sous-periodes (D/signal 0.082-0.160 puis 0.177-0.267). CONTRA : D n'assainit rien (A -0.4136 n=75 ; D mid/signal -0.29). NEUTRAL : D mid -0.069/signal vs A -0.127 (n=559).

**Actionnable** : Dans ALIGNED, garder A (plus simple, fill 100%). Le gain potentiel de D est concentre dans NEUTRAL, pas dans ALIGNED ; CONTRA reste a eviter quel que soit le plan.

**Vérification adverse — CONFIRME** : ALIGNED n=115 (regle |tcb|>=0.5 reappliquee par regex independante, repartition 115/75/559 identique) : A +0.2159, PF 1.491 — prior TC_ALIGNED PF~1.49 n=115 confirme au chiffre pres. D fill rate 84.3% (97 fills) ; par fill opt +0.2816 (PF 1.649) / mid +0.2300 (PF 1.530) / pes +0.1785 (PF 1.375) ; par signal opt 0.2375 / mid 0.1940 / pes 0.1506 — l'intervalle [0.151 ; 0.238] chevauche bien A (0.216). Sous-periodes : S1 D/signal 0.0823-0.1604 (n=32, petit), S2 0.1769-0.2673 (n=83). CONTRA : A -0.4136 (n=75), D mid/signal -0.2916 — D n'assainit pas. NEUTRAL n=559 : D mid/signal -0.0691 vs A -0.1266. Tout reproduit ; reserve d'usage : 97 fills et sous-periode S1 n=32 restent des echantillons modestes pour 'equivalence'.

### [forte] bars_to_fill n'a aucun pouvoir predictif exploitable sur le resultat des fills B/C

**Chiffres** : Spearman b_bars_to_fill~b_result_r = 0.081. Buckets B : <=15min -0.259 (n=80), 16-60min -0.414 (n=41), 1-3h -0.191 (n=39), 3-6h +0.607 (n=13, n<30). C non monotone : <=15min +0.088 (n=23), 16-60min -0.393 (n=47), 1-3h -0.215 (n=45), 3-6h +0.178 (n=23).

**Actionnable** : rien — le bucket B 3-6h positif est n=13 et non confirme par C ; ne pas construire de regle dessus.

**Vérification adverse — CONFIRME** : Spearman b_bars_to_fill~b_result_r = 0.0806 (n=173) — non significatif. Buckets B (avg R) : <=15min -0.2591 (n=80), 16-60min -0.4139 (n=41), 1-3h -0.1914 (n=39), 3-6h +0.6074 (n=13, n<30 comme annonce). C non monotone, Spearman 0.0356 (n=138) : <=15min +0.0882 (n=23), 16-60min -0.3932 (n=47), 1-3h -0.2148 (n=45), 3-6h +0.1779 (n=23) — trois buckets sur quatre sous n=30. Aucun bucket ne survivrait a une correction multiple ; pattern non monotone et incoherent entre B et C. Conclusion 'rien d'exploitable' solide.

### [faible] Sur la fenetre commune des 204, D bat A mais PERD contre B et C — la hierarchie D>limites n'est vraie qu'en global 16j ou B/C n'existent pas

**Chiffres** : 204 signaux : D par signal opt -0.1679 / mid -0.2263 / pes -0.2846 vs B -0.1827, C -0.1080, A -0.2840. Recouvrement fort : 131 des 162 D-fills ont aussi un B rempli. En global 16j, D mid -0.051 bat A -0.103, et D>=A sur chaque semaine (S1 : D mid -0.092 vs A -0.115 ; S2 : -0.020 vs -0.094).

**Actionnable** : Impossible de classer B vs D proprement : fenetres disjointes (B/C = 3 jours, D = retro 16j). Le logging simultane A/B/C/D en shadow est le seul arbitre.

**Vérification adverse — CONFIRME** : 204 resolus : D par signal opt -0.1679 / mid -0.2262 / pes -0.2846 (162 fills) vs B -0.1827, C -0.1080, A -0.2840. Au scenario central D (-0.2262) perd contre B et C, et bat A ; nuances aux bornes : en pes D (-0.2846) fait jeu egal avec A (-0.2840), en opt D (-0.1679) depasse marginalement B (-0.1827) mais jamais C. Recouvrement confirme : 131 des 162 D-fills ont aussi un B rempli — et en apparie sur ces 131, B -0.0412 (PF 0.928) ecrase D mid -0.3446 (PF 0.496), ce qui RENFORCE la claim. Global 16j : D mid -0.0510 vs A -0.1028, et D>=A sur chaque sous-periode (S1 : D mid/signal -0.0918 vs A -0.1149, n=323 ; S2 : -0.0200 vs -0.0935, n=426). Chiffres exacts, hierarchie contexte-dependante confirmee.

**Caveats de la dimension** : 1) Le proxy D est retrospectif a granularite fenetre (1/3/6/12/24h) : le sequencement TP-vs-SL intra-fenetre et le timing exact du fill sont inconnus — c'est ce qui cree l'intervalle opt/pes (33 cas ambigus sur 595 fills) ; seul un logging shadow reel (planD_entry v2.14) tranchera. 2) Aucun cout d'execution stop-order modelise : un stop remplit avec slippage adverse en momentum (contrairement aux limites B/C qui remplissent au mieux) — la borne optimiste de D est donc optimiste aussi sur les couts. 3) B/C ne sont loggés que sur 204 signaux = 3 jours (06-08/07), fenetre ou A fait -0.284 vs -0.103 global : toute comparaison A/B/C hors de ce perimetre (dont le prior fourni) est biaisee par la periode. 4) B CANCELLED n=31, buckets lents n=13-23 : sous ou a la limite de n=30. 5) D 'EXPIRED' = mark-to-market a 24h (r_24h-0.175), hypothese de sortie forcee. 6) Le filtre 'D non rempli => A perdant' est partiellement tautologique (mfe conditionne mecaniquement le resultat) meme s'il est observable en temps reel. 7) 40 signaux PENDING_MORE_BARS exclus ; 16 jours de données sur une seule fenetre de marche — aucun de ces chiffres n'est un OOS.

---

## Dimension « SMC : FVG, imbalance, OB, AMD, liquidité »

### [moyenne] fvg_near=Y est le facteur SMC le plus fort et il est ADDITIF a TC (discrimine aussi hors TC-aligne)

**Chiffres** : near=Y: n=74, +18.87R, avg +0.255, PF 1.56, win 51.4% vs near=N: n=351, -57.72R, avg -0.164, PF 0.73. Stable S1(06-09/07) avg +0.282 PF 1.66 (n=43) / S2(10-14/07) avg +0.218 PF 1.45 (n=31). ALIGNED&near=Y: +0.592, PF 2.86 (n=22) ; nonALIGNED&near=Y: +0.113, PF 1.22 (n=52) — positif dans les 2 zones TC = vrai signal, pas doublon. 7/10 paires positives.

**Actionnable** : Tag positif candidat #1 du bloc SMC pour scoring offline ; a confirmer 2-4 semaines de plus avant tout usage sizing

**Vérification adverse — AJUSTE** : Chiffres exacts reproduits : near=Y n=74, sum +18.87R, avg +0.2550, PF 1.56, win 51.4% vs near=N n=351, -57.72R, avg -0.1644, PF 0.73. S1 avg +0.2818 PF 1.66 (n=43) / S2 +0.2178 PF 1.45 (n=31). ALIGNED&near=Y +0.5916 PF 2.86 (n=22, <30) ; nonALIGNED&near=Y +0.1125 PF 1.22 (n=52). MAIS : (a) 6/10 paires positives, pas 7/10 (EURUSD -0.32R, XAUUSD -0.32R, BTCUSD -3.01R, USDJPY -1.00R negatives) ; (b) near=Y est a 82% du SCALP (61/74) — la seule famille hors SCALP/MEANREV positive est absente (CHOCH near=Y -0.286 n=7, TREND -1.00 n=1), donc partiellement confondu avec la famille ; (c) cle fvg loggee seulement du 06/07 au 14/07 (465/789 lignes) = ~8 jours, pas 16 ; (d) branche nonALIGNED avg +0.113 sd 1.20 n=52 : t~0.68, non significative seule. Le coeur du claim tient, le detail 7/10 est faux et l'additivite hors-TC est fragile.

### [moyenne] Contre-intuitif : FVG dans le sens du trade = mauvais, FVG opposee = bon ; le poison massif est WITH&near=N

**Chiffres** : fvg WITH: n=266, -52.45R, avg -0.197, PF 0.68 vs AGAINST: n=159, +13.60R, avg +0.086, PF 1.16 — coherent par famille (SCALP -0.258 vs +0.134 ; TREND -0.184 vs +0.324 ; CHOCH -0.068 vs +0.005). Coeur positif = AGAINST&near=Y: n=56, +19.17R, PF 1.82 (S1 2.16/S2 1.43). Poison = WITH&near=N: n=248, -52.14R, avg -0.210, PF 0.67, qui EMPIRE en S2 (-0.388, PF 0.46). ALIGNED&AGAINST: n=32, +0.688, PF 3.38, reparti 8 paires/6 jours.

**Actionnable** : Lecture : entrer en retracement VERS une FVG proche opposee marche ; chasser dans le sens d'une FVG lointaine perd. Candidat filtre negatif WITH&near=N (n=248, la plus grosse poche de -R du bloc SMC)

**Vérification adverse — AJUSTE** : Tous les chiffres annonces sont exacts : WITH n=266 -52.45R avg -0.1972 PF 0.68 ; AGAINST n=159 +13.60R avg +0.0855 PF 1.16 ; par famille SCALP -0.2582/+0.1337, TREND -0.1839/+0.3239, CHOCH -0.0676/+0.0051 ; AGAINST&near=Y n=56 +19.17R PF 1.82 (S1 2.16 n=34 / S2 1.43 n=22) ; WITH&near=N n=248 -52.14R avg -0.2103 PF 0.67, S2 -0.3881 PF 0.46 (n=78) ; ALIGNED&AGAINST n=32 +0.6882 PF 3.38, 8 paires/6 jours. MAIS le headline 'FVG opposee = bon' est trompeur : AGAINST&near=N = n=103, -5.57R, avg -0.0541, PF 0.91 (negatif) — TOUT le positif d'AGAINST vient de la cellule near=Y (+19.17R > +13.60R total). AGAINST loin de la FVG n'est pas bon, il est juste moins toxique que WITH&near=N. Coherence par famille : TREND AGAINST n=13 et CHOCH AGAINST n=15, sous-30, non probants seuls. Le poison WITH&near=N est lui pleinement confirme.

### [forte] PRIOR RENVERSE : fvg_mit=1 n'est PAS un discriminant — le gradient brut est monotone dans l'autre sens et l'effet etait un confound whiplash/famille

**Chiffres** : Brut: mit=0 avg -0.135 (n=202, -27.37R) < mit=1 -0.075 (n=116, -8.72R) < mit=2 -0.026 (n=107). Le -8.7R/116 du prior est exact en somme mais mit=0 est PIRE. Par famille ca s'inverse: TREND mit=1 +0.089 (n=32) vs mit=0 -0.256 (n=101) ; SCALP mit=1 -0.095 vs mit=0 -0.047. mit=1&whiplash=Y -0.248 (n=27) vs mit=1 sans whiplash -0.023 (n=89). Sous ALIGNED les 3 niveaux sont positifs (+0.311/+0.176/+0.192).

**Actionnable** : Retirer fvg_mit=1 des priors comme filtre global ; la mitigation ne compte QUE conditionnee a near=Y (voir finding composite)

**Vérification adverse — CONFIRME** : Gradient brut reproduit exactement et monotone dans le sens annonce : mit=0 avg -0.1355 (n=202, -27.37R) < mit=1 -0.0752 (n=116, -8.72R) < mit=2 -0.0258 (n=107, -2.76R). Le prior -8.7R/116 est exact en somme mais mit=0 est bien pire. Inversion par famille confirmee : TREND mit=1 +0.0891 (n=32) vs mit=0 -0.2558 (n=101) ; SCALP mit=1 -0.0952 (n=69) vs mit=0 -0.0467 (n=52). Confound whiplash confirme : mit=1&whip=Y -0.2484 (n=27, <30) vs mit=1 sans whip -0.0227 (n=89). Sous ALIGNED les 3 niveaux positifs : +0.3113 (n=31) / +0.1758 (n=23) / +0.1918 (n=28) — deux cellules <30. Aucune refutation trouvee : mit=1 seul n'est pas un discriminant exploitable.

### [moyenne] La fraicheur FVG compte uniquement pres de la FVG : composite near=Y & mit<=1 = meilleure cellule SMC, stable S1/S2

**Chiffres** : near=Y x mit: mit=0 +0.613 PF 2.76 (n=23) > mit=1 +0.262 PF 1.60 (n=31) > mit=2 -0.167 PF 0.72 (n=20) — degradation monotone par mitigation. Composite near=Y&mit<=1: n=54, +22.21R, avg +0.411, PF 2.04, win 55.6% ; S1 PF 2.01 (n=32) / S2 PF 2.07 (n=22) ; &ALIGNED n=15 avg +0.824 PF 4.09 ; &nonALIGNED n=39 avg +0.253 PF 1.56.

**Actionnable** : Definir le tag SMC exploitable comme near=Y ET mit<=1 (plutot que near seul) ; n=54 encore petit, journaliser et re-mesurer

**Vérification adverse — CONFIRME** : Reproduit a l'identique : near=Y x mit : mit=0 +0.6126 PF 2.76 (n=23) > mit=1 +0.2620 PF 1.60 (n=31) > mit=2 -0.1673 PF 0.72 (n=20) — degradation monotone, mais chaque cellule n<32. Composite near=Y&mit<=1 : n=54, +22.21R, avg +0.4113, sd 1.235, PF 2.04, win 55.6% ; S1 PF 2.01 (n=32) / S2 PF 2.07 (n=22) ; &ALIGNED n=15 avg +0.8237 PF 4.09 ; &nonALIGNED n=39 avg +0.2527 PF 1.56. Contre-test qui RENFORCE le claim : cote near=N le gradient s'inverse (mit=0 -0.2316, mit=1 -0.1982, mit=2 +0.0068) donc la fraicheur ne compte effectivement que pres de la FVG. Caveats : n=54 sur ~8 jours de log fvg, sous-cellules ALIGNED n=15 et S2 n=22 sous 30.

### [faible] amd=MANIP est une zone morte quasi totale (mais n=23, clusterise)

**Chiffres** : MANIP: n=23, -16.96R, avg -0.738, PF 0.15, win 8.7%. 23/23 en session London, 11/23 le 08/07, 10 paires touchees, TREND 16/23. Meme ALIGNED&MANIP = 5/5 perdants a -1R. Contraste: ACCUM -0.011 (n=182), DIST -0.004 (n=150) ~flat ; ALIGNED&DIST +0.428 PF 2.25 (n=49, 7 paires toutes positives).

**Actionnable** : Candidat kill-switch (ne pas trader pendant phase MANIP) mais n<30 et cluster 08/07 : a confirmer avant action ; ALIGNED&DIST est la meilleure phase x TC

**Vérification adverse — CONFIRME** : Exact : MANIP n=23, -16.96R, avg -0.7375, PF 0.15, win 8.7% (2 gagnants/23). Clusterisation confirmee telle qu'annoncee : 23/23 London, 11/23 le 08/07 (puis 5 le 13/07, 3 le 09/07), 10 paires, TREND 16/23. ALIGNED&MANIP = 5/5 a exactement -1.0R. Contrastes exacts : ACCUM avg -0.0115 (n=182), DIST -0.0039 (n=150) ; ALIGNED&DIST +0.4280 PF 2.25 (n=49), 7 paires toutes a somme positive (AUDUSD +5.45 ... USDJPY +0.50). n=23 < 30 et moitie du signal concentree sur 2 jours — le claim le declare lui-meme, rien a refuter.

### [moyenne] asia_break=DOWN est un marqueur de regime toxique qui persiste SOUS TC_ALIGNED (rare facteur qui casse TC)

**Chiffres** : DOWN: n=97, -28.55R, avg -0.294, PF 0.53 ; touche BUY (-0.329, n=41) ET SELL (-0.269, n=56) donc non-directionnel. NONE: -0.014 PF 0.98 (n=242) ; UP: -0.082 (n=86). Sous ALIGNED: DOWN reste negatif (-0.148, PF 0.73, n=29) vs NONE +0.377 PF 1.97 (n=34) et UP +0.555 PF 2.76 (n=19). Le directionnel break-vs-trade est du bruit (with -0.227 vs against -0.138 en brut mais s'inverse sous ALIGNED).

**Actionnable** : Candidat filtre negatif additif a TC : jours a cassure baissiere du range asiatique = ne pas compter sur TC_ALIGNED ce jour-la

**Vérification adverse — CONFIRME** : Exact : DOWN n=97, -28.55R, avg -0.2943, PF 0.53 ; BUY -0.3289 (n=41) ET SELL -0.2689 (n=56) = non-directionnel confirme. NONE -0.0135 PF 0.98 (n=242) ; UP -0.0818 (n=86). Sous ALIGNED : DOWN -0.1480 PF 0.73 (n=29, juste sous 30) vs NONE +0.3768 PF 1.97 (n=34) et UP +0.5551 PF 2.76 (n=19, <30). Break-vs-trade : brut with -0.2265 (n=117) vs against -0.1376 (n=66), inversion sous ALIGNED (+0.2322 n=32 vs -0.0736 n=16) = bruit, comme annonce. Nuances adverses trouvees : 72/97 des DOWN sont en S1 avec avg -0.344 vs S2 -0.152 (n=25) — l'effet s'attenue en S2 ; et TREND porte le pire (-0.4414 n=38) vs MEANREV positif (+0.1201 n=8). Toxicite reelle mais partiellement clusterisee 06-08/07.

### [forte] ob_ctx/ob_age et sweep sont NON MESURABLES tels que loggues (defaut logger, pas verdict marche)

**Chiffres** : ob_ctx=Y sur 421/425 resolus (99.1%), ob_age fige a 2 (min 2, mediane 2, max 4) = variance nulle = zero information. sweep: 0 occurrence de la cle et 0 mention dans ea_context sur 789 lignes.

**Actionnable** : Corriger le logger EA_OMNI : ob_age reellement calcule, ob_ctx avec seuil discriminant, ajouter cle sweep= ; sans ca ces 3 facteurs SMC resteront invisibles

**Vérification adverse — CONFIRME** : Exact : ob_ctx=Y sur 421/425 resolus du sous-ensemble fvg (99.1%, 4 seuls N). ob_age : n=413, min 2, mediane 2, max 4, mais distribution {2: 410, 3: 2, 4: 1} = ecart-type 0.12, 3 valeurs distinctes dont 99.3% a 2 → variance quasi nulle, zero pouvoir discriminant. sweep : 0 occurrence de 'sweep' (insensible a la casse) dans ea_context sur les 789 lignes. Conclusion logger-defaut irrefutable telle quelle.

### [moyenne] Liquidite directionnelle : l'asymetrie (cible plus proche que l'aimant contraire) evite la perte mais n'ajoute RIEN sous TC ; le trou liq_against 2-4 est non-monotone donc suspect ; la confluence SMC empilee n'ameliore pas TC

**Chiffres** : Hors sentinelle 99 (43+48 lignes): with<against avg -0.004 PF 0.99 (n=213) vs with>against -0.196 PF 0.68 (n=133) ; sous ALIGNED ca s'INVERSE (+0.122 n=47 vs +0.360 n=22) = doublon/bruit au-dela de TC. liq_against 2-4: avg -0.475 PF 0.37 (n=92) present S1/S2 mais buckets voisins positifs (1-2: +0.089 ; >=4: +0.254) = non-monotone, ne pas exploiter. Score confluence: ALIGNED&smc_fav>=3 PF 1.39 (n=54) vs ALIGNED&smc_fav<3 PF 1.59 (n=61).

**Actionnable** : Rien pour liq en filtre ; ce sont des cellules precises (near=Y, MANIP, asia DOWN) qui portent l'info SMC, pas un score additif

**Vérification adverse — AJUSTE** : 3 sous-claims, 3 statuts. (1) CONFIRME : sur resolus hors toute sentinelle (350 lignes ; le '43+48' annonce compte les sentinelles sur les 465 lignes totales, mais leurs n de sortie 213/133 correspondent bien au filtre resolus-hors-sentinelles) : with<against avg -0.0040 PF 0.99 (n=213) vs with>against -0.1957 PF 0.68 (n=133) ; inversion sous ALIGNED confirmee (+0.1222 n=47 vs +0.3599 n=22, <30) = pas de valeur au-dela de TC. (2) AJUSTE : le bucket [2,4) n=92 avg -0.4751 PF 0.37 ne se reproduit QU'EN gardant les lignes ou liq_with=99 (filtre incoherent avec l'analyse (1) qui donnerait n=51 avg -0.472) ; voisins [1,2) +0.0886 (n=108) OK mais '>=4: +0.254' non reproduit (je trouve +0.1145 n=28 ou +0.4416 n=17 selon filtre — direction positive confirmee, chiffre faux). Non-monotonie et presence S1(-0.579 n=62)/S2(-0.261 n=30) confirmees → 'ne pas exploiter' est la bonne lecture. (3) NON ROBUSTE : la definition de smc_fav donnant n=54 / PF 1.39 vs 1.59 est introuvable parmi 181 combinaisons plausibles de facteurs ; la plus proche (near+fresh+retest+liqfav+nonMANIP, n=48, PF 1.38/1.58) reproduit le resultat, MAIS 178/181 definitions donnent PF_hi > PF_lo (certaines a 2.9 vs 0.88). 'La confluence n'ameliore pas TC' depend entierement du choix du score — conclusion a ne pas retenir en l'etat.

**Caveats de la dimension** : 1) Les cles SMC ne sont loggees que depuis le 06/07 (version EA recente) : tout le bloc = 8.3 jours, 425 resolus, aucun signal avant — impossible de tester hors de cette fenetre, tout doit etre re-mesure sur les prochaines semaines. 2) Fenetre courte = regimes de marche non echantillonnes ; les splits S1/S2 sont 4 jours chacun. 3) amd=MANIP n=23 (<30) avec cluster 11/23 le 08/07 et 100% London — signal fort mais fragile. 4) ALIGNED & near=Y n=22, ALIGNED & AGAINST n=32, composite&ALIGNED n=15 : cellules TC-conditionnees toutes petites. 5) ob_ctx/ob_age sans variance et sweep absent = defaut de logging, aucun verdict marche possible sur ces facteurs. 6) liq_up/dn_atr contient une sentinelle 99 (43/48 occurrences) traitee comme 'loin' puis exclue en controle — les deux lectures concordent. 7) Tests multiples sur ~40 cellules : quelques PF extremes (age 16-30 PF 5.0 n=13, ALIGNED size 0.5-1.0 PF 10.7 n=8) sont probablement du bruit de selection ; je ne les ai pas retenus en findings. 8) R shadow sans cout d'execution reel autre que spread loggue ; EXPIRED compte close_r.

---

## Dimension « OTE / Fibonacci / nombre d'or »

### [forte] Le flag ote=Y (prix dans le golden pocket) n'a AUCUNE valeur predictive mesuree : resultat identique a ote=N.

**Chiffres** : ote=Y : n=26, sum -2.22R, avg -0.0853R, PF 0.853, WR 38.5%, sd 1.14 vs ote=N : n=399, sum -36.63R, avg -0.0918R, PF 0.844, WR 38.1%, sd 1.14. Welch t=0.03. Robustesse r_24h (30 signaux Y non filtres) : avg -0.037R, PF 0.926 — toujours negatif.

**Actionnable** : rien — ne pas gater ni ponderer sur ote=Y ; le nombre d'or seul ne paie pas ici

**Vérification adverse — CONFIRME** : Recalcul sur resolus (TP/SL/EXPIRED/BOTH) de la fenetre keyed : ote=Y n=26, sum -2.217R, avg -0.0853R, PF 0.853, WR 38.5%, sd 1.141 ; ote=N n=399, sum -36.634R, avg -0.0918R, PF 0.844, WR 38.1%, sd 1.138. Welch t=0.028 — indiscernable. Robustesse r_24h sur les 30 ote=Y non filtres : avg -0.0372R, PF 0.926, WR 43.3% — toujours negatif. Attention : n=26 (<30), la conclusion honnete est 'aucune valeur DETECTEE', pas 'prouvee nulle'.

### [forte] Couverture tronquee et concentration : la cle ote n'existe que depuis le 06/07 et ote=Y ne se declenche quasiment qu'en SCALP.

**Chiffres** : Cle presente 465/789 signaux (06/07->14/07, ~8.5 jours sur 16 ; 324 signaux d'avant sans cle). ote=Y = 30/465 (6.5%) : 28 SCALP + 2 TREND, 0 CHOCH, 0 MEANREV.

**Actionnable** : toute conclusion OTE ne couvre que la 2e moitie de l'etude ; comparer Y vs N hors SCALP est impossible (n=0)

**Vérification adverse — CONFIRME** : Cle ote presente 465/789 ; premiere ligne keyed 2026-07-06 01:14, derniere 2026-07-14 04:00 (~8.2 jours sur 16). 324 lignes sans cle, dont 323 strictement avant le 06/07 01:14 et 1 seule apres (XAUUSD H1 10/07, ea_context tronque) — la formulation '324 signaux d'avant' est exacte a 1 ligne pres. ote=Y = 30/465 (6.5%) : 28 SCALP + 2 TREND, 0 CHOCH, 0 MEANREV. Le flag est bien un quasi-sous-ensemble de SCALP.

### [faible] Controle intra-famille : dans SCALP apres le 09/07 (regime redevenu positif), ote=Y fait meme legerement MOINS bien que ote=N.

**Chiffres** : SCALP apres 09/07 : ote=Y n=18, avg +0.029R, PF 1.053 vs ote=N n=90, avg +0.156R, PF 1.310. Avant 09/07 : Y n=7 avg -0.248 vs N n=75 avg -0.319 (tous deux mauvais).

**Actionnable** : rien (n=18<30) — mais confirme l'absence de valeur du flag meme dans sa famille dominante

**Vérification adverse — CONFIRME** : SCALP resolus keyed, cutoff 2026-07-09 00:00. Apres : Y n=18, avg +0.0287R, PF 1.053, WR 44.4% vs N n=90, avg +0.1563R, PF 1.310, WR 47.8%. Avant : Y n=7, avg -0.2476R, PF 0.608 vs N n=75, avg -0.3187R, PF 0.529. Prior temporel SCALP verifie sur tout le fichier : -25.63R avant / +14.58R apres. MAIS l'ecart Y<N apres 09/07 n'est pas significatif (Welch t=-0.42, n=18 vs 90) — 'legerement moins bien' est du bruit, pas un malus mesure.

### [moyenne] LE signal interessant est ote_dir (direction de la zone OTE, loggee sur les 465 lignes) : trader DANS le sens de ote_dir bat nettement trader CONTRE.

**Chiffres** : SAME (dir==ote_dir) : n=163, +8.98R, avg +0.0551R, PF 1.102, WR 44.2% vs OPPOSITE : n=242, -48.58R, avg -0.2007R, PF 0.677, WR 33.9%. Welch t=2.20. Pas un proxy du htf_bias : accord ote_dir<->htf_bias = 47.1% (n=367, quasi independant). Tient dans htf WITH (t=2.43 : +0.189 n=75 vs -0.231 n=119) et dans TC NEUTRAL (t=1.88 : +0.022 n=110 vs -0.244 n=171). Plus fort en CHOCH (SAME +0.607 n=14 vs OPP -0.415 n=28) et TREND (+0.072 n=42 vs -0.233 n=104) ; quasi nul en SCALP (-0.030 vs -0.091).

**Actionnable** : candidat filtre/sizing a surveiller : penaliser les trades OPPOSITE a ote_dir hors SCALP ; NE PAS embarquer avant confirmation (voir instabilite ci-dessous)

**Vérification adverse — CONFIRME** : Resolus keyed avec ote_dir BUY/SELL (20 lignes ote_dir=NONE exclues, n total 405) : SAME n=163, +8.985R, avg +0.0551R, PF 1.102, WR 44.2% vs OPPOSITE n=242, -48.581R, avg -0.2007R, PF 0.677, WR 33.9%. Welch t=2.197. Pas un proxy htf_bias : accord 47.1% (n=367). Tient dans htf WITH (SAME +0.1888 n=75 vs OPP -0.2307 n=119, t=2.434) et TC NEUTRAL (+0.0222 n=110 vs -0.2441 n=171, t=1.878). Par famille : CHOCH +0.6068 n=14 vs -0.4153 n=28 (n<30 !), TREND +0.0718 n=42 vs -0.2334 n=104, SCALP quasi nul (-0.0301 n=83 vs -0.0905 n=100). Bonus non annonce : MEANREV -0.0012 n=24 vs -0.3626 n=10 — meme sens. L'effet vit hors-SCALP, la ou les n sont petits.

### [forte] GARDE-FOU MAJEUR : tout l'ecart SAME/OPPOSITE vient des 5 derniers jours ; il etait NUL du 06 au 09/07.

**Chiffres** : 06-09/07 : SAME avg -0.2013 (n=83) vs OPPOSITE -0.2021 (n=129) — ecart zero. 09-14/07 : SAME +0.3212, PF 1.731 (n=80) vs OPPOSITE -0.1992, PF 0.685 (n=113).

**Actionnable** : re-mesurer apres 30+ jours ou n>=300 par cote avant toute decision ; possible artefact de regime (periode ou tout s'est ameliore)

**Vérification adverse — CONFIRME** : 06-09/07 : SAME avg -0.2013R (n=83, PF 0.685) vs OPPOSITE -0.2021R (n=129, PF 0.669) — ecart exactement nul (0.0008R). 09-14/07 : SAME +0.3212R, PF 1.731, WR 55.0% (n=80) vs OPPOSITE -0.1992R, PF 0.685 (n=113). Le t=2.20 global de la conclusion 4 repose donc entierement sur une fenetre de ~5 jours ; c'est indistinguable d'un simple regime favorable recent. Garde-fou pleinement justifie.

### [faible] L'EA trade CONTRE la direction du golden pocket dans 88% des cas ote=Y ; les 3 seuls trades coherents ont fait 3/3 TP.

**Chiffres** : ote=Y resolus : 23/26 OPPOSED (18 BUY contre ote_dir=SELL, 5 SELL contre ote_dir=BUY) = -6.11R, avg -0.266R, PF 0.595 ; 3/26 COHERENT = +3.90R, avg +1.299R, 100% TP.

**Actionnable** : n=3 = anecdote, pas une preuve — mais coherent avec le finding ote_dir ; verifier dans le code EA la semantique exacte de ote_dir (la logique SCALP semble fader la zone)

**Vérification adverse — CONFIRME** : ote=Y resolus n=26 : 23 OPPOSED (18 BUY contre ote_dir=SELL + 5 SELL contre ote_dir=BUY) = -6.112R, avg -0.2658R, PF 0.595, WR 30.4% ; 3 COHERENT = +3.895R, avg +1.2985R, 3/3 TP_HIT (PF infini). 23/26 = 88.5% confirme. Mais n=3 cote coherent : anecdote, pas preuve — proba 3/3 TP sous WR global 38% ~ 5.5%, limite.

### [faible] ote=Y + TC CONTRA = 5/5 perdants ; ote=Y + TC ALIGNED positif — TC domine, OTE n'ajoute rien de mesurable a ces n.

**Chiffres** : ote=Y & TC CONTRA : n=5, -4.43R, avg -0.885R, 0% WR. ote=Y & TC ALIGNED : n=5, +2.88R, avg +0.577R, PF 3.885. Prior TC_ALIGNED confirme sur la fenetre keyee : n=82, avg +0.233R, PF ~1.47.

**Actionnable** : rien de nouveau — confirme le prior TC_ALIGNED, n trop petit pour un stack OTE+TC

**Vérification adverse — CONFIRME** : Regle ALIGNED/CONTRA (|TCbias|>=0.5, fallback tc_bias) reproduite : ote=Y & CONTRA n=5, -4.428R, avg -0.8855R, WR 0%, PF 0 ; ote=Y & ALIGNED n=5, +2.885R, avg +0.577R, PF 3.885, WR 80% ; ote=Y & NEUTRAL n=16, avg -0.0422R. Prior TC_ALIGNED sur fenetre keyed : n=82, avg +0.2325R, PF 1.540 (annonce ~1.47 — legerement SOUS-estime, l'effet TC est un peu plus fort que dit). n=5 des deux cotes : aucune conclusion sur OTE lui-meme possible, seul le prior TC (n=82) est solide.

### [faible] Contre-prior a noter : ote=Y semble neutraliser la penalite contre-biais H4, mais l'echantillon est trop petit pour l'affirmer.

**Chiffres** : htf AGAINST : ote=Y avg -0.036R (n=12) vs ote=N avg -0.211R (n=168) — la penalite contre-biais (~-0.20R du prior) disparait quand ote=Y. Mais n=12 et quasi tout SCALP.

**Actionnable** : rien pour l'instant — a re-tester quand n(ote=Y) depassera ~50

**Vérification adverse — CONFIRME** : htf AGAINST (DOWN+BUY ou UP+SELL) sur resolus keyed : ote=Y n=12, avg -0.0361R, PF 0.933, WR 41.7% vs ote=N n=168, avg -0.2114R, PF 0.661, WR 33.9%. Prior contre-biais verifie sur la fenetre keyed : n=180, avg -0.1997R (colle au prior -0.20R n=180). Confusion de sous-groupe confirmee : 11/12 des ote=Y AGAINST sont des SCALP (1 TREND), donc l'effet apparent peut n'etre que l'effet regime SCALP post-09/07. n=12 : hypothese a suivre, rien de plus — la prudence annoncee est la bonne lecture.

**Caveats de la dimension** : 1) La cle ote/ote_dir n'existe que depuis le 06/07 (465/789 signaux, ~8.5 jours) : l'etude OTE ne couvre pas les 16 jours mais la seconde moitie. 2) n(ote=Y resolus)=26 < 30 : le verdict "pas de valeur" est solide par similarite des moyennes (t=0.03), mais un petit vrai effet resterait indetectable a ce n. 3) Tous les sous-groupes ote=Y (TC, htf, coherence, symboles) ont n<=16, la plupart n<=5 : indicatifs seulement. 4) Le finding ote_dir SAME/OPPOSITE (t=2.20, n=405) est entierement porte par les 5 derniers jours (09-14/07) et coincide avec le redressement general post-09/07 (prior SCALP) : risque eleve d'artefact de regime, ne rien embarquer avant re-mesure sur fenetre plus longue. 5) La semantique exacte de ote_dir dans le code EA n'a pas ete verifiee (zone bullish/bearish ? direction du retracement ?) — a auditer avant toute regle : 88% des ote=Y tradent contre ote_dir, ce qui peut etre un choix de design (fade) ou un bug de logging. 6) EXPIRED porte close_r comme result_r (3/26 ote=Y) : melange leger de trades non aboutis dans les moyennes. 7) Aucune correction multi-tests : ~30 cellules examinees, un t=2.2 isole n'est pas exceptionnel dans ce volume de comparaisons.

---

## Dimension « Équité & risque du segment exécutable »

### [moyenne] Le segment executable est positif sur les 16 jours : +14.8R sur 80 resolus, PF 1.41 — mais l'avg n'est pas encore statistiquement etabli

**Chiffres** : n=80 resolus (86 signaux, 6 PENDING fin de periode), sum +14.80R, avg +0.1850R, sd 1.161, PF 1.408, winrate 51.25 %, mediane +0.338R. t-stat 1.43, IC95 de l'avg = [-0.069R ; +0.439R] — croise zero

**Actionnable** : continuer le shadow jusqu'a n~250-300 avant de considerer l'avg comme un fait ; a ce stade c'est un signal encourageant, pas une esperance prouvee

**Vérification adverse — CONFIRME** : Recalcul independant identique au chiffre pres : n=80 resolus (86 executables dont 6 PENDING_MORE_BARS), sum=+14.801R, avg=+0.1850R, sd=1.1610, PF=1.408, winrate=51.25% (41/80, r>0), mediane=+0.338R, t=1.425, IC95=[-0.0694;+0.4394] qui croise bien zero. Filtre verifie sans gonflement : executable = ALIGNED(|TCbias|>=0.5, sens concordant) ET non contre-biais H4 ; aucun statut non resolu inclus ; les 86 EXPIRED du flux portent tous result_r==close_r ; 0 doublon signal_id ; 0 TCbias manquant. Caveat de filtre trouve mais non refutant : htf_bias absent du ledger avant le 06/07 (332/789 lignes), donc 35 des 80 executables passent la porte H4 'par defaut' — mais les deux sous-groupes sont equivalents (htf connu : n=45, +8.53R, PF 1.42 ; htf manquant : n=35, +6.27R, PF 1.39), l'edge ne se cache pas dans les lignes non evaluables.

### [forte] Risque mesure du segment : maxDD realise 6.0R, pire serie 6 pertes, pire journee -3.7R ; bootstrap 100 trades donne DD median 7.3R, p95 13.9R

**Chiffres** : Courbe chrono : pic +13.32R (07-07) -> creux +9.66R (07-08) -> final +14.80R ; maxDD 6.01R ; streak max 6. Bootstrap 5000 tirages x100 trades : DD median 7.28R, moyenne 7.92R, p90 11.97R, p95 13.91R, p99 18.30R ; equity finale mediane +18.4R, p05 -0.45R, P(negatif a 100 trades)=5.6 %

**Actionnable** : a 1 % de risque/trade, dimensionner un budget DD de ~8 % courant et ~14 % en stress (p95) ; le bootstrap iid sous-estime le vrai DD (voir caveats clusters)

**Vérification adverse — AJUSTE** : Le maxDD realise de 6.01R est un ARTEFACT d'ordre de tri : il ne se reproduit qu'avec le quicksort instable de pandas sur les timestamps identiques (22 clusters simultanes). En ordre d'arrivee CSV (tri stable) le maxDD est 7.01R, et 7.51R avec les ties inverses ; la pire serie perdante va de 6 a 8 selon le meme ordre. Fourchette honnete : maxDD realise 6.0-7.5R, streak 6-8. Tout le reste est confirme : courbe fin-de-jour pic +13.32R (07-07) -> creux +9.66R (07-08) -> final +14.80R ; pire journee 2026-07-08 = -3.665R ; bootstrap independant (seed differente, 5000x100) DD median 7.23R, moyenne 7.91R, p90 12.06R, p95 13.98R, p99 18.50R ; equity finale mediane +18.39R, p05 -0.63R, P(negatif)=5.6% — ecarts <2% = bruit de reechantillonnage. Le bootstrap (7.2/14.0R) reste la bonne reference, superieure au realise.

### [forte] La porte v2.13 transforme radicalement le flux : flux complet -0.103R/trade (PF 0.83), executable +0.185R/trade — ecart +0.288R/trade

**Chiffres** : Flux complet : n=749, sum -76.97R, avg -0.1028R, PF 0.825, winrate 38.3 %, maxDD 90.6R, streak 16, bootstrap 100tr DD med 17.3R / p95 32.3R, P(negatif)=82.1 %. Executable : PF 1.408, DD med 7.3R, P(negatif)=5.6 %

**Actionnable** : confirme que trader le flux brut est mesure perdant ; toute execution passe par une porte, celle-ci ou une meilleure (voir finding contre-prior)

**Vérification adverse — CONFIRME** : Flux complet resolus recalcule : n=749, sum=-76.966R, avg=-0.1028R, PF=0.825, winrate=38.32%, ecart exec-flux=+0.2878R/trade — exact. maxDD flux 90.13R (vs 90.6 annonce) et streak 18 (vs 16) : memes sensibilites d'ordre de ties, ordre de grandeur confirme. Bootstrap flux : DD med 17.34R, p95 31.45R (vs 32.3, bruit), P(negatif)=82.0%. Deux caveats a garder : (1) la porte est definie IN-SAMPLE sur ces memes 16 jours (l'ecart +0.288 est une borne optimiste, pas une attente OOS) ; (2) la moitie de la porte (contre-biais H4) n'etait evaluable qu'a partir du 06/07 (htf_bias absent avant). Comparaison propre executable vs NON-executable : n=669, avg=-0.1372R, PF=0.773 — le contraste tient aussi.

### [moyenne] CONTRE-PRIOR : au sein de TC-ALIGNED, le contre-biais H4 est PROFITABLE — la porte H4 a retire +10.0R du pool aligne

**Chiffres** : ALIGNED & contre-biais H4 (ce que la porte enleve) : n=35, sum +10.03R, avg +0.287R, PF 1.704, winrate 57.1 %. Le prior global contre-biais tient exactement (n=180, avg -0.1997R, PF 0.677) mais l'interaction s'inverse dans ALIGNED. ALIGNED seul (porte TC-only) : n=115, +24.83R, PF 1.491, maxDD 7.01R, streak 7, bootstrap DD med 6.73R / p95 12.87R, P(negatif 100tr)=3.0 % — bat l'executable sur equity totale, DD relatif et probabilite de ruine, avec +44 % de trades

**Actionnable** : tester en shadow la porte TC-only (sans veto H4 quand TC-ALIGNED) ; n=35 est juste au seuil, ne pas retirer le veto H4 en prod avant confirmation, mais la piste est la plus haute valeur de cette etude

**Vérification adverse — AJUSTE** : Chiffres tous exacts : ALIGNED & contre-biais H4 n=35, sum=+10.033R, avg=+0.2866R, PF=1.704, winrate=57.14% ; prior global contre-biais confirme (n=180, avg=-0.1997R, PF=0.677) ; ALIGNED seul n=115, sum=+24.834R, avg=+0.2159R, PF=1.491, maxDD 7.01R, streak 7, bootstrap DD med 6.85R / p95 12.91R / P(negatif)=3.1%, +43.8% de trades — et fait notable : IC95 d'ALIGNED seul = [+0.004;+0.428], le seul segment qui exclut zero (t=1.99). MAIS l'inversion d'interaction est fragile et je la retrograde de 'fait' a 'indice' : IC95 des 35 = [-0.10;+0.68] croise zero ; 13 des 35 trades sont NZDUSD et apportent +7.03R soit 70% du gain (or NZDUSD est la pire paire du segment executable, -5.5R : incoherence interne qui sent le bruit de sous-groupe) ; les 2 meilleurs trades (+2.33, +2.57) portent 4.9R du total. Les moities temporelles restent positives (+2.47/+7.57). Conclusion operationnelle (elargir a ALIGNED-only) defendable, mais sur l'argument ALIGNED n=115 IC>0, pas sur l'interaction n=35.

### [forte] Cadence reelle : 5.6 trades/jour calendaire, mais en rafales — 10 jours actifs sur 16, 8.6/jour les jours actifs, jusqu'a 18/jour et 4 simultanes

**Chiffres** : 86 executables / 15.25 jours = 5.64/j calendaire ; jours avec >=1 executable : 10/16 ; sur jours actifs : moyenne 8.6, mediane 8.5, max 18 ; clusters au meme timestamp : 14x2, 6x3, 2x4 ; 5 jours a >=10 executables

**Actionnable** : a 1 %/trade l'exposition simultanee peut depasser 4 % et le risque journalier 10-18 % notional ; prevoir un cap d'exposition simultanee ou par jour si la porte passe en execution

**Vérification adverse — CONFIRME** : Recalcul exact : 86 executables (tous statuts) / 15.25 jours (2026-06-28 22:00 -> 2026-07-14 04:00) = 5.64/j ; 10 jours actifs sur les 16 jours calendaires distincts du flux ; jours actifs moyenne 8.60, mediane 8.5, max 18 ; 5 jours a >=10 executables ; clusters au meme timestamp exactement 14x2, 6x3, 2x4 (donc oui, jusqu'a 4 simultanes) ; 32 signaux isoles. Seule nuance : la fenetre 28/06-14/07 couvre 17 dates calendaires, dont 16 avec signaux — le '16' est le bon denominateur d'activite.

### [faible] Projection honnete a 1 % risque/trade : ~+31 %/mois SI l'avg mesure tient, mais la fourchette IC95 va de -12 % a +74 %/mois

**Chiffres** : Cadence 5.64/j -> ~169 trades/30j ; 169 x 0.185R x 1 % = +31.3 %/mois arithmetique. Bornes IC95 avg : 169 x (-0.069) = -11.7 % a 169 x 0.439 = +74.3 %. DD attendu : ~7.3 % median / 13.9 % p95 par tranche de 100 trades (~18 jours calendaires)

**Actionnable** : ne pas planifier sur +31 %/mois : c'est le point central d'un intervalle qui contient zero ; la seule projection defendable aujourd'hui est "positif plausible, DD ~7-14 % par 100 trades a 1 %"

**Vérification adverse — CONFIRME** : Arithmetique verifiee : 5.64/j x 30 = 169.2 trades/30j ; 169.2 x 0.1850R x 1% = +31.3%/mois ; bornes IC95 : 169.2 x (-0.0694) = -11.7% et 169.2 x 0.4394 = +74.3% ; 100 trades = 17.7 jours calendaires ; DD par tranche de 100 trades a 1R=1% : median 7.2%, p95 14.0% (mon bootstrap). La claim est correctement conditionnee ('SI l'avg tient') et l'IC couvre la realite. Reserves implicites a garder : arithmetique sans compounding, suppose cadence ET avg stationnaires (16 jours de mesure), et suppose 1R=1% fixe alors que le risk_pct reel du ledger varie (~0.8%) ; l'ecart +31% vs equity finale bootstrap mediane +18.4R/100tr vient de 169 vs 100 trades — coherent.

### [forte] Distribution quasi binaire : 44 % de SL pleins a -1R contre 27.5 % de TP a >=1.5R, plus une queue de sorties EXPIRED autour de zero

**Chiffres** : 35 SL_HIT a -1.000R (sum -35.0R) ; 37 TP_HIT avg +1.327R (sum +49.08R, dont 22 a >=1.5R, max +2.488R) ; 8 EXPIRED avg +0.090R (close_r de -0.51 a +0.77). Aucune perte pire que -1R (pas de gap traversant observe)

**Actionnable** : le profil -1R/+1.5R rend le PF tres sensible au winrate : le seuil de rentabilite est 40 % de wins pleins ; surveiller le winrate glissant comme indicateur avance

**Vérification adverse — AJUSTE** : Structure confirmee : 35 SL_HIT (43.75%) tous a -1.000R (sum -35.0R) ; 37 TP_HIT avg +1.3265R (sum +49.082R, max +2.488R) ; 8 EXPIRED avg +0.0899R, bornes [-0.511;+0.771] ; 0 BOTH_HIT_SAME_BAR. Deux corrections : (1) 'dont 22 a >=1.5R' est faux au seuil strict — seulement 16 TP >=1.500R ; les 6 autres valent 1.493-1.498R (TP plein rogne par le spread) ; 22 n'est vrai qu'a >=1.49R, et le '27.5%' herite de cette approximation (strict : 16/80 = 20.0%). (2) 'Aucune perte pire que -1R (pas de gap traversant observe)' est une CONVENTION du ledger, pas une observation : les 429 SL_HIT du flux entier valent exactement -1.000R par construction (fill suppose au prix du SL) ; le CSV ne peut structurellement pas montrer un gap traversant (le close_r d'un SL_HIT, jusqu'a -3.02R, trace le chemin apres le SL, pas le fill). En reel, slippage/gap rendraient certaines pertes <-1R.

### [faible] Concentration par paire dans le segment : NZDUSD detruit -5.5R pendant que AUDUSD/USDCHF/USDJPY apportent +18.9R

**Chiffres** : NZDUSD n=16 avg -0.345R ; GBPUSD n=9 avg -0.142R ; AUDUSD n=10 avg +0.710R ; USDCHF n=9 avg +0.663R ; USDJPY n=6 avg +0.977R ; XAU n=9 avg +0.049R. Stabilite temporelle OK : 1ere moitie avg 0.192 / 2e moitie 0.178. Tous n<30 par paire

**Actionnable** : rien a decider (n par paire trop faible), mais suivre NZDUSD dans le prochain lot : si elle reste negative a n>=30, c'est une exclusion candidate

**Vérification adverse — CONFIRME** : Recalcul exact par paire (suffixe m) : NZDUSD n=16 sum -5.519R avg -0.345 ; GBPUSD n=9 avg -0.142 ; AUDUSD n=10 avg +0.710 ; USDCHF n=9 avg +0.663 ; USDJPY n=6 avg +0.977 ; XAUUSD n=9 avg +0.049 ; somme AUD+CHF+JPY = +18.93R. Moities temporelles : avg 0.192 / 0.178 — stables. Tous n par paire <=16, donc bien tous <30 : aucune conclusion par paire n'est etablie individuellement. Complement omis par la claim mais coherent : USDCAD n=14 +0.641R (avg +0.046) et EURUSD n=7 +1.578R (avg +0.225) — rien de cache qui contredirait le tableau. Point de coherence a surveiller : NZDUSD, pire paire du segment (-5.5R), est aussi la paire qui porte 70% du contre-prior de la claim 4 — signe supplementaire que les decoupages par paire a n<=16 sont du bruit.

**Caveats de la dimension** : (1) Fenetre de 15.25 jours et un seul regime de marche : aucune generalisation saisonniere possible ; les priors TC_ALIGNED (PF 1.4914, n=115) et contre-H4 global (-0.1997R, n=180) sont reproduits a l'identique car c'est le meme jeu de donnees, pas une validation independante. (2) n=80 pour le segment : t=1.43, l'avg +0.185R n'est pas significatif a 5 % ; la projection mensuelle est un point central, pas une esperance etablie. (3) Signaux shadow : pas de fills reels, pas de slippage ni de requotes ; le spread est dans les colonnes mais result_r reste theorique entry/sl/tp. (4) Le bootstrap est iid alors que les trades sont groupes (jusqu'a 4 simultanes au meme timestamp, 5 jours a >=10 trades, paires USD correlees) : le DD reel a cadence pleine sera pire que le DD bootstrap, surtout aux percentiles hauts. (5) 8 EXPIRED comptes a close_r (net +0.72R) — convention du labo, sensibilite faible ici. (6) 6 signaux executables PENDING_MORE_BARS exclus, tous du 13-14/07 (fin de fenetre, pas de biais de selection). (7) Le sous-segment contre-prior (ALIGNED & contre-H4 positif) repose sur n=35, juste au seuil de lisibilite : piste a confirmer, pas un fait. (8) La projection a 169 trades/mois suppose de prendre 100 % des signaux y compris les rafales — tout cap d'exposition simultanee reduira mecaniquement l'esperance mensuelle et le DD.

---

## Dimension « Symboles & coûts (spread) »

### [forte] Le spread n'est PAS dans les R : le retrancher coute ~0.056 R/trade en moyenne et fait passer le PF global de 0.825 a 0.746 (aucun edge global net).

**Chiffres** : 749 resolus : brut sum=-76.97R, avg=-0.1028, PF=0.825 ; cout spread estime total=41.90R (methode spread/(2xATR)) -> net sum=-118.87R, avg=-0.1587, PF=0.746. Methode alternative spread/|entry-SL| (car |entry-SL| mediane = 0.90x2ATR) : cout 45.85R, net PF=0.739 (+11% de cout)

**Actionnable** : Toute lecture d'edge sur ce CSV doit se faire net de ~0.04-0.10R/trade selon la paire ; un PF brut <1.10 sur majors chers est probablement nul ou negatif en reel.

**Vérification adverse — CONFIRME** : Recalcule sur 749 resolus (429 SL, 234 TP, 86 EXPIRED, 0 BOTH ; 40 PENDING exclus) : brut sum=-76.97R avg=-0.1028 PF=0.825 (exact). Preuve que le spread n'est pas deduit : result_r SL_HIT = -1.0000 sur les 429, TP_HIT moyen 1.457 (variable intrabar), aucun ajustement spread visible. Cout spread/(2xATR) total = 41.90R, avg 0.0559R/trade -> net sum=-118.87R avg=-0.1587 PF=0.746 (exact). Methode alternative spread/|entry-SL| : 45.85R, net PF=0.739 (exact), mediane |entry-SL|/(2xATR)=0.900 (exact). Seule retouche : l'ecart entre les 2 methodes est +9.4%, pas +11%. Point size infere des decimales de prix (5 majors, 3 JPY/XAU/XAG, 2 BTC) — coherent avec les chiffres annonces.

### [forte] Hierarchie des couts relatifs tres inegale : XAU/BTC quasi gratuits (0.7-1.2% de R), NZD/CHF/CAD payent 8-9% de R par trade (6-13x plus).

**Chiffres** : cost_r median par trade : XAUUSD 0.0068, BTCUSD 0.0123, XAGUSD 0.0279, USDJPY 0.0370, GBPUSD 0.0373, EURUSD 0.0444, AUDUSD 0.0562, USDCAD 0.0761, USDCHF 0.0783, NZDUSD 0.0921. Spread median en %ATR : NZD 18.4%, CHF 15.5%, CAD 14.3% vs XAU 1.4%, BTC 2.5%

**Actionnable** : A signal egal, privilegier XAU/BTC/XAG/JPY ; sur NZD/CHF/CAD exiger un edge brut d'au moins +0.08-0.10R juste pour payer le spread.

**Vérification adverse — AJUSTE** : Hierarchie et ordre CONFIRMES a l'identique, mais les medianes annoncees sont calculees sur les 789 lignes, pas sur les 749 resolus comme etiquete (n=749). Sur 789 : XAU 0.0068, BTC 0.0123, XAG 0.0279, JPY 0.0370, GBP 0.0373, EUR 0.0444, AUD 0.0562, CAD 0.0761, CHF 0.0783, NZD 0.0921 = chiffres annonces exacts. Sur les 749 resolus : CAD 0.0777, CHF 0.0802, NZD 0.0946 (legerement pires). Spread %ATR median (789) : NZD 18.4% (exact), CHF 15.7% (annonce 15.5), CAD 15.2% (annonce 14.3), XAU 1.4%, BTC 2.5% (exacts). Ratio NZD/XAU = 13.5x, CAD/BTC = 6.2x : la fourchette 6-13x tient. Conclusion inchangee, n mal etiquete.

### [moyenne] Aucun symbole n'est positif net de couts : USDJPY seul survivant a l'equilibre (net PF 1.007), EURUSD est le pire et significativement negatif (t~-2.09).

**Chiffres** : USDJPY n=73 brut +3.49R PF 1.088 -> net +0.29R PF 1.007. EURUSD n=78 avg -0.2575R PF 0.613 net PF 0.563 (SE 0.123, t=-2.09). GBPUSD n=70 -14.49R PF 0.653 ; NZDUSD n=83 -13.83R PF 0.728 ; XAGUSD n=57 -10.44R PF 0.714 (negatif sur les 2 moities de periode)

**Actionnable** : Le flux OMNI brut ne porte d'edge nulle part au niveau symbole seul ; EURUSD-OMNI-H1 est le candidat n1 a la coupe (rien a voir avec CHoCH H4 EURUSD du portefeuille B, autre systeme).

**Vérification adverse — CONFIRME** : Tous les chiffres reproduits : USDJPY n=73 brut +3.49R PF 1.088 -> net +0.29R PF 1.007 (t_net=0.03, pur bruit — 'survivant' est genereux). EURUSD n=78 avg -0.2575 PF 0.613, net PF 0.563, SE 0.123 (exact) ; precision : t=-2.09 est le t BRUT, le t net est -2.48, encore plus negatif — la claim n'est pas affaiblie. GBPUSD n=70 -14.49R PF 0.653 (exact) ; NZDUSD n=83 -13.83R PF 0.728 (exact) ; XAGUSD n=57 -10.44R PF 0.714 (exact), negatif sur les 2 moities (-3.27R PF 0.81 / -7.17R PF 0.64), mais n=28/29 par moitie (<30). Aucun des 10 symboles n'a un net_sum>0 sauf USDJPY (+0.29R). n par symbole 57-87, tous >30 mais sous-puissants sauf EURUSD.

### [forte] CONTREDIT le brief : BTCUSD et XAGUSD sont en PERIOD_H1 dans le CSV (0 ligne H4), et TC est MISSING sur 100% de leurs lignes -> jamais ALIGNED/CONTRA, le levier TC leur est inapplicable.

**Chiffres** : tf: 789/789 = PERIOD_H1. BTCUSD tc_status=TC_MISSING 84/84, |TCbias|>=0.5 : 0 ; XAGUSD TC_MISSING 61/61. BTC n_res=80 -1.67R PF 0.962 mais instable (+12.3R 1ere moitie -> -13.9R 2eme) ; XAG n=57 -10.44R PF 0.714

**Actionnable** : Verifier l'export/le param TF de l'EA (le brief dit H4, le log dit H1) et brancher un flux TC pour BTC/XAG sinon ces 2 symboles restent hors du seul filtre qui marche.

**Vérification adverse — CONFIRME** : tf : 789/789 = PERIOD_H1, zero PERIOD_H4 (le brief disait BTC/XAG en H4 — refute par la donnee). BTCUSD : tc_status=TC_MISSING 84/84, |TCbias|>=0.5 : 0/84 (TCbias present mais toujours 0.00) ; XAGUSD : TC_MISSING 61/61, 0 ligne |tcb|>=0.5. Donc jamais ALIGNED ni CONTRA — confirme. BTC resolus n=80 : -1.67R PF 0.962, instable : 1ere moitie de periode (jusqu'au 06/07 13:00) +12.36R PF 1.82 (n=36) -> 2eme moitie -14.03R PF 0.52 (n=44) ; split n/2 identique (+12.28/-13.95). XAG n=57 -10.44R PF 0.714. Chiffres annonces exacts.

### [moyenne] L'edge TC_ALIGNED (prior PF 1.49 confirme a l'identique) survit aux couts (net PF 1.32) mais vit a 87% dans 3 symboles : AUDUSD, USDCHF, USDJPY.

**Chiffres** : ALIGNED n=115 brut +24.83R avg 0.2159 PF 1.491 -> net avg 0.1498 PF 1.316 (t~1.38, pas encore significatif). Top3 : AUD n=15 +8.39R PF 3.10 ; CHF n=11 +7.37R PF 4.34 ; JPY n=6 +5.86R PF 6.87 ; ensemble n=32 +21.63R (net 19.47R), win 75%, gains repartis sur 12 jours distincts. Les 7 autres symboles ALIGNED : n=83 +3.20R PF 1.074, net avg -0.029 PF 0.949

**Actionnable** : Si on ne trade que TC_ALIGNED, le faire d'abord sur AUD/CHF/JPY (toutes cellules n<30 : a confirmer en demo avant tout sizing) ; ALIGNED sur les 7 autres paires ne paye meme pas le spread.

**Vérification adverse — AJUSTE** : Chiffres principaux exacts : ALIGNED n=115 brut +24.83R avg 0.2159 PF 1.491 (prior 1.49 confirme), net avg 0.1498 PF 1.316 t_net=1.38 (t_brut=1.99). Top3 : AUD n=15 +8.39R PF 3.10, CHF n=11 +7.37R PF 4.34, JPY n=6 +5.86R PF 6.87 ; ensemble n=32 +21.63R (net +19.53R, annonce 19.47), win 75.0%, part 87.1%. Autres 7 symboles : n=83 +3.20R PF 1.074, net avg -0.028 PF 0.951 (annonce 0.949). REFUTE sur un point : les gains ne sont PAS repartis sur 12 jours distincts — les 32 trades top3 tiennent sur 9 jours, les gagnants sur 8 jours. La concentration est donc PIRE qu'annonce (3 symboles ex-post parmi 8, n=6-15 chacun, 8 jours). Biais de sous-groupe manifeste : ne pas trader le top3 seul.

### [forte] pair_fit ne discrimine PAS : 'fort' n'est pas meilleur que 'faible', et 'moyen' est le pire — le label est non-monotone donc probablement du bruit.

**Chiffres** : faible n_res=208 avg -0.0770 PF 0.869 ; fort n=406 avg -0.0857 PF 0.850 ; moyen n=135 avg -0.1939 PF 0.696 (net : 0.786 / 0.767 / 0.632)

**Actionnable** : Ne pas utiliser pair_fit comme filtre ni comme input de sizing en l'etat ; revoir sa definition dans l'EA.

**Vérification adverse — CONFIRME** : Exact au dix-millieme : faible n=208 avg -0.0770 PF 0.869 (net 0.786) ; fort n=406 avg -0.0857 PF 0.850 (net 0.767) ; moyen n=135 avg -0.1939 PF 0.696 (net 0.632). Non-monotone confirme. Element aggravant trouve : le label est confondu avec le symbole — EURUSD/GBPUSD n'ont JAMAIS 'moyen' (0 ligne), AUDUSD/USDJPY/NZDUSD n'ont JAMAIS 'faible' ; 'moyen' surponde BTC/CAD/CHF/XAG. Le 'moyen pire' reflete donc en partie la composition symboles, pas un signal propre. Renforce la conclusion bruit/label inutilisable tel quel.

### [moyenne] Les trades a spread anormal (cost_r>0.10, ouverture dimanche/lundi et NZD/CHF) sont massivement perdants meme en brut : un cap de spread relatif ameliore le net.

**Chiffres** : cost_r>0.10 : n=67, avg brut -0.370R, win 25%, total -24.79R ; concentration NZDUSD 34, USDCHF 18, USDCAD 6 ; pics dimanche 21-22h et lundi matin (max : USDCHF 05/07 21:05 spread 300pts = 2.24R de cout). Filtre cost_r<=0.10 : PF net 0.746 -> 0.799 sur n=682

**Actionnable** : Ajouter dans l'EA un garde spread_price <= 10% de (2xATR) au moment du signal (ou skip 1ere heure de semaine) ; gain estime ~+25R brut / 16 jours, surtout NZD/CHF.

**Vérification adverse — AJUSTE** : Coeur confirme : n=67, avg brut -0.3700R (t=-2.86, sd 1.06), win 25.4%, total -24.79R ; concentration NZDUSD 34, USDCHF 18, USDCAD 6 (exact) ; max USDCHF 05/07 21:05 spread 300pts = 2.24R (exact) ; filtre cost_r<=0.10 : net PF 0.746 -> 0.799 sur n=682 (exact), et brut 0.825 -> 0.867. Ce n'est pas juste 'NZD/CHF sont mauvais' : les memes NZD/CHF/CAD a cost_r<=0.10 font avg -0.019R (n=193) vs -0.370R au-dessus du seuil. AJUSTE sur le timing : dimanche+lundi = seulement 31/67 (46%) ; repartition reelle lun 25, MAR 19, dim 6 — mardi est quasi egal a lundi, et les hits du lundi s'etalent sur toute la journee (pas que le matin). Le pic dim 21-22h existe (6 trades) mais est marginal. Caveat : seuil 0.10 choisi ex-post sur ces memes donnees.

### [faible] Contre-signal a surveiller : CONTRA est globalement toxique (PF 0.417) mais USDCAD et GBPUSD en CONTRA ressortent positifs — n minuscule, ne pas agir.

**Chiffres** : CONTRA total n=75 -31.02R PF 0.417 win 22.7% ; exceptions : USDCAD CONTRA n=6 +2.02R PF 2.01 ; GBPUSD CONTRA n=14 +3.01R PF 1.65 ; a l'oppose EURUSD CONTRA n=12 -11.43R PF 0.00 et NZDUSD CONTRA n=9 -9.00R PF 0.00

**Actionnable** : Rien (n<30 partout) ; juste re-mesurer ces 2 cellules au prochain lot avant de conclure que CONTRA est universellement a bannir.

**Vérification adverse — CONFIRME** : Exact : CONTRA n=75, sum -31.02R, PF 0.417, win 22.67%. USDCAD CONTRA n=6 +2.02R PF 2.01 ; GBPUSD CONTRA n=14 +3.01R PF 1.65 ; EURUSD CONTRA n=12 -11.43R PF 0.00 (12 pertes, 0 gain) ; NZDUSD CONTRA n=9 -9.00R PF 0.00. Tous n<30 (n=5 a 14 par symbole) — l'avertissement 'ne pas agir' est justifie : a win-rate 23%, obtenir un sous-groupe n=6 positif parmi 8 symboles est attendu par hasard. Repartition alignement totale coherente : NEUTRAL 559 / ALIGNED 115 / CONTRA 75 = 749.

**Caveats de la dimension** : (1) Fenetre courte : 16 jours (28/06-14/07/2026), un seul regime de marche ; toutes les cellules symbol x align ont n<30 et l'ALIGNED net global n'est pas statistiquement significatif (t~1.38). (2) Couts ESTIMES : spread capture au moment du signal uniquement (pas au fill ni a la sortie), pas de slippage ni swap ; les resolutions OHLC ignorent le spread donc les R bruts sont optimistes d'environ 0.04-0.10R/trade selon la paire. La methode imposee spread/(2xATR) sous-estime ~11% vs spread/|entry-SL| reel (|entry-SL| mediane = 0.90x2ATR) — les deux totaux sont donnes. (3) Le brief annonce BTCUSD/XAGUSD en H4 : le CSV les montre en PERIOD_H1 (789/789 lignes H1) — soit le log tf est faux, soit le brief ; a trancher cote EA avant d'interpreter ces 2 symboles. (4) BTC/XAG sans donnees TC (TC_MISSING 100%) : leur absence d'ALIGNED est un trou de donnees, pas une mesure. (5) 40 signaux PENDING_MORE_BARS exclus. (6) Point size deduit des decimales de prix (USDJPY/XAU/XAG=0.001, BTC=0.01, FX=0.00001) — coherent avec les ordres de grandeur Exness mais non verifie contre les specs broker. (7) Instabilite temporelle forte (BTC +12.3R -> -13.9R entre moities) : aucun classement par symbole n'est fiable pour extrapolation.

---

## Dimension « IA (DeepSeek) & news »

### [forte] ai_verdict ne discrimine toujours rien : ACCEPTE, ATTENDRE et REFUSE ont la même espérance négative

**Chiffres** : ACCEPTE n=50 avg -0.142R PF 0.752 WR 40.0% ; ATTENDRE n=299 avg -0.144R PF 0.754 ; REFUSE n=189 avg -0.173R PF 0.729 ; test de permutation ACCEPTE vs REFUSE : diff +0.030R, p=0.864

**Actionnable** : rien — le prior tient, DeepSeek reste hors de la boucle d'entrée

**Vérification adverse — CONFIRME** : Recalcul exact sur résolus (749/789, PENDING_MORE_BARS=40 exclus) : ACCEPTE n=50 sum -7.12R avg -0.1425 PF 0.752 WR 40.0% sd 1.07 ; ATTENDRE n=299 sum -43.18R avg -0.1444 PF 0.754 WR 36.5% ; REFUSE n=189 sum -32.60R avg -0.1725 PF 0.729 WR 35.4%. Total verdicts résolus = 538 (52/311/207 bruts, non-résolus correctement exclus, pas de n gonflé ; 6 IA_INDISPONIBLE à part, sum -2.15R). Permutation ACCEPTE vs REFUSE (20k iter, seed 42) : diff +0.0300R, p=0.865 (annoncé 0.864, bruit Monte-Carlo). Aucune discrimination, tout est négatif.

### [forte] ai_note = AUC 0.5014, exactement le prior ~0.5 ; la note n'ajoute rien car c'est un simple ré-encodage du verdict

**Chiffres** : AUC(note→win)=0.5014 (196 wins/342 losses), Pearson 0.010, Spearman 0.028 ; mapping déterministe : ACCEPTE=7-8, ATTENDRE=4-6, REFUSE=3-4 ; corr note~mfe_r 0.027

**Actionnable** : rien — inutile de bucketer ou seuiller la note

**Vérification adverse — CONFIRME** : Recalcul indépendant (Mann-Whitney) : AUC(note→win)=0.5014 sur 196 wins/342 losses (n=538, win=result_r>0). Pearson note~result_r 0.0104, Spearman 0.0281, Pearson note~mfe_r 0.0271 — tous exacts. Mapping vérifié par crosstab : ACCEPTE={7:5, 8:45}, ATTENDRE={4:19, 5:155, 6:125}, REFUSE={3:105, 4:84} — quasi déterministe (seul chevauchement : note 4 partagée ATTENDRE/REFUSE, conforme à l'annonce). La variance intra-verdict de la note ne porte aucun signal.

### [faible] Pire : quand l'IA est réellement live (AI_OK), ACCEPTE est le PIRE bucket — anti-signal non significatif mais aucun espoir caché

**Chiffres** : AI_OK & ACCEPTE : n=23 avg -0.415R PF 0.393 WR 26.1% vs AI_OK & ATTENDRE n=106 avg -0.074R PF 0.867 ; le seul ACCEPTE positif (+0.089R n=27) date de la période AI_PENDING (verdicts probablement de cache)

**Actionnable** : n<30 : ne pas conclure à l'inversion, mais surtout ne jamais sur-risquer les ACCEPTE

**Vérification adverse — CONFIRME** : AI_OK & ACCEPTE : n=23 (<30, sous-échantillon faible comme annoncé) sum -9.54R avg -0.4146 PF 0.393 WR 26.1% ; AI_OK & ATTENDRE n=106 avg -0.0736 PF 0.867 ; AI_OK & REFUSE n=86 avg -0.2733 PF 0.597 — ACCEPTE est bien le pire des trois. AI_PENDING & ACCEPTE : n=27 sum +2.41R avg +0.0893 PF 1.186 WR 51.9%, dates 28.06→01.07 (période pending), vs AI_OK&ACCEPTE dates 03-08.07 : la scission période/statut est réelle. Anti-signal non significatif (n=23) mais aucun sous-groupe ACCEPTE live positif trouvé.

### [faible] CONTRE-PRIOR : les signaux news_flag=NEWS sont le seul groupe positif du dataset — mais 43 signaux = 4 événements seulement

**Chiffres** : NEWS n=43 sum +5.93R avg +0.138R PF 1.374 WR 55.8% vs CALME n=323 avg -0.149R PF 0.756 ; permutation p=0.106 (idem à période égale) ; 4 clusters (Warsh/ISM 01.07, NFP 02.07, ISM Services 06.07, FOMC minutes 08.07), 2/4 positifs ; MAE moyen NEWS 1.29 vs CALME 1.64

**Actionnable** : n effectif ≈ 4 événements corrélés → aucune règle à coder ; MAIS réparer le pipeline news_flag (mort depuis le 08.07, que nan/? ensuite) pour accumuler du n — c'est le seul fil positif de la dimension

**Vérification adverse — AJUSTE** : Chiffres descriptifs exacts : NEWS n=43 sum +5.93R avg +0.1378 PF 1.374 WR 55.8% vs CALME n=323 avg -0.1488 PF 0.756 ; MAE 1.29 vs 1.64 ; 4 clusters confirmés (01.07 +3.50R/9, 02.07 NFP -2.08R/20, 06.07 -0.50R/8, 08.07 FOMC +5.00R/6), 2/4 positifs ; permutation brute p=0.113 (≈0.106 annoncé). MAIS la parenthèse « idem à période égale » est réfutée : CALME restreint aux 4 mêmes jours = n=131 avg -0.0381 PF 0.932, diff tombe à +0.176R et p=0.375. Une partie de l'avantage NEWS est un effet « bons jours », pas un effet news. n=43<50, fragile.

### [forte] Mode totalement dégradé (news+macro STALE) = 0 gagnant sur 16, catastrophe mesurée — mais c'est à 100% le weekend BTC 11-12.07

**Chiffres** : MACRO_STALE n=16 : 0 win, -15.15R, avg -0.947 ; P(0/16 | WR global 38.3%)=0.0004 ; NEWS_STALE n=11 ⊂ MACRO_STALE, tous BTCUSDm weekend (12 SL d'affilée) ; weekend 11-12.07 global : n=23 -14.99R WR 13.0% PF 0.217

**Actionnable** : bloquer ou au minimum taguer les signaux émis quand news_status ET macro_status sont STALE (≈ weekend crypto, pipeline down) : coût nul, ~13-15R sauvés sur 16 jours ; cause (weekend vs staleness) indissociable ici mais la réponse opérationnelle est la même

**Vérification adverse — AJUSTE** : Chiffres exacts : MACRO_STALE n=16 (<30), 0 win, sum -15.15R, avg -0.9469, PF 0 ; P(0/16 | WR global 38.3%)=(1-0.3832)^16=0.00044 ; NEWS_STALE n=11 ⊂ MACRO_STALE, 100% BTCUSDm 11-12.07 ; weekend global n=23 sum -14.99R WR 13.0% PF 0.217 — tout confirmé. MAIS l'attribution « 100% weekend BTC 11-12.07 » est inexacte : seulement 12/16 sont BTC 11-12.07 ; les 4 autres sont des FX (USDCHF, 2×NZDUSD, EURUSD) le dimanche 05.07 à 21:05-22:00 (rollover), tous -1R SL_HIT. C'est 100% weekend, mais pas 100% BTC ni 100% 11-12.07.

### [moyenne] AI_STALE reste pire qu'AI_OK même à symboles égaux (BTC+XAG) et hors weekend, mais le contrôle est maigre

**Chiffres** : AI_STALE n=61 avg -0.345R PF 0.501 vs AI_OK n=381 avg -0.055R PF 0.904 ; contrôle BTC+XAG ≥05.07 : STALE -0.345/61 vs OK +0.137/17 (n=17 <30) ; hors weekend 11-12 : STALE -0.221/47 vs OK -0.048/364

**Actionnable** : renforce le point précédent : un contexte périmé accompagne des signaux pires ; surveiller AI_STALE comme drapeau de qualité, pas comme filtre dur (confondu avec BTC/XAG uniquement)

**Vérification adverse — CONFIRME** : AI_STALE n=61 (100% BTC+XAG, 06-13.07) avg -0.3448 PF 0.501 WR 29.5% vs AI_OK n=381 avg -0.0550 PF 0.904 WR 39.4% — exact. Contrôle BTC+XAG ≥05.07 : STALE -0.3448/61 vs OK +0.1369/17 (n=17<30, maigre comme annoncé). Hors weekend 11-12 : STALE -0.2208/47 vs OK -0.0447/364 (annoncé -0.048, écart de 0.003R négligeable). La direction tient partout, mais rien n'est significatif : permutation STALE-OK globale p=0.068, hors weekend p=0.326 — la prudence annoncée est justifiée et même nécessaire.

### [forte] Piège de lecture majeur : les signaux SANS verdict IA paraissent meilleurs, mais c'est un pur effet de période

**Chiffres** : verdict manquant n=205 avg +0.039R PF 1.072 vs avec verdict n=538 avg -0.154R PF 0.744 ; les manquants se concentrent du 09 au 13.07 : global avant 09.07 = -0.151R PF 0.748 (n=546), après = +0.028R PF 1.051 (n=203)

**Actionnable** : corriger la couverture du pipeline verdict (il a cessé de logger après le 08.07 sauf résidus) ; ne jamais comparer avec-IA vs sans-IA sur cette fenêtre sans stratifier par période

**Vérification adverse — CONFIRME** : Verdict manquant (NaN strict) n=205 sum +8.09R avg +0.0394 PF 1.072 vs avec verdict n=538 avg -0.1541 PF 0.744 — exact (6 IA_INDISPONIBLE en sus, -2.15R). Manquants concentrés 09-13.07 : 196/211 ≥09.07. Global avant 09.07 : n=546 avg -0.1514 PF 0.748 ; à partir du 09.07 : n=203 avg +0.0280 PF 1.051 — exact. Test adverse à période égale : <09.07 manquant -0.1497/15 ≈ présent -0.1514/531 (identiques) ; ≥09.07 présent n=7 seulement (-0.357R, inexploitable). L'effet « manquant meilleur » disparaît intra-période : c'est bien la période, pas l'absence de verdict.

**Caveats de la dimension** : Fenêtre de 16 jours, un seul régime de marché, échantillon global perdant (-76.97R sur 749 résolus, PF 0.825) — tous les PF de sous-groupes sont à lire relativement. La coupure du 09.07 (bascule SCALP du prior) coïncide avec l'arrêt du logging verdict/news_flag : les comparaisons avec-vs-sans IA sont contaminées par la période ; les comparaisons INTRA-verdict (ACCEPTE vs REFUSE) sont propres car quasi toutes avant le 09.07. NEWS n=43 mais n effectif ≈ 4 événements corrélés (signaux simultanés multi-paires) — la permutation p=0.106 SURESTIME la significativité car elle suppose l'indépendance. AI_STALE n'existe que sur BTCUSD/XAGUSD (H4, actifs weekend) : impossible de séparer staleness / weekend / symbole. MACRO_STALE inclut 4 signaux Sydney du 05.07 (tous SL) en plus du weekend BTC. n<30 explicitement : AI_OK&ACCEPTE (23), NEWS_STALE (11), MACRO_STALE (16), contrôle BTC+XAG AI_OK (17), IA_INDISPONIBLE (6). EXPIRED (86) porte close_r comme result_r, conformément à la règle. Scripts : C:/Users/hp/AppData/Local/Temp/claude/C--Users-hp-Documents-PROJET-ULTME/be24203e-38f9-4287-aed2-ff7c5da09bdb/scratchpad/etude_work/ai_news.py, ai_news2.py, ai_news3.py.

---

## Dimension « Replay de la porte v2.13 »

### [forte] LE chiffre : la porte v2.13 telle que codee laisse passer 79/749 resolus (10.5%) et rapporte +15.80R, avg +0.200R, PF 1.448, win 51.9%, dans un univers a -76.97R (avg -0.103, PF 0.825) ; les 670 rejetes font -92.77R (avg -0.139)

**Chiffres** : passes: n=79, sum +15.80R, avg +0.200R, med +0.355R, std 1.161, PF 1.448, win 51.9% (37 TP / 34 SL / 8 EXPIRED) ; rejetes: n=670, -92.77R, avg -0.139R, PF 0.771 ; sur les 789 bruts, 85 passeraient (6 encore PENDING)

**Actionnable** : la porte fait exactement son travail de tri sur ces 16 jours ; c'est la reference a suivre en reel : ~5 trades/jour calendaire, esperance mesuree +0.20R/trade

**Vérification adverse — CONFIRME** : Recalcul independant (porte = tc_status==TC_OK ET ALIGNED (|tcb|>=0.5, sens concordant) ET NON contre-H4) : passes n=79 (79/749=10.55%), sum=+15.80R, avg=+0.2000, med=+0.3547, std=1.161, PF=1.448, win=51.9% (37 TP / 34 SL / 8 EXPIRED) — identique au centime. Rejetes n=670, -92.77R, avg=-0.1385, PF=0.771. Univers resolus n=749, -76.97R, avg=-0.1028, PF=0.825. Sur 789 bruts : 85 passent, dont 6 PENDING. Zero doublon signal_id, zero result_r NaN chez les resolus, EXPIRED porte bien close_r==result_r partout. Attaque adverse restante : les 79 passes ne couvrent que 50 timestamps ; dedup 1 signal/timestamp -> n=50, +4.67R, avg +0.093, PF 1.200 seulement — le chiffre annonce est exact mais gonfle par les clusters simultanes correles.

### [forte] Mais ce n'est PAS statistiquement significatif : l'IC95 bootstrap de l'avg_r contient zero

**Chiffres** : t-stat=1.53 ; IC95 avg_r [-0.062, +0.452] ; P(avg_r<=0)=6.6% ; IC95 PF [0.909, 2.328], P(PF<=1)=5.9% ; en unites jour (n=9 jours actifs) t=1.94

**Actionnable** : ne pas monter le risque sur la foi de ces 16 jours ; il faut ~2-3x plus de trades portes pour sortir l'IC de zero — laisser tourner le reel a risque plancher et compter

**Vérification adverse — CONFIRME** : Recalcul (bootstrap 20000, seed 42) : t-stat=1.532 (annonce 1.53). IC95 avg_r=[-0.057, +0.455] — contient bien zero (annonce [-0.062, +0.452], ecart normal de seed). P(avg_r<=0)=6.2% (annonce 6.6%). IC95 PF=[0.897, 2.322] (annonce [0.909, 2.328]), P(PF<=1)=6.2% (annonce 5.9%). En unites jour (n=9 jours actifs) t=1.94 (identique). Conclusion robuste ; elle serait encore plus nette sur la version dedupliquee par timestamp (avg +0.093, n=50).

### [moyenne] CONTREDIT le design : le composant anti-contre-biais-H4 COUTE dans la porte — les 35 signaux TC-alignes qu'il bloque font +10.03R (mieux que les passes)

**Chiffres** : TC_OK & align avant filtre H4: n=114, +25.83R, avg +0.227, PF 1.521 ; passes: n=79, +15.80R, avg +0.200, PF 1.448 ; bloques par contre-H4: n=35, +10.03R, avg +0.287, PF 1.704, win 57.1% ; pourtant le prior global contre-H4 est confirme au centime (tous resolus contre-H4: n=180, -35.95R, avg -0.1997, PF 0.677)

**Actionnable** : le prior contre-H4 ne se transpose pas aux signaux TC-alignes : quand TC est fort et aligne, il domine le biais H4 ; candidat v2.14 = retirer l'exclusion contre-H4 QUAND TC aligne (n=35, a confirmer en shadow avant de coder)

**Vérification adverse — CONFIRME** : Recalcul : TC_OK & ALIGNED avant filtre H4 : n=114, +25.83R, avg=+0.2266, PF=1.521. Bloques par contre-H4 : n=35, +10.03R, avg=+0.2866, PF=1.704, win=57.1% (18 TP/14 SL/3 EXP) — identique. Prior global contre-H4 confirme au centime : n=180, -35.95R, avg=-0.1997, PF=0.677. Reserves adverses : n=35 est a peine >=30 et l'ecart avg bloques (+0.287, std 1.178) vs passes (+0.200) n'est pas significatif ; de plus 34/114 lignes TC_OK&ALIGNED ont htf_bias absent (NaN) et passent le filtre par defaut — le paradoxe de Simpson (filtre bon globalement, couteux dans le sous-groupe aligne) est reel mais fragile.

### [forte] La variante "sans exigence TC_OK-frais" n'est PAS mesurable : TCbias n'existe que quand TC est frais

**Chiffres** : |TCbias|>=0.5 : 202/365 lignes TC_OK, 0/278 TC_STALE, 0/145 TC_MISSING ; TCage max observe = 7.3h (tout est frais) ; la variante sans TC_OK n'ajoute que 1 signal (tc_status NaN, -1.0R) -> n=80, +14.80R, PF 1.408 ; splits TCage<=24/48/72h identiques (aucun >7.3h)

**Actionnable** : rien : impossible de tester la fraicheur avec ce log — l'EA ne journalise pas de TCbias sur TC_STALE/MISSING ; si on veut mesurer un jour, logger le dernier bias connu + son age meme quand stale

**Vérification adverse — CONFIRME** : Recalcul : |TCbias|>=0.5 sur 202/365 lignes TC_OK, 0/278 TC_STALE, 0/145 TC_MISSING — exact. Precision : tcb est techniquement renseigne sur les STALE/MISSING mais vaut toujours 0.00 (max |tcb|=0.0), donc fonctionnellement inexistant pour le seuil 0.5. TCage max=7.3h, aucun >7.3 (splits <=24/48/72h forcement identiques). Variante sans TC_OK : n=80, +14.80R, avg=+0.1850, PF=1.408 ; un seul signal ajoute = XAUUSD SELL tc_status NaN, result_r=-1.0 — tout confirme au centime.

### [forte] Regularite : 9 jours actifs sur 16, 7/9 positifs, mais flux en rafales — pire jour -3.67R, meilleur +4.92R

**Chiffres** : moy +1.76R/jour actif, std 2.72 ; pire 2026.07.08 = -3.67R (7 trades), meilleur 2026.07.06 = +4.92R (10) ; 8.8 signaux/jour actif, max 18 (29/06) ; 0 trade les 01/07, 02/07 (semaine) + week-ends ; cumule jamais negatif (min +2.80R apres J1 actif)

**Actionnable** : en reel, prevoir des journees a 10-18 declenchements et des trous de 2 jours ; le -3.67R/jour observe calibre le pire attendu a risque courant (~0.78%/trade => ~-2.9% de compte ce jour-la)

**Vérification adverse — AJUSTE** : Confirme : 9 jours actifs, 7/9 positifs, moy +1.756R/jour, std 2.717 ; pire 2026.07.08=-3.665R (7 trades), meilleur 2026.07.06=+4.9225R (10) ; 8.78 signaux/jour, max 18 le 29/06 ; 0 trade porte les 01-02/07 (mais 62 signaux bruts chacun de ces jours — c'est la porte qui rejette, pas le flux qui s'arrete) ; cumule fin-de-jour min=+2.795R apres le 29/06. REFUTE partiellement : 'cumule jamais negatif' est faux au niveau trade — le cumul descend a -1.5R le 29/06 (3 points sous zero a 07:00 et 15:00) avant de remonter. Vrai uniquement en granularite fin-de-jour.

### [moyenne] Concentration inquietante : tout le gain vient des BUY et de New York ; NZDUSD est le pire symbole de la porte — et c'est le 1er trade reel

**Chiffres** : BUY +21.31R/45 vs SELL -5.51R/34 ; NewYork +19.03R/30, London -1.89R/15, Sydney -2.16R/5, Tokyo -2.00R/2 ; NZDUSD -5.52R/16 (dont 4 SELL SL_HIT le 07/07, meme jour meme sens) ; 79 passes sur seulement 50 timestamps (clusters de 3-4 simultanes)

**Actionnable** : les clusters simultanes multiplient le risque instantane (jusqu'a 4x le risque unitaire) ; surveiller un cap de risque simultane ; sous-echantillons session/sens trop petits pour filtrer, mais a suivre

**Vérification adverse — AJUSTE** : Chiffres annonces exacts : BUY +21.31R/45 (PF 2.33) vs SELL -5.51R/34 (PF 0.72) ; NewYork +19.03R/30 (PF 3.53), London -1.89R/15, Sydney -2.16R/5, Tokyo -2.00R/2 ; NZDUSD -5.52R/16 = pire symbole ; 79 passes sur 50 timestamps (clusters jusqu'a 4, 7 clusters >=3). AJUSTEMENTS : (1) 'tout le gain vient de NY' omet la session Asia_Sydney_Tokyo : +5.12R/21 (PF 1.51) — deuxieme contributeur positif non mentionne ; omet aussi Overlap_London_NewYork -2.30R/6. (2) 'dont 4 SELL SL_HIT le 07/07' exact (14:00/16:00/19:00/21:01) mais il y en a 7 au total (3 autres le 06/07) — la serie NZDUSD SELL perdante est pire qu'annoncee. (3) Le lien '1er trade reel' n'est pas verifiable dans le CSV. Sous-echantillons Sydney/Tokyo n<30.

### [faible] La porte tient sur les deux sous-periodes, y compris apres le flip SCALP du 09/07

**Chiffres** : avant 09/07: n=62, +9.66R, avg +0.156, PF 1.341 ; depuis 09/07: n=17 (<30), +6.15R, avg +0.362, PF 1.878, win 58.8% ; prior TC_ALIGNED PF~1.49 n=115 confirme (rejoue: n=114-115, PF 1.521)

**Actionnable** : pas de signe de degradation recente ; le n=17 post-09/07 est trop petit pour conclure a une amelioration

**Vérification adverse — CONFIRME** : Recalcul : avant 09/07 n=62, +9.66R, avg=+0.1557, PF=1.341 ; depuis 09/07 n=17 (<30, faible), +6.15R, avg=+0.3615, PF=1.878, win=58.8% — identique. Prior TC_ALIGNED rejoue : avec TC_OK n=114 PF=1.521, sans exiger TC_OK n=115 PF=1.491 (le n~115/PF~1.49 du prior correspond a la version sans TC_OK). Flip SCALP verifie en passant : avant 09/07 n=82 -25.63R (PF 0.535), depuis n=108 +14.58R (PF 1.265) — proche des priors (-25.6R/+14.6R). Aucune refutation, mais n=17 post-flip interdit toute conclusion ferme sur la sous-periode recente.

### [forte] Exposition pendante au moment du passage en reel : 6 signaux non resolus passent la porte, mark -1.84R

**Chiffres** : 6 PENDING_MORE_BARS (13-14/07): USDCHF BUY x2, EURUSD SELL, GBPUSD SELL, NZDUSD BUY x2 (dont les 2 NZDUSD 03:00/04:00 du 14/07, close_r -0.17/-0.41) ; le trade reel 04:54 correspond a cette vague NZDUSD BUY

**Actionnable** : le +15.80R est un plancher ferme ; suivre la resolution de ces 6 pour la comptabilite finale des 16 jours

**Vérification adverse — CONFIRME** : Recalcul : exactement 6 PENDING_MORE_BARS passent la porte (sur 40 pendants au total) : USDCHF BUY 13/07 21:00 (close_r -0.3374), EURUSD SELL 21:01 (-0.3099), GBPUSD SELL 21:02 (-0.2715), USDCHF BUY 23:00 (-0.3429), NZDUSD BUY 14/07 03:00 (-0.1685) et 04:00 (-0.4057). Mark total = -1.836R ~ -1.84R. Composition et close_r NZDUSD identiques a l'annonce. Le rapprochement avec le trade reel de 04:54 est chronologiquement coherent avec la vague NZDUSD BUY mais non verifiable dans ce CSV (aucune colonne trade reel).

**Caveats de la dimension** : Fenetre unique de 16 jours (28/06-14/07), un seul regime de marche, pas d'OOS : le PF 1.448 n=79 n'est pas significatif a 95% (IC95 avg_r contient 0 ; P(edge nul ou negatif) ~6-7%). Le n effectif est plus petit que 79 : 50 timestamps uniques et 37 paires jour-symbole (rafales correlees, ex. 4 SELL NZDUSD le 07/07) ; le t-stat en unites jour n'est que 1.94 sur 9 jours. Les result_r shadow n'incluent ni slippage ni cout de swap reels ; EXPIRED (8 passes) compte le close_r, pas un trade complet. 6 passes encore PENDING (-1.84R en mark) peuvent bouger le total. La comparaison "sans TC_OK-frais" est structurellement impossible : l'EA ne journalise TCbias/TCage que quand TC est frais (0 bias exploitable sur 423 lignes STALE/MISSING) — absence de preuve, pas preuve que la fraicheur est inutile. Le resultat contre-intuitif du filtre H4 (bloques = +10.03R, n=35) est fragile (n juste au-dessus de 30, concentre sur quelques jours) : a re-mesurer avant tout changement de code. Priors TC_ALIGNED (PF~1.49 n=115) et contre-H4 global (-0.20R n=180) tous deux reproduits exactement, ce qui valide le parsing.

---
