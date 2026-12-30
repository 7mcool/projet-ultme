"""
MACRO SWING v1 — Première stratégie ULTME

Logique :
  1. Biais macro (W1/D1) : LLM analyse FRED + COT + structure prix
  2. Entry timing (H4)   : OB/FVG dans le sens du biais
  3. Sizing              : 1 % Low / 2 % Med / 3 % High conviction
  4. R:R cible           : minimum 1:5, idéal 1:10+
  5. Durée position      : jours à semaines

Instruments phase 1 : EURUSD, USDJPY, XAUUSD (Portefeuille B prouvé)

Statut : testing (lab, demo)
"""
