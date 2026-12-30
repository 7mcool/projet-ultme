# ULTME — Sovereign Macro Intelligence

> **Laboratoire financier autonome.** Analyse macro long terme, exécution automatique via
> Exness Trading API, intelligence artificielle locale (Ollama), auto-amélioration continue.
> Pas un robot de scalp — un investisseur augmenté par l'IA.

---

## Statut : Phase 0 — Foundation (2026-12-30)

| Composant | Statut |
|---|---|
| Design ULTME complet | ✅ Rédigé |
| Exness API — clé obtenue | ✅ |
| Repo structuré | ✅ |
| Ollama local | ⏳ À installer |
| Couche Data (yfinance + FRED) | ⏳ Phase 1 |
| Signal Engine | ⏳ Phase 1 |
| Premier trade démo | ⏳ Semaine 2 |

---

## Vision

L'histoire l'a prouvé : un investisseur long terme bat systématiquement un trader actif.
Buffett, Dalio, Druckenmiller — peu de trades, bien analysés, R:R de 1:10 à 1:20,
positions tenues des semaines à des mois.

ULTME applique ce principe, 100 % automatisé et augmenté par l'IA :
- **Analyse macro hebdomadaire** : FRED, COT reports, structure W1/D1
- **Timing d'entrée précis** : OB/FVG H4 dans le sens du biais macro
- **Self-improving** : chaque dimanche, l'IA analyse ses propres trades et propose des améliorations
- **Capital protégé** : circuit-breakers non contournables

---

## Architecture

```
DATA LAYER          yfinance · FRED · CFTC COT · NewsAPI
     ↓
SIGNAL ENGINE       Biais W1/D1 · CHoCH H4 · OB/FVG
     ↓
INTELLIGENCE        Ollama local (deepseek-r1:7b) — analyse macro
     ↓
STRATEGY REGISTRY   SQLite — cycle lab → production
     ↓
EXECUTOR            Exness Trading API (api.exness.com)
     ↓
SUPERVISION         Telegram · Dashboard · SQLite logs
```

**Design détaillé :** [`docs/superpowers/specs/2026-12-30-ultme-sovereign-design.md`](docs/superpowers/specs/2026-12-30-ultme-sovereign-design.md)

---

## Structure du Projet

```
ultme/                      # Système ULTME (nouveau)
├── core/
│   ├── data_layer/         # Couche 1 — sources de données
│   ├── signal_engine/      # Couche 2 — détection structure prix
│   ├── intelligence/       # Couche 3 — LLM macro analyst
│   ├── registry/           # Couche 4 — cycle de vie stratégies
│   ├── executor/           # Couche 5 — Exness API
│   └── supervisor/         # Couche 6 — logs, Telegram, dashboard
├── strategies/             # Implémentations des stratégies
│   └── macro_swing/        # Stratégie 1 (Phase 1)
├── config/
│   └── .env.example        # Variables d'environnement
└── data/                   # SQLite + logs (gitignored)

docs/                       # Documentation
├── superpowers/specs/      # Design documents
formations/                 # Méthode SMC/ICT (référence)
backups/originals/          # Ancien code MT5/MQL5 (archivé)
services/                   # Anciens services Python (archivés)
```

---

## Prérequis

```bash
# Python 3.11+
pip install -r ultme/requirements.txt

# Ollama (IA locale gratuite)
# → https://ollama.com/download
ollama pull deepseek-r1:7b

# Variables d'environnement
cp ultme/config/.env.example .env
# Remplir : EXNESS_API_KEY, EXNESS_API_SECRET, FRED_API_KEY, TELEGRAM_BOT_TOKEN
```

---

## Contraintes

| Élément | Décision |
|---|---|
| Broker | Exness |
| API | Trading API (api.exness.com) |
| Compte actif | Démo #11001405894 |
| Budget mensuel | ≤ $5 (Ollama local = $0) |
| Intervention humaine | Minimale |
| Passage réel | Décision explicite uniquement |

---

## Mémoire du Projet — Ce qu'on a Mesuré

**MORT (ne jamais refaire) :** scalp H1 (PF 0.82), grid/martingale (ruine), news-sizing (négatif), filtrage IA binaire (AUC 0.50), trailing (perdant).

**PROUVÉ (base de départ) :** CHoCH H4 EURUSD (PF 1.36), USDJPY (PF 1.27), Portefeuille B (PF 1.16, +39.9%/5 ans), veto biais H4.

**Historique complet :** [`ETAT_CONSOLIDE_SESSIONS.md`](ETAT_CONSOLIDE_SESSIONS.md)

---

## Licence

Projet privé. Toutes les formations dans `formations/` sont la propriété de l'utilisateur.
