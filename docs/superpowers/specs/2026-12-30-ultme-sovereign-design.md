# ULTME — SOVEREIGN MACRO INTELLIGENCE
## Design Document — 2026-12-30

---

## 1. Vision

**ULTME n'est pas un robot de scalp. C'est un laboratoire financier autonome.**

L'histoire l'a prouvé : un investisseur long terme surpasse systématiquement un trader actif.
Buffett, Dalio, Druckenmiller — ils n'ont pas battu le marché en tradant 50 fois par jour.
Ils ont construit des thèses macro, attendu les bonnes conditions, et laissé les tendances
de fond travailler pour eux. R:R de 1:10 à 1:20 sur des positions tenues des semaines ou
des mois. ULTME applique ce principe, automatisé et augmenté par l'intelligence artificielle.

**Objectif :** Créer un système autonome qui analyse, décide, exécute et s'améliore —
sans intervention humaine — en gérant le capital comme un professionnel, pas comme un scalper.

**Deux environnements :**
- **Laboratoire (Demo)** : recherche, test, mesure de tout sans filtre
- **Production (Réel)** : uniquement les stratégies statistiquement validées

---

## 2. Contexte Historique — Ce qu'on a Mesuré

### Ce qui est MORT (ne jamais reproduire)
| Approche | Résultat mesuré | Raison |
|---|---|---|
| Scalp H1 (750 signaux) | PF 0.82, -77R | Win rate 38 %, sous seuil rentabilité |
| Grid / Martingale | Ruine compte | -20 % en 1 minute live |
| News-sizing | Négatif à slippage 0.2R | Mirage de backtest |
| Filtrage IA binaire | AUC 0.50 | Hasard pur |
| Trailing / partiel | Perdant mesuré | FIX 1R domine |
| Multi-position | Dilue le PF | 1 position par symbole |

### Ce qui est PROUVÉ (base de départ)
| Edge | Chiffres | Conditions |
|---|---|---|
| CHoCH H4 — EURUSD | PF 1.36, DD 5.5 % | H4 uniquement, pas H1 |
| CHoCH H4 — USDJPY | PF 1.27 | H4 uniquement |
| Portefeuille B (3 symboles) | PF 1.16, +39.9%/5 ans | 1 % risque, décorrélé |
| Veto contra-biais H4 | -36R si ignoré | Ne jamais trader contre H4 |

**Note :** Ces edges sont le plancher, pas le plafond. ULTME les utilisera comme
point de départ pendant que l'IA cherche mieux — sur des timeframes plus élevés,
avec des R:R bien supérieurs.

---

## 3. Le Paradigme — Macro Long Terme

### Pourquoi le macro long terme gagne
- Un trade bien analysé (W1/M1) = 50 trades de bruit H1
- R:R de 1:10 signifie qu'on peut avoir tort 70 % du temps et rester profitable
- Moins de frais de spread (1-4 trades/mois vs 50+)
- Les grandes tendances (or, USD, indices) durent des mois — pas des heures
- L'IA peut analyser des milliers de données macro en minutes : avantage structurel

### Exemple concret (or depuis janvier 2026)
- Analyse macro janvier 2026 : Fed hawkish, USD fort, or à ATH → SHORT évident
- Position SHORT or, SL 150 pips, cible 1500+ pips en dessous
- R:R : 1:10 → être perdant 7 fois sur 10 et rester gagnant
- Résultat : mois de gains sur UN seul trade bien analysé

### Fréquence cible
- **1-4 positions simultanées maximum**
- **2-6 trades par mois**
- **Durée : jours à mois**
- **Analyse : hebdomadaire (dimanche soir)**

---

## 4. Architecture — 6 Couches

```
┌──────────────────────────────────────────────────────────────┐
│                    INTELLIGENCE CENTRALE                      │
│                                                              │
│   Ollama local (gratuit, GPU/CPU PC)                        │
│   ┌───────────────┐  ┌──────────────┐  ┌─────────────────┐  │
│   │   RECHERCHE   │  │  ÉVALUATION  │  │   ALLOCATION    │  │
│   │               │  │              │  │                 │  │
│   │  Macro data   │  │  PF + t-stat │  │  Kelly dynamique│  │
│   │  FRED + COT   │  │  Walk-forward│  │  Régime-aware   │  │
│   │  News + LLM   │  │  Monte Carlo │  │  Promo/retraite │  │
│   └───────────────┘  └──────────────┘  └─────────────────┘  │
└──────────────────────────┬───────────────────────────────────┘
                           │ décisions hebdomadaires
              ┌────────────┴────────────┐
              │                         │
      ┌───────▼──────┐          ┌───────▼──────┐
      │  LABORATOIRE  │  ──────► │  PRODUCTION  │
      │  (Demo)       │  promo   │  (Réel)      │
      │               │  si      │              │
      │  Test toute   │  validé  │  Capital     │
      │  hypothèse    │          │  protégé     │
      │  Mesure       │          │  Stratégies  │
      │  honnête      │          │  prouvées    │
      └───────────────┘          └──────────────┘
              │                         │
      ┌───────▴─────────────────────────▴───────┐
      │             EXNESS TRADING API           │
      │   api.exness.com  •  demo + réel        │
      └──────────────────────┬──────────────────┘
                             │
      ┌──────────────────────▼──────────────────┐
      │             STRATEGY REGISTRY           │
      │   SQLite — dossier vivant par stratégie │
      │   PF · n · t-stat · statut · alloc %   │
      └──────────────────────┬──────────────────┘
                             │
      ┌──────────────────────▼──────────────────┐
      │          BOUCLE AUTO-AMÉLIORATION       │
      │   Hebdo : LLM relit logs → propose      │
      │   ajustements → teste lab → promeut     │
      └─────────────────────────────────────────┘
```

### Couche 1 — DATA LAYER
**Responsabilité** : Fournir toutes les données de marché et macro, gratuitement.

| Source | Données | Fréquence | Coût |
|---|---|---|---|
| `yfinance` | OHLCV D1/W1/M1 (FX, indices, commodités) | On-demand | Gratuit |
| `fredapi` | CPI, GDP, NFP, taux Fed, DXY | Hebdo | Gratuit |
| CFTC COT | Positions institutionnelles (futures) | Vendredi | Gratuit |
| NewsAPI / RSS | Actualités macro, banques centrales | Quotidien | Gratuit |
| Exness API | Quotes en temps réel, account balance | On-demand | Inclus API |

### Couche 2 — SIGNAL ENGINE
**Responsabilité** : Calculs purs de price action — aucune décision ici, que des faits.

- Détection biais D1 / W1 (HH/HL structure)
- CHoCH / BOS sur H4 (l'edge prouvé)
- Cartographie OB + FVG sur H4
- Identification killzones London/NY/Asia
- Calcul premium/discount zones
- Génération de candidats structurés (sans jugement)

### Couche 3 — INTELLIGENCE CENTRALE
**Responsabilité** : Analyser, décider, apprendre.

**Modèle** : Ollama local — `deepseek-r1:7b` ou `llama3.3` (gratuit, GPU/CPU local)
**Fallback** : DeepSeek API (~$0.14/MTok) si analyse intensive

**Cycles d'analyse :**
```
HEBDOMADAIRE (Dimanche 20h00)
  1. Fetch toutes les données (FRED + COT + yfinance W1)
  2. LLM analyse : régime macro actuel (risk-on/off, USD, inflation)
  3. LLM produit : thèse par instrument + conviction (Low/Med/High)
  4. Registry mis à jour avec nouvelles allocations
  5. Ordres d'entrée programmés pour la semaine

QUOTIDIEN (08h00)
  1. Vérification positions ouvertes (Exness API)
  2. Signal Engine check : zones d'entrée atteintes ?
  3. Si oui → LLM confirme alignement avec thèse macro → execute
  4. Ajustement trailing SL si position en profit

HEBDOMADAIRE (auto-amélioration)
  1. LLM relit tous les trades de la semaine
  2. Identifie patterns gagnants / perdants
  3. Propose 1-2 ajustements de paramètres
  4. Teste en lab → promeut si validé
```

### Couche 4 — STRATEGY REGISTRY
**Responsabilité** : Mémoire vivante de chaque stratégie.

Chaque stratégie a un dossier SQLite :
```sql
CREATE TABLE strategies (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    version     TEXT,
    status      TEXT CHECK(status IN ('testing','active','paused','retired')),
    env         TEXT CHECK(env IN ('lab','production')),
    created_at  TIMESTAMP,
    last_review TIMESTAMP,
    n_trades    INTEGER DEFAULT 0,
    n_wins      INTEGER DEFAULT 0,
    total_r     REAL DEFAULT 0,
    profit_factor REAL,
    t_stat      REAL,
    max_dd_r    REAL,
    allocation_pct REAL DEFAULT 0,
    notes       TEXT
);
```

**Critères de promotion Lab → Production :**
- PF ≥ 1.5
- t-stat ≥ 2.0
- n ≥ 30 trades
- Max DD ≤ 15R
- Performance stable sur 3 dernières semaines

**Critères de retraite automatique :**
- PF < 1.1 sur 20+ trades consécutifs
- DD > 20R
- t-stat < 1.5

### Couche 5 — EXECUTOR
**Responsabilité** : Toute communication avec Exness Trading API.

**API Endpoints :**
- `GET  api.exness.com/v1/accounts` — balance, leverage
- `GET  api.exness.com/v1/quotes/{symbol}` — prix temps réel
- `POST api.exness.com/v1/orders` — placement ordre
- `GET  api.exness.com/v1/positions` — positions ouvertes
- `DELETE api.exness.com/v1/orders/{id}` — annulation
- `PATCH api.exness.com/v1/positions/{id}` — modification SL/TP

**Authentification :** HMAC-SHA256 sur chaque requête avec `api_key` + `api_secret`

**Garde-fous intégrés (non contournables) :**
```python
GUARDS = {
    "max_daily_drawdown_pct": 5.0,       # Pause totale si -5%/jour
    "max_consecutive_losses": 3,          # Pause 1h après 3 pertes
    "max_simultaneous_positions": 4,      # Max 4 positions en même temps
    "max_risk_per_trade_pct": 5.0,        # Plafond absolu par trade
    "spread_guard_atr_ratio": 0.10,       # Skip si spread > 10% de l'ATR
    "allow_demo_only": True,              # True jusqu'à décision explicite réel
}
```

### Couche 6 — SUPERVISION
**Responsabilité** : Visibilité humaine sur le système.

- **SQLite central** : tous les trades, signaux, décisions LLM, régimes
- **Telegram** : alertes trade ouvert/fermé, digest quotidien P&L
- **Dashboard HTML** : généré 1x/jour, rapport de performance
- **Logs structurés** : chaque décision IA enregistrée avec justification

---

## 5. Stratégies Initiales

### Stratégie 1 — MACRO SWING (v1, lab dès départ)
- **Instruments** : EURUSD, USDJPY, XAUUSD (Portefeuille B prouvé)
- **Timeframe analyse** : W1 / D1 (biais macro)
- **Timeframe entrée** : H4 (OB/FVG comme timing)
- **Sizing** : 1% (Low), 2% (Medium), 3% (High conviction)
- **R:R cible** : minimum 1:5, idéal 1:10+
- **Durée position** : 3 jours à 6 semaines
- **Source** : Edge CHoCH H4 prouvé + thèse macro IA

### Stratégie 2 — COMMODITY MACRO (v1, lab)
- **Instruments** : XAUUSD, XAGUSD, Oil (CL)
- **Logique** : cycles de matières premières (inflation, USD, risque géo)
- **Timeframe** : M1 biais, W1 entrée
- **Statut** : testing dès semaine 2

### Stratégie 3 — CURRENCY MACRO (expérimental)
- **Instruments** : DXY, GBPUSD, EURJPY, AUDUSD
- **Logique** : divergences de politique monétaire entre banques centrales
- **Timeframe** : M1/W1
- **Statut** : testing semaine 4+

---

## 6. Gestion du Risque

### Sizing adaptatif (conviction-based)
```
Conviction LOW  → 0.5 - 1.0 % du capital par trade
Conviction MED  → 1.5 - 2.0 % du capital par trade
Conviction HIGH → 2.5 - 3.0 % du capital par trade
```

### Kelly dynamique (allocations entre stratégies)
```python
# Allocation proportionnelle au PF historique
# Réduit à 0 si stratégie en drawdown > 10R
# Max 40 % du capital sur une seule stratégie
```

### Circuit-breakers (mesurés dans ancien système, confirmés)
- `-5 %/jour` → système en pause totale jusqu'au lendemain
- `3 pertes consécutives` → pause 1h puis revue LLM
- `+1 %/jour atteint` → no new trades ce jour (anti-overtrading)
- `spread > 10 % ATR` → skip systématique
- `news haute impact dans 30 min` → skip entrée

---

## 7. Boucle d'Auto-Amélioration

```
CHAQUE DIMANCHE SOIR :

  LLM reçoit :
    - Tableau de tous les trades de la semaine
    - PF par stratégie, par instrument, par régime
    - Décisions prises vs résultats
    - Données macro de la semaine

  LLM produit :
    - Analyse : qu'est-ce qui a fonctionné / échoué ?
    - Hypothèse : pourquoi ?
    - Proposition : 1-2 ajustements de paramètres
    - Test suggéré : comment valider en lab ?

  Système :
    - Crée un variant de la stratégie avec le nouvel ajustement
    - Lance un backtest sur 6 derniers mois
    - Si PF amélioré ET t-stat ≥ 2 → promeut le variant
    - Sinon → archive la tentative, garde l'original
    - Résultat loggé dans le registry
```

Cette boucle est ce qui rend ULTME supérieur à un humain :
il s'améliore chaque semaine, sans fatigue, sans biais émotionnel.

---

## 8. Budget et Infrastructure

### Coût mensuel cible : ≤ $5

| Composant | Solution | Coût |
|---|---|---|
| AI / LLM | Ollama local (deepseek-r1 ou llama3.3) | $0 |
| Données marché | yfinance, FRED, CFTC | $0 |
| News | NewsAPI free tier / RSS | $0 |
| Hébergement | PC local (Windows) | $0 |
| Exécution | Exness API (inclus compte) | $0 |
| AI fallback | DeepSeek API (~10M tokens/mois) | ~$1-2 |
| **TOTAL** | | **$1-2 / mois** |

### Ressources PC
- Ollama utilise GPU si disponible (NVIDIA/AMD) ou CPU multi-cœur
- Processus principal : ~200 MB RAM
- Analyse hebdo LLM : ~2-4 GB RAM pendant 10-30 min
- Dashboard : Streamlit léger ou HTML statique
- Scheduler : Windows Task Scheduler (crons Windows natifs)

---

## 9. Plan de Déploiement — Phases

### Phase 0 — Foundation (Semaine 1)
- [ ] Installer Python 3.11+, Ollama, dépendances
- [ ] Configurer Exness API (tester authentification)
- [ ] Vérifier endpoints : account, quotes, orders
- [ ] Setup SQLite (strategy registry + trade log)
- [ ] Configurer Telegram bot (token + chat_id)

### Phase 1 — Premier Trade (Semaine 2)
- [ ] Couche 1 (DATA) : yfinance + FRED opérationnels
- [ ] Couche 2 (SIGNAL) : détection biais W1/H4
- [ ] Couche 3 (INTEL) : analyse macro Ollama (hebdo)
- [ ] Couche 5 (EXEC) : Exness API — place premier ordre démo
- [ ] Stratégie MACRO SWING v1 active en lab

### Phase 2 — Système Complet (Semaine 3-4)
- [ ] Couche 4 (REGISTRY) : lifecycle complet
- [ ] Couche 6 (SUPERVISION) : Telegram + dashboard
- [ ] Boucle auto-amélioration (hebdo)
- [ ] Stratégie COMMODITY MACRO v1 en test

### Phase 3 — Optimisation (Mois 2+)
- [ ] Ajout nouvelles stratégies selon résultats
- [ ] Affinage modèle Ollama (fine-tuning sur logs)
- [ ] Évaluation passage production réel
- [ ] Expansion instruments

---

## 10. Schéma Base de Données

```sql
-- Registre des stratégies
CREATE TABLE strategies (
    id TEXT PRIMARY KEY, name TEXT, version TEXT,
    status TEXT, env TEXT, created_at TIMESTAMP,
    n_trades INTEGER DEFAULT 0, n_wins INTEGER DEFAULT 0,
    total_r REAL DEFAULT 0, profit_factor REAL,
    t_stat REAL, max_dd_r REAL, allocation_pct REAL DEFAULT 0,
    notes TEXT
);

-- Log de tous les trades
CREATE TABLE trades (
    id TEXT PRIMARY KEY, strategy_id TEXT,
    symbol TEXT, direction TEXT, env TEXT,
    open_time TIMESTAMP, close_time TIMESTAMP,
    entry_price REAL, exit_price REAL,
    sl REAL, tp REAL, lot_size REAL,
    r_result REAL, pnl_usd REAL,
    conviction TEXT, macro_thesis TEXT,
    gate_src TEXT, notes TEXT,
    FOREIGN KEY (strategy_id) REFERENCES strategies(id)
);

-- Log des analyses IA
CREATE TABLE ai_analyses (
    id TEXT PRIMARY KEY, run_time TIMESTAMP,
    analysis_type TEXT, instrument TEXT,
    macro_regime TEXT, bias TEXT,
    conviction TEXT, entry_zone TEXT,
    sl_zone TEXT, tp_zone TEXT,
    full_response TEXT
);

-- Log de la boucle d'auto-amélioration
CREATE TABLE improvement_log (
    id TEXT PRIMARY KEY, week_start DATE,
    strategy_id TEXT, hypothesis TEXT,
    test_result TEXT, pf_before REAL, pf_after REAL,
    promoted BOOLEAN, notes TEXT
);

-- Snapshots régimes macro
CREATE TABLE macro_snapshots (
    id TEXT PRIMARY KEY, snapshot_time TIMESTAMP,
    usd_regime TEXT, risk_regime TEXT,
    inflation_regime TEXT, full_data JSON
);
```

---

## 11. Variables d'Environnement

```bash
# Exness API
EXNESS_API_KEY=exnsk-...
EXNESS_API_SECRET=...
EXNESS_ACCOUNT_ID=11001405894
EXNESS_API_BASE=https://api.exness.com
EXNESS_ENV=demo                     # demo | real

# AI
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=deepseek-r1:7b         # Modèle principal local
DEEPSEEK_API_KEY=...                # Fallback si Ollama indisponible

# Data
FRED_API_KEY=...                    # Gratuit sur fred.stlouisfed.org
NEWS_API_KEY=...                    # Gratuit tier sur newsapi.org

# Notifications
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=...

# System
DB_PATH=./data/ultme.db
LOG_LEVEL=INFO
ALLOW_REAL_TRADING=false            # true uniquement sur décision explicite
```

---

## 12. Critères de Succès

### Court terme (3 mois)
- Stratégie MACRO SWING active en lab avec ≥ 10 trades
- PF mesuré ≥ 1.3 sur les 10 premiers trades
- Boucle auto-amélioration complétée au moins 2 fois
- Dashboard et Telegram opérationnels

### Moyen terme (6 mois)
- 2+ stratégies actives simultanément
- PF global ≥ 1.5 sur ≥ 30 trades
- Compte démo $20 → ≥ $60 (3x) si conditions favorables
- Première évaluation passage production réel

### Long terme (12 mois)
- Système totalement autonome (0 intervention humaine)
- 3+ stratégies en production
- Track record 100+ trades
- Évaluation réplication sur compte réel

---

*Document de référence unique pour le projet ULTME.*
*Supercède toute documentation antérieure (MT5/MQL5/VPS).*
*Dernière mise à jour : 2026-12-30*
