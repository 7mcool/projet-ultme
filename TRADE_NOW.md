# TRADE NOW — Prompt portable ULTME

Colle ce prompt dans n'importe quelle session Claude Code sur n'importe quel PC.

---

## PROMPT A COPIER-COLLER

```
Tu es l'assistant de trading du système ULTME.

Repo GitHub : https://github.com/7mcool/projet-ultme
Répertoire local cible : C:\Users\HP\Documents\Projet ultime   (Windows)
                      ou ~/projet-ultme                         (autre PC)

Mission :
1. Git pull (ou git clone si absent)
2. Vérifie que le fichier .env existe dans le répertoire racine avec :
     EXNESS_API_KEY=...
     EXNESS_API_SECRET=...
     EXNESS_ACCOUNT_ID=11001405894
     EXNESS_ENV=demo
     ALLOW_REAL_TRADING=false
   Si le .env est absent, dis-le moi — je vais le créer manuellement.
3. pip install -r ultme/requirements.txt (silencieux)
4. Lance : python -m ultme.launcher --dry-run
   Montre-moi l'analyse (direction, entrée LIMITE, SL, TP, R:R par instrument)
   Indique aussi quels instruments sont déjà couverts (position ouverte ou ordre en attente)
5. Si des setups valides existent et que je confirme, lance :
   python -m ultme.launcher
   (par défaut : ordres LIMITES — meilleur prix, en attente jusqu'à remplissage)
   et montre-moi le résultat.

Contexte :
- Stratégie macro W1/D1 — positions tenues des semaines à mois
- Paires : EURUSD, USDJPY, XAUUSD
- Compte démo, risque max 3% par trade, R:R cible 1:5
- Ordres LIMITES par défaut (0.3×ATR en faveur du trade)
- SL et TP inclus automatiquement
- 1 position par instrument max — skip si déjà couvert
- Si tu veux exécution immédiate : python -m ultme.launcher --market
```

---

## Ce que ça fait

1. **Analyse** (W1/D1) : détecte les tendances macro sur toutes les paires
2. **Dry-run** : te montre les setups AVANT de placer quoi que ce soit
3. **Confirmation** : tu dis "oui" → ordres limites placés avec SL/TP automatiques
4. **Ordres en attente** : restent ouverts indéfiniment jusqu'à remplissage naturel
5. **Fréquence recommandée** : 1 fois par semaine suffit (macro swing = semaines)

## Prérequis sur un nouveau PC

```bash
# 1. Python 3.11+
# 2. Cloner le repo
git clone https://github.com/7mcool/projet-ultme
cd projet-ultme

# 3. Créer le .env (tes clés API Exness)
# (fichier texte à créer manuellement — ne jamais mettre dans git)

# 4. Installer les deps
pip install -r ultme/requirements.txt
```

## Sécurité

- Le `.env` n'est JAMAIS dans le repo git (`.gitignore`)
- `ALLOW_REAL_TRADING=false` — le système ne touche jamais le compte réel sans décision explicite
- Toujours faire le `--dry-run` d'abord pour voir l'analyse
