"""Biais top-down D1→H4 — PUR. C'est le VETO (l'édge le plus fort mesuré).

Cours : le biais vient de la STRUCTURE seule (jamais de la liquidité), déterminé sur le gros TF (D1)
puis confirmé/aligné en H4. On n'exécute JAMAIS contre le biais H4.
Mesure : TC ALIGNED PF 1.27 vs CONTRA PF 0.705 → le couple "exécuter aligné / vetoter contra" = l'édge.
"""
from __future__ import annotations

from .structure import detect_choch, find_swings, market_bias
from .types import Bar, Bias

# Tag du moteur de MESURE « 4h seul » (jamais armé, jamais notifié, jamais dans le feed POI).
H4_ONLY_TAG = "H4_ONLY_SHADOW"

_FR = {"long": "haussier", "short": "baissier", "range": "neutre (range)"}


def _fr(b: str) -> str:
    return _FR.get(b, b or "?")


def compute_bias(symbol: str, d1: list[Bar], h4: list[Bar], lb: int = 2) -> Bias:
    """Direction = D1 ; H4 ne doit pas être opposé. D1 range → direction 'none' (pas de setup)."""
    bd1 = market_bias(find_swings(d1, lb)) if len(d1) > 2 * lb + 2 else "range"
    bh4 = market_bias(find_swings(h4, lb)) if len(h4) > 2 * lb + 2 else "range"

    if bd1 == "range":
        return Bias(symbol, bd1, bh4, "none", veto=True, note="D1 en range — pas de biais directionnel")

    opposite = {"long": "short", "short": "long"}[bd1]
    if bh4 == opposite:
        return Bias(symbol, bd1, bh4, "none", veto=True, note=f"H4 ({bh4}) contredit D1 ({bd1}) — VETO")

    # D1 directionnel, H4 aligné ou neutre → on suit D1
    return Bias(symbol, bd1, bh4, bd1, veto=False,
                note=("H4 aligné" if bh4 == bd1 else "H4 neutre (range) — suit D1"))


def h4_only_shadow_bias(b: Bias) -> Bias | None:
    """MESURE « 4h seul » : que donneraient les zones d'un symbole muet UNIQUEMENT parce que le
    Jour est en range ? Renvoie un biais de SUBSTITUTION (direction = celle du 4h) ou None.

    POURQUOI : « jamais contre le 4h » est la règle des cours (et elle est mesurée chez nous :
    contre-biais H4 = −36R en 16 jours). En revanche, ÉCARTER un actif parce que le JOUR est en
    range n'est enseigné nulle part — c'est un choix de mise en œuvre de compute_bias, et le jour
    de son écriture il coûtait le silence de 5 symboles sur 16. On ne le lève pas : on le MESURE
    en shadow, conformément à la règle d'or (observation d'abord, porte dure seulement après chiffre).

    Deux portes restent FERMÉES, volontairement :
      - 4h opposé au Jour (b.d1 directionnel) → c'est LA règle des cours, aucune mesure ne l'ouvre ici ;
      - 4h lui-même en range → il n'y a aucune direction à substituer, on n'invente rien.
    """
    if not b.veto:
        return None                       # le moteur normal produit déjà : rien à mesurer en plus
    if b.d1 != "range":
        return None                       # refus dû au CONFLIT 4h/Jour → règle des cours, porte fermée
    if b.h4 not in ("long", "short"):
        return None                       # Jour ET 4h sans direction → rien à cartographier
    return Bias(b.symbol, b.d1, b.h4, b.h4, veto=False,
                note="MESURE 4h seul — le Jour est en range, la direction vient du 4h (shadow)")


def day_alignment(bias_d1: str, bias_h4: str) -> dict:
    """QUALITÉ D'ALIGNEMENT du Jour vis-à-vis du 4h — annotation PURE, jamais un veto.

    Les cas sont nommés d'après la sémantique RÉELLE de compute_bias (direction = D1, le H4 ne doit
    pas être opposé), pas d'après une intuition :
      - 'aligned'     : Jour et 4h dans le même sens (le cas le plus net) — EXÉCUTABLE ;
      - 'h4_neutral'  : Jour directionnel, 4h en range → la direction vient du JOUR — EXÉCUTABLE
                        (c'est la branche « H4 neutre (range) — suit D1 » de compute_bias) ;
      - 'd1_range'    : Jour en range, 4h directionnel → NON exécutable par le moteur normal ;
                        c'est exactement ce que le moteur H4_ONLY_SHADOW cartographie pour mesure ;
      - 'opposed'     : 4h opposé au Jour → NON exécutable, c'est la règle des cours ;
      - 'unknown'     : ni l'un ni l'autre n'est lisible (aucune direction des deux côtés).
    `executable` dit simplement si compute_bias laisserait passer ce couple — c'est un FAIT, pas un avis.
    """
    d1 = str(bias_d1 or "")
    h4 = str(bias_h4 or "")
    dirs = ("long", "short")
    if d1 in dirs and h4 == d1:
        return {"case": "aligned", "executable": True,
                "label": f"{_fr(d1)}, aligné avec le 4h"}
    if d1 in dirs and h4 not in dirs:
        return {"case": "h4_neutral", "executable": True,
                "label": f"{_fr(d1)} — 4h neutre (range), la direction vient du Jour"}
    if d1 in dirs and h4 in dirs:
        return {"case": "opposed", "executable": False,
                "label": f"{_fr(d1)} — 4h {_fr(h4)} opposé (règle des cours : on n'exécute pas)"}
    if h4 in dirs:
        return {"case": "d1_range", "executable": False,
                "label": "neutre (range) — on suit le 4h"}
    return {"case": "unknown", "executable": False,
            "label": "sans direction lisible ni sur le Jour ni sur le 4h"}


DAY_WATCH_RECENT_BARS = 5      # « récent » = dans les 5 dernières bougies D1 (au-delà, ce n'est plus une veille)


def day_watch(d1: list[Bar], lb: int = 2, recent_bars: int = DAY_WATCH_RECENT_BARS) -> dict:
    """VEILLE DU JOUR (« on ne sait jamais, regardons si quelque chose se prépare ») — ANNOTATION.

    On cherche sur les bougies D1 un CHoCH RÉCENT **contre** le biais D1 en cours : c'est le signe
    enseigné d'un retournement EN FORMATION. C'est une information, JAMAIS un veto — la charte dit
    d'observer avant de fermer une porte, et rien ici ne retire un setup ni n'en ajoute un.

    Renvoie {} (pas d'annotation) quand il n'y a rien à dire : historique trop court, Jour déjà en
    range (aucun biais à retourner), aucun CHoCH, ou CHoCH trop ancien. On n'invente rien.
    """
    if len(d1) <= 2 * lb + 2:
        return {}                          # même seuil que compute_bias : sans structure, pas d'avis
    swings = find_swings(d1, lb)
    bd1 = market_bias(swings)
    if bd1 not in ("long", "short"):
        return {}                          # pas de biais en cours → « retournement » n'a aucun sens
    direction = 1 if bd1 == "long" else -1
    idx = detect_choch(d1, swings, direction)
    if idx is None:
        return {}
    bars_ago = len(d1) - 1 - idx
    if bars_ago > max(0, int(recent_bars)):
        return {}                          # cassure ancienne : ce n'est plus « en formation »
    sens = "baissier" if direction > 0 else "haussier"
    quand = "sur la dernière bougie" if bars_ago == 0 else f"il y a {bars_ago} bougie" + ("s" if bars_ago > 1 else "")
    return {"flag": True, "case": "choch", "dir": "short" if direction > 0 else "long",
            "against": bd1, "bars_ago": int(bars_ago),
            "note": f"CHoCH {sens} récent sur le Jour, {quand}"}
