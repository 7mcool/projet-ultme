# OMNI-AGENT — IA autonome qui trade la démo MT5 (sans EA)

Une **vraie intelligence** (un modèle de langage open source servi par **Ollama** sur le VPS) qui, **toutes
les heures, 24/7** : regarde le marché avec ses outils, raisonne, **passe elle-même ses ordres** sur le compte
**DÉMO 436506275**, gère ses positions, puis **apprend de ses vrais résultats** (journal, leçons) et **réécrit
elle-même sa stratégie**. Aucun EA : les ordres partent directement par le module Python `MetaTrader5` du
conteneur MT5/Wine. Gratuit (pas d'API payante), Python standard uniquement.

## Ce qu'elle décide seule (liberté totale, Zone 1)
Instruments (les 16 d'OMNI par défaut, d'autres si elle veut), sens, style, type d'ordre (marché, limite, stop),
stop et objectif, risque (dans le plafond), gestion (déplacer le stop, fermer), et **ne pas trader**.
Elle connaît la méthode des cours (résumé dans son prompt) et dispose des outils des cours (biais HH/HL,
BOS/CHoCH, FVG, order blocks, premium/discount — le même code que le cerveau OMNI), mais rien ne l'oblige à
les suivre. Chaque jour à 21:10 UTC (à la place du cycle horaire), elle fait son bilan et peut réécrire son `playbook`.

## Ce qu'elle ne peut PAS faire (vérifié par le code, pas par le prompt)
- **Trader un autre compte que la démo 436506275**, ni un compte réel (`AI_AGENT_ALLOW_REAL=0`, décision
  explicite de l'utilisateur seulement) — contrôle dans le pont MT5 à chaque ordre ;
- passer un ordre **sans stop**, ou risquer plus que `AI_AGENT_MAX_RISK_PCT` (1 %) — la taille est calculée
  par le pont depuis le risque et le stop ;
- toucher aux positions de l'EA OMNI ou aux trades manuels (magic dédié 770077) ;
- retirer un stop, ou l'élargir au-delà du plafond de risque (le resserrer reste toujours permis) ;
- ignorer les **garde-fous de la charte** (−2 %/jour, +1 %/jour sur SON P&L du jour, verrouillés jusqu'au
  lendemain ; 3 pertes ; 2 positions/ordres max) tant que l'utilisateur ne les coupe pas (`AI_AGENT_GUARDS=0`) ;
- ignorer l'**arrêt d'urgence** : `touch /opt/ai-agent/STOP` (plus d'entrées, ses ordres en attente sont
  annulés) ou `CLOSE_ALL.txt=1` dans Common/Files (elle ferme ses positions, annule ses ordres et ne
  réfléchit plus tant que le fichier vaut 1) ;
- doubler un ordre identique, ou laisser un ordre en attente vivre indéfiniment (expiration chez le broker).

## Honnêteté : ce qu'il faut attendre
- Sur ce projet, **toutes les décisions d'entrée par IA mesurées ont fait comme le hasard** (AUC ≈ 0.50) et
  le flux brut OMNI est perdant (PF ≈ 0.83–0.88). Rien ne garantit qu'un LLM fasse mieux ; c'est une
  **expérience de Zone 1** sur argent fictif, et le rapport le dira sans fard.
- Un petit modèle local (8 milliards de paramètres) raisonne nettement moins bien que les gros modèles du
  cloud : erreurs d'outils, analyses superficielles possibles. Les règles dures ci-dessus limitent la casse.
- On ne peut pas la backtester honnêtement dans le testeur MT5 (et un LLM « connaît » une partie du passé) :
  **seul le résultat en temps réel compte**. Verdict automatique : rien avant 30 trades clôturés, puis
  « positif » seulement si l'IC95 du R moyen est au-dessus de 0 (`python3 -m ai_agent report`).

## Installation sur le VPS (depuis ton PC, PowerShell, à la racine du dépôt)
```powershell
tar -czf ai-agent.tgz services/ai_agent services/orderflow/orderflow
scp ai-agent.tgz vps-mt5:/tmp/
ssh vps-mt5 "mkdir -p /opt/ai-agent/repo && tar -xzf /tmp/ai-agent.tgz -C /opt/ai-agent/repo && bash /opt/ai-agent/repo/services/ai_agent/deploy/install_vps.sh"
```
Le script : vérifie la RAM libre (le modèle ne doit pas affamer MT5), lance Ollama dans un conteneur
**limité à 2 CPU / 10 Go et accessible seulement en local**, télécharge le modèle (`qwen3:8b`), crée
`/opt/ai-agent/agent.env`, puis lance `check` (compte = 436506275, mode démo, Ollama prêt). **Le cron n'est
activé que si `check` passe.** Premier cycle à la minute :10 suivante.

## Au quotidien
| Besoin | Commande (sur le VPS) |
|---|---|
| État / connexion | `cd /opt/ai-agent/repo/services/ai_agent && set -a && . /opt/ai-agent/agent.env && python3 -m ai_agent check` |
| Résultats | `cat /opt/ai-agent/data/REPORT.md` |
| Ce qu'elle pense / fait | `tail -f /var/log/omni-ai-agent.log` · `tail /opt/ai-agent/data/journal.jsonl` |
| Sa stratégie, ses leçons | `/opt/ai-agent/data/playbook.md`, `lessons.md` |
| Plus de nouvelles entrées | `touch /opt/ai-agent/STOP` (ses ordres en attente sont annulés ; supprimer le fichier pour reprendre) |
| Arrêt complet | `rm /etc/cron.d/omni-ai-agent` |
| Changer de modèle | `docker exec omni-ollama ollama pull <modèle>` puis `AI_AGENT_MODEL=` dans agent.env |

Telegram : chaque ordre, chaque trade clôturé, le bilan du jour et les erreurs partent sur le bot de
`/opt/mt5-monitor/monitor.env`.

## Fonctionnement technique
- `ai_agent/mt5_bridge.py` — exécuté **dans** le conteneur `metatrader-5-umed-mt5-1` (Python Windows 3.9 +
  `MetaTrader5`) via `docker exec … wine` ; contient les règles dures (compte, démo, stop, risque, magic).
- `ai_agent/agent.py` — boucle Ollama `/api/chat` avec appels d'outils ; gestion du contexte (Ollama tronque
  sinon silencieusement le début) ; tolère les modèles sans mode « réflexion ».
- `ai_agent/tools.py` — outils ; `memory.py` — journal, trades + résultats réels MT5, playbook, leçons ;
  `guards.py` — garde-fous (fonction `risk_guards.evaluate` du cerveau OMNI) ; `report.py` — rapport.
- Cycles à :10 (après la résolution shadow de :07 qui utilise aussi l'API MT5), un seul à la fois (`flock`) ;
  à 21:10 UTC le bilan remplace le cycle horaire pour ne jamais être sauté.
- Tests hors-ligne : `python3 -m pytest -q tests` (faux MT5 + faux modèle).
