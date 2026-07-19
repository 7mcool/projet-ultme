"""Cerveau stratégie OMNI — méthode SMC/ICT top-down par zones, fidèle aux cours transcrits.

Ce paquet calcule le biais, cartographie les POI (Order Blocks + FVG), filtre premium/discount,
détecte la liquidité (sweep), confirme la réaction (order flow crypto / price-action forex-métaux),
construit l'entrée limite (−0.70 ATR, SL distal, TP 1R), dimensionne le risque et applique les
garde-fous de compte. Les modules de logique sont PURS et testables (aucun I/O).

Ancrage honnête : rien n'est prouvé sur crypto ; sweep/displacement/OB/absorption partent en SHADOW
mesuré sur démo (tag obligatoire). Voir CLAUDE.md.
"""
