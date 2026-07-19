# OMNI Telegram Bot — DeepSeek + supervision (lecture seule)

Bot Telegram (aiogram 3) qui permet de **discuter avec DeepSeek** et de **consulter** l'état du système
de trading OMNI (tableau de bord, positions, historique, signaux) — le tout en **français simple**.

> **Sécurité intégrée** : le bot est **privé** (liste blanche d'IDs), il ne **modifie aucun trade** et
> l'IA n'exécute **jamais** d'action de trading — elle explique et propose. Les actions sensibles
> (fermer une position, changer le risque, activer le réel) seront ajoutées **plus tard**, après validation,
> via un pont de commande vers l'EA + confirmation obligatoire.

## Fonctionnalités (version actuelle)

- 💬 **Discussion DeepSeek** : conversation, historique par utilisateur, contexte limité, « en train d'écrire »,
  découpage des longs messages, gestion d'erreurs claire.
- 🧠 Actions guidées : résumer la journée, analyser les résultats, expliquer un trade, expliquer un signal refusé.
- 📊 **Lecture seule** : tableau de bord, dernières entrées, historique des trades, signaux (statut + raison), état système.
- ⚙️ Préférences par utilisateur (langue, style, rôle IA, taille du contexte, historique on/off, suppression des données).
- 🔐 Rôles **admin** / **lecture seule**, anti-spam, aucune clé dans les logs.

## Arborescence

```
services/omni-telegram-bot/
├── README.md  .env.example  requirements.txt  Dockerfile  docker-compose.yml  .gitignore
├── bot/
│   ├── main.py          # entrée (polling)
│   ├── config.py        # variables d'environnement
│   ├── db.py  models.py # base du bot (SQLite/Postgres) : users, conversations, logs
│   ├── deepseek.py      # client DeepSeek (retry, timeout, jamais de clé loggée)
│   ├── trading.py       # LECTURE SEULE de la base trading (forward_trades)
│   ├── security.py      # liste blanche + rôles + anti-spam
│   ├── keyboards.py texts.py
│   └── handlers/ (common, chat, dashboard, settings, admin)
└── tests/ (config, texts, menus, deepseek)
```

## 1. Créer le bot Telegram (BotFather)

1. Sur Telegram, parle à **@BotFather** → `/newbot` → choisis un nom et un @username.
2. BotFather te donne un **token** (`123456:ABC-...`). C'est `TELEGRAM_BOT_TOKEN`.
3. Tu peux aussi **réutiliser le token du bot qui t'envoie déjà les notifs OMNI** (tu discuteras avec le même bot).
   *(Le script `monitor.sh` ne fait qu'envoyer ; ce bot fait du polling — pas de conflit.)*

## 2. Trouver ton identifiant Telegram

Parle à **@userinfobot** : il te donne ton `id` numérique. Mets-le dans `TELEGRAM_ADMIN_IDS`.

## 3. Clé DeepSeek

La clé existe déjà sur le VPS sous le nom `DEEPSEEK_KEY` (fichier `infra/vps/mt5-monitor/monitor.env`).
Copie **la même valeur** dans `DEEPSEEK_API_KEY`. Ne la mets jamais dans le code ni sur GitHub.

## 4. Configurer le `.env`

```bash
cd services/omni-telegram-bot
cp .env.example .env
# puis édite .env : TELEGRAM_BOT_TOKEN, TELEGRAM_ADMIN_IDS, DEEPSEEK_API_KEY (+ TRADING_DATABASE_URL si tableau de bord)
```

## 5. Lancer SANS Docker (développement)

```bash
python3.12 -m venv .venv && source .venv/bin/activate   # (Windows : .venv\Scripts\activate)
pip install -r requirements.txt
python -m bot.main
```

## 6. Lancer AVEC Docker

```bash
docker compose up -d --build
docker compose logs -f
```

Les données du bot (SQLite) sont dans `./data` (monté en volume).

## 7. Déploiement sur VPS Ubuntu

```bash
scp -r services/omni-telegram-bot vps:/opt/omni-telegram-bot
ssh vps
cd /opt/omni-telegram-bot
cp .env.example .env && nano .env      # remplir les valeurs
docker compose up -d --build
```

**Pour activer le tableau de bord** (lecture de `trading-pg-db-1`) : le conteneur du bot doit être sur le
**même réseau Docker** que la base Postgres de trading.

```bash
docker inspect -f '{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}' trading-pg-db-1
```

Reporte le nom du réseau dans `docker-compose.yml` (bloc `networks:` commenté) et mets dans `.env` :
`TRADING_DATABASE_URL=postgresql+asyncpg://trading:<motdepasse>@trading-pg-db-1:5432/trading`

## 8. Commandes de test

```bash
pip install pytest
pytest -q          # tests hors-ligne (config, textes, menus, prompt DeepSeek)
# Test de connexion DeepSeek réel (nécessite la clé) :
DEEPSEEK_API_KEY=xxx pytest -q tests/test_deepseek.py -k integration
```

Dans Telegram : `/start` → le menu doit apparaître. `/chat` puis un message → réponse de l'IA.
Admin → 🔐 Administration → 🧪 Test DeepSeek.

## 9. Commandes & menus

| Commande | Rôle |
|---|---|
| `/start` | accueil + menu |
| `/menu` | menu principal |
| `/chat` | mode discussion IA |
| `/reset` | nouvelle conversation |
| `/history` | mes conversations |
| `/settings` | préférences |
| `/help` | aide |

Menu principal : Discuter · Nouvelle conversation · Tableau de bord · Positions · Historique · Signaux ·
État système · Paramètres · Profil · Aide · (Administration pour l'admin).

## 10. Tableau des permissions

| Action | Lecture seule | Admin |
|---|:--:|:--:|
| Discuter avec l'IA | ✅ | ✅ |
| Tableau de bord / positions / historique / signaux | ✅ | ✅ |
| Modifier ses préférences | ✅ | ✅ |
| Statistiques / erreurs / test DeepSeek | ❌ | ✅ |
| Fermer une position / changer le risque | ❌ (à venir, après validation) | ❌ (à venir) |

## 11. Sécurité

- Bot **privé** : seuls les IDs de `TELEGRAM_ADMIN_IDS` / `TELEGRAM_READONLY_IDS` passent (sinon accès refusé).
- **Anti-spam** : `RATE_LIMIT_PER_MINUTE` requêtes/minute/utilisateur.
- **Aucune clé** dans les logs ni les messages. `.env` et `data/` sont dans `.gitignore`.
- L'IA **n'exécute aucune action** de trading ; le plafond de risque final reste géré par l'EA.

## 12. Sauvegarde & retour arrière

- **Sauvegarde** : copier `data/bot.db` (SQLite) — c'est toute la mémoire du bot.
- **Retour arrière** : `docker compose down` puis relancer l'image précédente, ou restaurer `data/bot.db`.
- Le bot est **isolé** : l'arrêter n'affecte ni l'EA, ni les notifications `monitor.sh`, ni la base trading.

## 13. Problèmes fréquents

| Symptôme | Cause probable | Solution |
|---|---|---|
| « Accès refusé » | ton ID n'est pas dans `.env` | ajoute-le à `TELEGRAM_ADMIN_IDS`, relance |
| Le bot ne répond pas | token faux, ou un autre processus fait déjà du polling | vérifie `TELEGRAM_BOT_TOKEN`, un seul polling par token |
| « DeepSeek indisponible » | clé absente/invalide ou réseau | vérifie `DEEPSEEK_API_KEY`, teste via 🧪 |
| Tableau de bord « non connecté » | `TRADING_DATABASE_URL` vide ou mauvais réseau | renseigne l'URL + même réseau Docker que Postgres |

## 14. À venir (staged, après validation)

- Pont de commande **bot → EA** (fichier de commande lu par l'EA) pour : fermer une position, passer au breakeven,
  suspendre les nouvelles entrées, ajuster le risque — **chaque action avec confirmation**, jamais d'activation réelle automatique.
- Diffusion admin (broadcast) avec confirmation.
- Solde/positions en **direct** via le pont MT5.
