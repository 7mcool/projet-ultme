"""Confirmation CRYPTO par l'ORDER FLOW (BTC/ETH) — modèle VETO (défensif), pas prédictif.

Mesure OMNI : l'order flow / "trader comme les institutions" n'est PAS prédictif (anticiper la manipulation
= non prédictif). Son seul rôle défendable est DÉFENSIF. Donc ici : une zone POI valide (bias/fraîcheur/
premium-discount) s'arme par défaut ; l'order flow ne fait que VETOTER si la pression est FORTEMENT opposée
au sens de la zone (acheter une demande alors que le flux vend fort = on s'abstient). L'absorption/le score
d'alignement sont enregistrés comme FORCE de confiance (mesure), pas comme déclencheur.

Évite le flip-flop d'ordres : on ne désarme que sur pression FORTEMENT contraire, pas sur chaque blip ±.
"""
from __future__ import annotations

from .base import Confirmation

# of_state (dict) : score[-100..100], absorption_buy, absorption_sell, poc, val, vah (clés absentes tolérées)


def check(zone, of_state: dict | None, arm_min: int = 25, enforce_veto: bool = True) -> Confirmation:
    zone.confirm_mode = "order_flow"
    if not of_state:
        zone.confirm_score = 0.0
        return Confirmation(True, 0.0, "OF indisponible → scénario Shadow uniquement")
    if of_state.get("_status") not in (None, "OK"):
        zone.confirm_score = 0.0
        return Confirmation(True, 0.0, f"OF {of_state.get('_status')} → scénario Shadow uniquement")

    score = float(of_state.get("score", 0) or 0)
    want = zone.dir                                   # 1 demand / -1 supply

    # VETO : pression FORTEMENT opposée au sens de la zone → on s'abstient
    strongly_opposite = (score <= -arm_min) if want > 0 else (score >= arm_min)
    if strongly_opposite and enforce_veto:
        zone.confirm_score = 0.0
        return Confirmation(False, 0.0, f"OF fortement opposé (score={int(score)}) → veto")
    if strongly_opposite:
        zone.confirm_score = 0.0
        return Confirmation(True, 0.0, f"OF fortement opposé (score={int(score)}) → veto observé en Shadow")

    # sinon armé ; score de confiance = alignement + absorption dans le sens (mesure)
    ab = float(of_state.get("absorption_buy" if want > 0 else "absorption_sell", 0) or 0)
    zone.absorption = ab
    zone.vp_poc = of_state.get("poc")
    zone.vp_val = of_state.get("val")
    zone.vp_vah = of_state.get("vah")
    aligned = (score >= 0) if want > 0 else (score <= 0)
    conf = round(min(1.0, (abs(score) / 100.0 if aligned else 0.1) + (0.15 if ab > 0 else 0.0)), 3)
    zone.confirm_score = conf
    return Confirmation(True, conf, f"POI armé (OF score={int(score)} absorption={ab:g})")


def of_counterfactual(zone, of_state: dict | None, arm_min: int = 25) -> dict:
    """B8 — MESURER le veto OF sans le désactiver (fonction PURE, aucune mutation de la zone).

    Le veto crypto jette aujourd'hui le setup sans qu'on mesure jamais s'il DÉTRUIT de l'edge
    (faux-veto). Cette fonction renvoie, pour chaque zone crypto, la décision ET son contrefactuel,
    de quoi tagger un A/B « armé vs bloqué » que le résolveur (Étape 0) transforme en PF autorisés
    vs bloqués + taux de faux-veto. `would_arm=True` TOUJOURS : sans OF, la zone valide s'arme par
    défaut (cf. check(of_state=None)). Retour: {of_verdict, score, would_arm}.

    Câblage attendu (runner, hors de ce module pur) : pour chaque zone crypto, si of_verdict=='vetoed',
    insérer un setup SHADOW tagué 'OF_VETOED' (armed=False, NON transmis à l'EA) en plus du chemin live ;
    les armés sont tagués 'OF_ARMED'. Après résolution, comparer resolved_outcomes_by_tag()['OF_VETOED']
    vs ['OF_ARMED'] : si les bloqués ont un PF >= aux armés, le veto détruit l'edge → à rétrograder.
    """
    if not of_state:
        return {"of_verdict": "no_of", "score": 0.0, "would_arm": True}
    if of_state.get("_status") not in (None, "OK"):
        return {"of_verdict": str(of_state.get("_status")).lower(),
                "score": 0.0, "would_arm": True}
    score = float(of_state.get("score", 0) or 0)
    want = zone.dir                                   # 1 demand / -1 supply
    strongly_opposite = (score <= -arm_min) if want > 0 else (score >= arm_min)
    return {"of_verdict": "vetoed" if strongly_opposite else "armed",
            "score": score, "would_arm": True}
