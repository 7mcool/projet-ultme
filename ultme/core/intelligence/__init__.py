"""
Couche 3 — INTELLIGENCE CENTRALE
Responsabilité : analyser, décider, apprendre.

Modèle : Ollama local (deepseek-r1:7b ou llama3.3) — gratuit, GPU/CPU
Fallback : DeepSeek API (~$0.14/MTok) si Ollama indisponible

Cycles :
  - HEBDO  (dim 20h) : analyse macro complète → thèses par instrument
  - QUOTIDIEN (8h)   : vérification alignement positions → GO/NO-GO
  - AUTO-AMÉLIORATION (dim) : revue trades → propose ajustements
"""
