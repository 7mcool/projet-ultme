# SYNTHÈSE FINALE — De la recherche close à la première base validée (CHoCH H4)

Date : 2026-06-17. Clôt l'arc de recherche ouvert après le rejet de V1→V7.

## Le chemin (mesurer avant de coder)
1. **V1→V7 toutes rejetées** : aucune architecture d'EA ne corrigeait des entrées à ~50 %.
2. **Recherche pattern (H1)** — `REPORT_PATTERN_RESEARCH.md` : 10 familles techniques + contrôle Lune mesurées
   sans trader (~127 000 setups). Toutes à 49–50 % → **bruit pur**, la Lune (contrôle) en plein peloton. Cela
   explique mécaniquement l'échec de V1→V7 : le signal d'entrée H1 est un pile-ou-face.
3. **Effet horizon** — `REPORT_HORIZON_RESEARCH.md` : re-mesure en H4/D1. **CHoCH H4** se détache (+0.090R),
   positif **5/5 instruments** in-sample, et tient **out-of-sample** (DEV +0.094 → TEST +0.080). Première fois
   du projet qu'un signal passe généralisation ET OOS.
4. **Trader chiffré** — `REPORT_CHOCH_H4_COSTED.md` : EA_CHOCH_H4, risque fixe 1 %, coûts réels.

## Le résultat (ce qui survit aux coûts)
| Test | EURUSDm | USDJPYm | Autres |
|------|:-------:|:-------:|:------:|
| 3 ans + DEV + TEST positifs | ✅ | ✅ | GBPUSD non robuste ; EURJPY/XAU coupés par garde-fou DD |
| PF > 1.15 (3 ans ET 12 m) | ✅ (1.32 / 1.51) | ✅ (1.19 / 1.31) | — |
| Every-tick (fills réels) | ✅ identique | ✅ (DEV plus mince) | — |
| Commission Raw conservatrice | ✅ PF ≥ 1.17 | ✅ sauf DEV 1.10 | — |
| Robustesse params (12 configs) | ✅ **12/12 positives** | 8/12 (échecs = swing 3/3) | — |

**Verdict : GARDER (conditionnel), périmètre {EURUSDm, USDJPYm}.** EURUSD = base solide ; USDJPY = edge réel mais
plus fragile (sensible swing + coûts). 2 marchés sur 5 → edge réel mais **étroit**, pas universel.

## Ce qui a rendu ce résultat crédible (méthode)
- **Mesure avant codage** (jamais trader pour "voir"), **contrôle de bruit** (Lune), **risque FIXE** (jamais
  adaptatif pour juger), **out-of-sample** strict, **coûts réels** (spread + commission), **balayage de
  robustesse** (anti-surajustement), **pré-désignation** : les 2 gagnants étaient déjà les 2 plus forts de la
  mesure → pas du cherry-picking a posteriori.
- Anti look-ahead vérifié dans l'EA (décisions sur bougie clôturée, swings confirmés).

## Limites assumées (ne pas surinterpréter)
- 2/5 instruments seulement ; la généralisation 5/5 de la mesure brute ne survit pas entière en P&L.
- Backtest broker unique (Exness), historique limité, échantillons TEST par paire modestes.
- Pas encore de démo réelle ni de walk-forward glissant multi-fenêtres.

## Statut de clôture
- **Recherche : objectif atteint** — le projet dispose enfin d'**une base sérieuse, validée en backtest**, après
  avoir prouvé rigoureusement que la plupart des pistes étaient du bruit.
- **Livrables** : `src/EA_CHOCH_H4.mq5`, `sets/EA_CHOCH_H4_validated.set`, `tools/{rank_choch,sweep_choch}.ps1`,
  rapports `REPORT_PATTERN_RESEARCH / REPORT_HORIZON_RESEARCH / REPORT_CHOCH_H4_COSTED / SYNTHESE_FINALE_CHOCH`.
- **Prochaine étape (hors de cette clôture)** : forward-test **démo** sur EURUSD (+ USDJPY) ; comparer backtest
  vs démo (spread/exécution/sessions) avant toute idée de réel.
- **Sécurité (inchangée, non négociable)** : backtest/démo uniquement, compte réel en lecture seule, garde-fous
  intacts (`AllowDemoOnly=true`), aucun ordre réel. Cf `CLAUDE.md` et `docs/CLAUDE_SAFE_FINAL.md`.
