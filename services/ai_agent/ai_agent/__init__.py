"""OMNI-AGENT — IA autonome qui trade le compte MT5 DÉMO via le module Python MetaTrader5 (sans EA).

Cerveau : un modèle open source servi par Ollama sur le VPS. Il raisonne, appelle ses outils, passe ses
ordres, apprend de ses résultats réels (journal, leçons) et réécrit lui-même sa stratégie (playbook).
Hors de sa portée : le compte réel, le stop obligatoire, le plafond de risque, les positions qui ne sont
pas les siennes (vérifiés dans le pont MT5), et les garde-fous compte (coupables par l'utilisateur seul).
"""
