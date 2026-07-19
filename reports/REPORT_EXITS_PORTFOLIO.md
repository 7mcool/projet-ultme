# REPORT_EXITS_PORTFOLIO — Sorties (trailing/partiel) & portefeuille multi-flux

Questions : (a) tenir plus longtemps / trailing / partiel multiplient-ils mieux que TP fixe 1R ?
(b) prendre plusieurs positions en même temps (portefeuille) multiplie-t-il, à quel coût en drawdown ?
(c) le code de gestion de sortie est-il fiable ? — Mesuré, costé (commission 3.5 $/lot/sens), risque 1 % composé.
Workflow `ag-exits-portfolio` (3 analyses parallèles + synthèse). EA = `src/EA_AG_TRADER.mq5` (modes ExitMode 0/1/2).

## (a) Modes de sortie — AlphaGo+sweep, EUR & GBP, 3Y + TEST(OOS)
EURUSDm : FIX1R +6.90 % (PF 2.62, DD 1.2 %) | PARTIAL +7.69 % (PF 2.58) mais **perd l'OOS** | TRAIL +6.98 % | FIX2R/3R ~équiv. 3Y.
GBPUSDm : **FIX1R = SEUL mode positif** (+6.22 % 3Y / +0.41 % TEST). TRAIL −3.97 %, PARTIAL −2.33 %, FIX2R −0.26 %, FIX3R −1.02 % (tous PF < 1, DD pire).

**Verdict (a) : NON.** L'edge CHoCH/AGT est un edge de **timing court, pas de runner** — laisser courir rend le R aux pertes.
FIX1R domine robustement. PARTIAL gagne *marginalement* sur EURUSDm 3Y mais perd OOS et repose sur 4-7 trades (non significatif).
→ **Garder FIX1R par défaut.** PARTIAL = option pair-specific EURUSDm (défaut OFF, à reconfirmer démo). TRAIL/FIX2R/FIX3R **rejetés**.

## (b) Portefeuille — 4 flux sur 1 compte 1000 $, risque 1 % équité courante, 3Y
| Configuration | Équité fin. | Net % | maxDD % | N max simultané | Pic risque ouvert |
|---|--:|--:|--:|--:|--:|
| SOLO AGT EURUSD | 1093 | +9.3 | 2.0 | 1 | 1 % |
| SOLO AGT GBPUSD | 1093 | +9.3 | 2.0 | 1 | 1 % |
| SOLO CHoCH EURUSD | 1212 | +21.2 | 6.8 | 1 | 1 % |
| SOLO CHoCH USDJPY | 1287 | +28.7 | 6.8 | 1 | 1 % |
| **PORTEFEUILLE (4)** | **1858** | **+85.8** | **11.5** | **4** | **4 %** |
| CHoCH pair (EUR+JPY) | 1556 | +55.6 | 10.6 | 2 | 2 % |
| AGT pair (EUR+GBP) | 1194 | +19.4 | 2.0 | 2 | 2 % |
| moins corrélé (JPY+GBP) | 1407 | +40.7 | 8.7 | 2 | 2 % |

**Verdict (b) : OUI, c'est LE vrai levier mesuré** — +85.8 % vs +28.7 % du meilleur solo, et **au-dessus de la somme arithmétique** des solos (compounding sur équité partagée). maxDD 11.5 % vs 17.6 % en empilement naïf → diversification réelle mais **partielle**. **Coûts/réserves durs :**
- **Risque instantané ×4** : aux pics, 4 flux ouverts ensemble = **4 % de l'équité d'un coup** (le « 1 % par signal » devient « 4 % par marché »).
- **Concentration EURUSD** : présent dans 2 flux (AGT+CHoCH), **11 fenêtres même direction** = pari doublé, non couvert. EUR/GBP ≈ même pari USD.
- **Plancher optimiste** : maxDD réalisé (mark-to-close), AGT fragile (n=21-23, winrate 70 % probablement sur-optimisé), 3 ans calmes → un cluster adverse simultané ferait nettement pire.

## (c) Fiabilité du code de sortie — AUDIT
**OUI, fiable, pas de bug critique** (refait par l'agent de synthèse, le reviewer dédié ayant échoué) :
- Sorties = **vérité broker** (`OnTradeTransaction`, `DEAL_*`), commission synthétique cohérente, motif SL/TP réel.
- Partiel correct (`FloorToStep`, garde `minLot<=closeVol<posVol`, breakeven, trailing reliquat) ; anti-look-ahead OK (shift 1) ;
  **ExitMode=0 reproduit exactement FIX1R validé** (régression vérifiée : EXIT_FIX1R_EURUSDm_3Y = 21 tr, +69.04, PF 2.62, identique).
- Réserve (pas bug) : `g_partialDone` = état mémoire EA → re-vérifier en démo après redémarrage/recompile en position ouverte.

## Recommandation
- **Garder** : FIX1R par défaut ; principe **portefeuille de flux PEU corrélés** comme moteur de croissance ; code de sortie tel quel.
- **Option défaut OFF** : PARTIAL sur EURUSDm seul ; `RequireOBContext` ON sur EURUSDm (déjà acté).
- **Rejeter** : TRAIL, FIX2R, FIX3R ; empiler EURUSD via 2 flux même sens ; traiter AGT comme « validé » tant que n≈20.
- **Vrai levier = compounding × breadth d'edges peu corrélés**, PAS un mode de sortie ambitieux ni le risque empilé.
  Prochain chantier mesurable : (1) **plafond d'exposition agrégée** (~2-3 % de risque ouvert simultané, pas 4 % libre),
  (2) ajouter des flux **réellement décorrélés** (éviter doublon EURUSD/USD). Ne pas confondre +85.8 % backtest avec un objectif.
- Charte respectée : 1 position/symbole, pas de grid/martingale, démo d'abord, aucun réel.
