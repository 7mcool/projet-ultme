"""IA de trading AUTONOME en PAPER (shadow) — s'entraîne en continu sur les données du présent.

Principe : apprentissage PRÉQUENTIEL (« prédire puis apprendre »). À chaque bougie H1 clôturée, l'IA
prédit AVANT de connaître la suite ; elle n'apprend de cette bougie qu'une fois le résultat connu.
Toute sa performance mesurée est donc hors-échantillon, y compris le rattrapage initial (backfill).

Liberté totale DANS la Zone 1 (CLAUDE.md) : l'IA choisit seule son style (largeur de stop, R:R,
horizon), son sens, son instrument, le moment — et peut choisir de NE PAS trader. Ce qu'elle ne
touche pas : le juge (coûts, remplissages conservateurs, ordre temporel), l'argent réel (Zone 2 =
décision explicite de l'utilisateur), et les garde-fous compte (actifs par défaut, coupables par
l'utilisateur via AI_TRADER_GUARDS=0).
"""
