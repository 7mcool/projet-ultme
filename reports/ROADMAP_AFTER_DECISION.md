# ROADMAP_AFTER_DECISION — Que faire apres le rejet de la piste SLM

Verdict : piste SLM **REJETEE** (voir REPORT_FINAL_DECISION.md). Aucune base technique robuste trouvee
sur H1/H4/D1, majeures + or. Trois voies possibles, de la plus honnete a la plus speculative.

## Voie 1 (recommandee) — Acter la verite et changer de nature de probleme
Le projet a prouve qu'un EA **purement technique mono-strategie** ne degage pas d'edge robuste ici. Plutot
que de re-assembler les memes briques, changer un parametre de fond :
- **Donnees / marche** : tester d'autres instruments (indices, crypto) ou un autre broker/spreads — l'edge
  price-action peut exister la ou les couts/structures different. (Mesure d'abord avec EA_V5_RESEARCH.)
- **Horizon** : le projet a montre des couts relatifs ecrasants en H1 ; D1 manque de trades. Un vrai test
  **swing multi-mois** demande plus d'historique que le compte trial ne fournit -> a confirmer.
- **Edge non technique** : passer la valeur ajoutee du cote **execution/risk management** (ce qui marche
  deja : garde-fous, sizing) plutot que de la prediction directionnelle (qui ne marche pas).

## Voie 2 — Dernier test de confirmation : V7 multi-regime (pre-autorise par l'utilisateur)
Construire `EA_V7_MULTI_REGIME_LAB` : detecter le regime (trend/range/breakout/liquidite/danger), router
vers un module par regime, ne pas trader si flou/dangereux, **tester chaque module isole** (comme l'ablation
V6B), risque fixe 1 %, Forex et XAU separes, classement par regime/paire/TF/periode.
- **Attente honnete** : faible probabilite de succes (les briques composantes n'ont pas d'edge isolement),
  mais c'est le test qui ferme proprement l'hypothese « le probleme etait qu'on forcait une seule strategie ».
- **Critere** : meme barre que Phase C (>= 2 marches positifs 12m ET 3 ans, PF > 1.15, DD < 15 %, samples
  suffisants). Si V7 echoue aussi -> arret definitif de la piste technique (Voie 1).

## Voie 3 — Exploiter le seul signal constant, prudemment (NON recommandee seule)
EURJPY est la seule paire positive de bout en bout en V6C (H4 + D1). Ce n'est PAS un edge (1 paire), mais
ca peut servir de **cas d'etude** : utiliser EA_V5_RESEARCH (qui ne trade pas) pour disséquer POURQUOI
EURJPY repond a la structure et pas les autres. Si une cause structurelle claire emerge ET se retrouve sur
>= 1 autre paire -> nouvelle hypothese a tester. Sinon -> abandonner.

## Garde-fous maintenus quel que soit le choix
- Compte reel BLOQUE. Pas de martingale/grid. Risque fixe pour juger (jamais adaptatif pour evaluer un edge).
- Toute nouvelle piste doit passer le **meme protocole** : OOS strict, >= 2 marches, 12m ET 3 ans, samples
  suffisants, hors-optimisation. Pas de deploiement demo sans base validee.

## Recommandation
**Voie 1 maintenant**, avec **Voie 2 (V7) seulement si tu veux la confirmation finale** avant d'acter
l'arret. Ne pas investir dans un deploiement : aucune base ne le merite a ce jour.
