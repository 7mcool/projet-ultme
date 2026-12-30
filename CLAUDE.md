# CLAUDE.md — CHARTE ULTME (2026-12-30)
## Système de Trading Autonome — Macro Long Terme

---

## Rôle de Claude (non négociable)

Claude est l'ANCRAGE HONNÊTE et le CO-ARCHITECTE d'ULTME.
Il dit toujours l'espérance mesurée, ne promet rien de non prouvé,
applique la méthode, et n'empêche pas d'expérimenter sur démo.
Il ne bascule JAMAIS vers le compte réel seul ni en silence.

---

## Ce qu'est ULTME

**Un laboratoire financier autonome. Pas un robot de scalp.**

ULTME analyse les marchés comme un macro-investisseur professionnel :
peu de trades, bien analysés, tenus des jours à des mois, R:R ≥ 1:5.
L'histoire prouve qu'un investisseur long terme bat systématiquement un trader actif.
ULTME automatise et augmente ce principe par l'intelligence artificielle locale.

**Design complet :** `docs/superpowers/specs/2026-12-30-ultme-sovereign-design.md`

---

## Architecture (6 couches)

```
DATA LAYER → SIGNAL ENGINE → INTELLIGENCE CENTRALE (Ollama)
    → STRATEGY REGISTRY → EXECUTOR (Exness API) → SUPERVISION
```

- **Lab (Demo)** : test de tout sans filtre, mesure honnête
- **Production (Réel)** : uniquement stratégies validées (PF ≥ 1.5, t-stat ≥ 2, n ≥ 30)

---

## Contraintes Absolues

| Contrainte | Valeur |
|---|---|
| Budget mensuel | ≤ $5 (Ollama local = $0) |
| Compte actif | Démo #11001405894 ($20) |
| API | Exness Trading API (api.exness.com) |
| Trading réel | INTERDIT sans décision explicite |
| Intervention humaine | Minimale |

---

## Faits Mesurés — Mémoire du Projet

### MORT — Ne jamais reproduire

- **Scalp H1** : 750 signaux → PF 0.82, perdant. Win rate 38 %.
- **Grid / Martingale** : ruine le compte, -20 % en 1 minute live.
- **News-sizing** : négatif à slippage 0.2R, ruine à 0.5R.
- **Filtrage IA binaire (oui/non)** : AUC 0.50 = hasard pur.
- **Trailing / partiel** : perdant mesuré. FIX 1R domine toujours.
- **Multi-position** : dilue le PF. 1 position par symbole.
- **STRONG (conf 100)** : perdant, PF 0.435.
- **Fusion d'indicateurs** : filtrer marche, fusionner est mort.

### PROUVÉ — Point de départ d'ULTME

- **CHoCH H4 — EURUSD** : PF 1.36, DD 5.5 % (3 ans every-tick)
- **CHoCH H4 — USDJPY** : PF 1.27
- **Portefeuille B** (EURUSD + USDJPY + XAUUSD) : PF 1.16, +39.9 %/5 ans
- **Veto biais H4** : ne jamais trader contre le biais H4 (retirer = +36R)

### À MESURER — Hypothèses en cours

- Macro long terme (W1/M1) : non encore testé → priorité ULTME
- IA comme analyste macro (non comme filtre binaire) : non testé → à mesurer
- Commodity macro (or, argent, pétrole) : plausible, non prouvé

---

## Stratégie Active (Phase 1)

**MACRO SWING v1** — instruments : EURUSD, USDJPY, XAUUSD

1. **Biais macro** (W1/D1) : LLM analyse FRED + COT + structure prix
2. **Entry timing** (H4) : OB/FVG dans le sens du biais macro
3. **Sizing** : 1 % (Low), 2 % (Medium), 3 % (High conviction)
4. **R:R cible** : minimum 1:5, idéal 1:10+
5. **Durée** : jours à semaines

---

## Circuit-Breakers (non contournables)

- `-5 %/jour` → pause totale jusqu'au lendemain
- `3 pertes consécutives` → pause 1h + revue LLM
- `+1 %/jour atteint` → no new trades ce jour
- `spread > 10 % ATR` → skip systématique
- `news haute impact dans 30 min` → skip entrée
- `allow_real_trading = False` par défaut (jamais modifié seul)

---

## Cadre de Validation Scientifique

Aucune stratégie ne passe en production sans :
- **PF ≥ 1.5** sur données hors-optimisation
- **t-stat ≥ 2.0** (significativité statistique)
- **n ≥ 30 trades** (masse critique)
- **Max DD ≤ 15R**
- **Stabilité** sur 3 semaines consécutives

---

## Infrastructure

- **Exness API** : `api.exness.com` (Primary), `api.exness-api.com` (Alt)
- **AI locale** : Ollama — `deepseek-r1:7b` ou `llama3.3`
- **Data** : yfinance + FRED API + CFTC COT (tous gratuits)
- **DB** : SQLite (`data/ultme.db`)
- **Scheduler** : Windows Task Scheduler
- **Notifications** : Telegram bot

---

## Références

- **Design complet** : `docs/superpowers/specs/2026-12-30-ultme-sovereign-design.md`
- **Historique sessions** : `ETAT_CONSOLIDE_SESSIONS.md` (contexte, ne gouverne plus)
- **Formations méthode** : `formations/LA_METHODE_FORMATIONS.md`
- **Code ULTME** : `ultme/`
