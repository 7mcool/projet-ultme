# Order Flow crypto — moteur d'analyse (Python)

Moteur d'**analyse Order Flow** pour cryptomonnaies, alimenté par les **flux publics gratuits** de Binance
(aucune clé requise). Il calcule en temps réel qui domine (acheteurs/vendeurs), la liquidité du carnet,
les déséquilibres, les grosses transactions, et un **score de pression [-100, +100]**. Alertes via Telegram,
persistance optionnelle dans Postgres. **Outil d'aide à l'analyse — jamais un ordre, aucune promesse de gain.**

> Décision d'architecture (17/07) : le projet n'a **pas d'app web** → on livre d'abord le **moteur Python**
> (dans la stack existante) ; l'**UI web riche** (footprint/heatmap visuels) viendra ensuite en phase séparée.

## Ce qui est livré (MVP)

- **Adaptateur Binance** public (spot) : REST `exchangeInfo`/`depth`/`trades` + WebSocket combiné `aggTrade` + carnet partiel `depth20`, avec **reconnexion + backoff** et **résolution de l'agresseur**.
- **Indicateurs purs** (testés) : Delta, CVD, Order Book Imbalance, Volume Profile (POC/VAH/VAL), Footprint, VWAP, seuil de grosse transaction par **percentile** (jamais une valeur fixe universelle), vitesse des transactions.
- **Score de pression** [-100, +100] à pondérations configurables, avec les facteurs qui l'ont produit.
- **Alertes** (score extrême, pression du carnet, grosse transaction) avec **cooldown** ; envoi Telegram optionnel.
- **Postgres** optionnel (bougies + alertes, rétention). Vide = calcul en mémoire seulement.

## Arborescence

```
services/orderflow/
├── orderflow/ (config, endpoints, normalize, indicators, engine, storage, alerts, telegram, main, providers/)
├── tests/  migrations.sql  Dockerfile  docker-compose.yml  .env.example  requirements.txt
```

## Installation & lancement

```bash
cd services/orderflow
cp .env.example .env           # CRYPTO_SYMBOLS, (option) CRYPTO_DATABASE_URL, CRYPTO_TELEGRAM_*
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m orderflow.main       # se connecte à Binance public et calcule en direct
```

Avec Docker :
```bash
docker compose up -d --build
docker compose logs -f
```
Pour écrire dans le Postgres trading partagé : décommente le bloc `networks` du `docker-compose.yml`
(réseau `trading-pg_default`) et renseigne `CRYPTO_DATABASE_URL`.

## Tests

```bash
pip install pytest
pytest -q         # indicateurs, moteur, parsing Binance — jeux déterministes, hors-ligne
```

## Les indicateurs, en clair

- **Delta** : volume des achats agressifs − ventes agressives. Positif = acheteurs dominent la barre.
- **CVD** (Cumulative Volume Delta) : somme continue des deltas. Une **divergence** prix↑/CVD↓ = hausse peu soutenue (observation, pas une certitude).
- **Order Book Imbalance** : pression du carnet dans [-1, +1]. Se lit sur 5/10/20 niveaux (configurable).
- **Volume Profile** : volume par niveau de prix → POC (le plus échangé), VAH/VAL (zone de valeur 70 %).
- **Grosse transaction** : seuil relatif (percentile des transactions récentes), pas une valeur fixe identique pour toutes les cryptos.
- **Score de pression** : synthèse pondérée des signaux ci-dessus, dans [-100, +100]. **Ne se transforme jamais en ordre.**

Limites : un déséquilibre à faible volume n'est pas significatif ; les divergences produisent de faux signaux ;
le carnet partiel (top-N) ne voit pas toute la profondeur.

## Sécurité

- Données **publiques uniquement**, aucune clé nécessaire (les variables `BINANCE_API_*` restent facultatives, lecture seule si un jour requises).
- Aucun secret dans le code / les logs / Git (`.env` et `data/` gitignorés). Aucune exécution d'ordre.

## Endpoints & vérification

URLs / limites dans `orderflow/endpoints.py`, **vérifiées le 2026-07-17** contre la doc officielle Binance.
Ne jamais inventer d'endpoint : mettre à jour ce fichier si l'API change.

## Limites connues & extensions prévues

- Carnet **partiel** (top-N) au lieu du carnet complet par diff-depth + numéro de séquence (§18.8) — à ajouter.
- **Spot** seulement : futures (OI, funding, liquidations via `@forceOrder`) = extension Binance futures / Bybit.
- Adaptateurs **Bybit / OKX / Kraken / Coinbase** + **bascule automatique** = à ajouter (interface `CryptoMarketDataProvider` déjà en place).
- **UI web** (footprint/heatmap/volume-profile visuels, page `/order-flow`, API interne + WS) = phase suivante.
- Mode **replay** déterministe (rejouer un historique) = à ajouter pour tester alertes/divergences.
