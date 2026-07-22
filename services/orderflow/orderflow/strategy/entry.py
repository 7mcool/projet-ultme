"""Entrée / SL / TP — PUR. Fidèle aux cours + mesures.

- Entrée LIMITE profonde : proximal ∓ 0.70·ATR (entrer profond, pas serré à la proximal). [mesuré : -0.70 ATR domine]
- SL structurel au-delà du distal (jamais dans la FVG). [mesuré : SL large domine]
- TP FIX 1R. [mesuré : FIX 1R domine ; gros R:R = perdant]
"""
from __future__ import annotations

from .types import Bar, Zone


def atr(bars: list[Bar], period: int = 14) -> float:
    """ATR (moyenne simple des true ranges) sur les `period` dernières bougies."""
    if len(bars) < 2:
        return 0.0
    trs: list[float] = []
    for i in range(1, len(bars)):
        h, l, pc = bars[i].high, bars[i].low, bars[i - 1].close
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    window = trs[-period:] if len(trs) >= period else trs
    return sum(window) / len(window) if window else 0.0


def adr(d1_bars: list[Bar], period: int = 14) -> float:
    """Average Daily Range (amplitude moyenne des D1) — sert au réalisme du TP et au contexte (cours)."""
    if len(d1_bars) < 1:
        return 0.0
    window = d1_bars[-period:]
    return sum(b.high - b.low for b in window) / len(window)


# MARGE ANTI-MÈCHE (cours) : « le stop se place JUSTE AU-DELÀ du distal, jamais collé ; la marge
# dépend de l'UT et de la VOLATILITÉ ». On l'exprime donc en ATR (seule mesure de volatilité dont on
# dispose partout), bornée des deux côtés pour qu'un ATR aberrant ne produise ni un stop collé ni un
# stop absurde. Les bornes sont des choix de PRUDENCE assumés (aucune mesure ne les a validées).
SL_BUFFER_MIN_ATR = 0.05
SL_BUFFER_MAX_ATR = 0.60

# PHASE C (22/07) — SL VARIABLE piloté par la zone. Remplace le plancher fixe 1.0 ATR par une
# distance proportionnelle à la largeur de la zone. La zone pilote son stop ; 1.0 ATR devient
# un PLAFOND (max), plus un plancher. Shadow d'abord : `sl_variable_enabled=False` par défaut.
# MIN = plancher bas (jamais de stop absurde sur micro-zone). MAX = plafond haut (stop jamais
# démesuré). ZONE_MULT = le stop vaut N× la largeur de la zone en ATR.
SL_VARIABLE_MIN_ATR = 0.5    # plancher bas : zone de 0.26 ATR → SL ≥ 0.50 ATR
SL_VARIABLE_MAX_ATR = 1.5    # plafond haut : zone de 2.0 ATR → SL ≤ 1.50 ATR
SL_VARIABLE_ZONE_MULT = 2.0  # stop = 2× largeur de zone (ex : zone 0.26 → 0.52 ATR)


def sl_buffer(atr_val: float, k_atr: float,
              lo_atr: float = SL_BUFFER_MIN_ATR, hi_atr: float = SL_BUFFER_MAX_ATR) -> tuple[float, float]:
    """(marge en prix, marge en ATR) = clamp(k_atr·ATR, lo_atr·ATR, hi_atr·ATR). PURE, testable."""
    if atr_val <= 0:
        return 0.0, 0.0
    k = max(float(lo_atr), min(float(hi_atr), float(k_atr)))
    return k * atr_val, k


def build_entry(zone: Zone, atr_val: float, deep_atr: float = 0.70, sl_buffer_atr: float = 0.15,
                min_stop_atr: float = 1.0, fvg_bounds: tuple[float, float] | None = None,
                sl_variable: bool = False) -> dict | None:
    """Construit entry/sl/tp d'une zone (scénario A : repli, ordre LIMITE).

    SL STRUCTUREL au-delà du distal + MARGE ANTI-MÈCHE (clamp(k·ATR)), PLANCHER min_stop_atr·ATR
    (cours : SL LARGE, jamais serré) → évite l'effondrement du stop sur zone étroite (donc pas de lot
    surdimensionné). Retourne None si SL tomberait DANS la FVG (interdit par les cours).
    Journalise sl_atr (distance du SL en ATR) et sl_buffer_atr (marge effectivement appliquée).

    Phase C (22/07) — sl_variable=True : le plancher n'est plus fixe (1.0 ATR) mais piloté par la
    GÉOMÉTRIE de la zone. stop_dist = clamp(zone_width * SL_VARIABLE_ZONE_MULT * ATR,
    SL_VARIABLE_MIN_ATR * ATR, SL_VARIABLE_MAX_ATR * ATR). Résultat : zones étroites → stop
    réduit (0.5-0.8 ATR), zones larges → stop élargi (1.0-1.5 ATR). Mesuré en shadow d'abord."""
    if atr_val <= 0:
        return None
    min_stop = min_stop_atr * atr_val
    # Phase C — SL variable : le plancher dépend de la zone, pas d'une constante
    sl_mode = "fixed_floor"
    if sl_variable and atr_val > 0:
        zone_w = (zone.zone_hi - zone.zone_lo) / atr_val
        zone_sl_atr = zone_w * SL_VARIABLE_ZONE_MULT
        min_stop = max(SL_VARIABLE_MIN_ATR * atr_val,
                       min(zone_sl_atr * atr_val, SL_VARIABLE_MAX_ATR * atr_val))
        sl_mode = "zone_geometry"
    buf, buf_k = sl_buffer(atr_val, sl_buffer_atr)
    if zone.side == "demand":                      # long
        entry = zone.proximal - deep_atr * atr_val
        entry = max(entry, zone.zone_lo)           # rester dans la zone (achat profond)
        sl = zone.distal - buf                     # STRUCTUREL (au-delà du distal) + marge anti-mèche
        if entry - sl < min_stop:                  # PLANCHER : SL jamais serré
            sl = entry - min_stop
        risk = entry - sl
        if risk <= 0:
            return None
        tp = entry + risk                          # 1R
        direction = "long"
    else:                                          # supply → short
        entry = zone.proximal + deep_atr * atr_val
        entry = min(entry, zone.zone_hi)
        sl = zone.distal + buf
        if sl - entry < min_stop:
            sl = entry + min_stop
        risk = sl - entry
        if risk <= 0:
            return None
        tp = entry - risk
        direction = "short"

    if fvg_bounds is not None:
        lo, hi = min(fvg_bounds), max(fvg_bounds)
        if lo <= sl <= hi:                         # SL dans la FVG → rejet
            return None

    return {"entry": round(entry, 8), "sl": round(sl, 8), "tp": round(tp, 8),
            "rr": 1.0, "direction": direction, "risk_dist": round(abs(risk), 8),
            "order_kind": "limit", "trigger": 0.0, "scenario": "A",
            "sl_atr": round(abs(risk) / atr_val, 3), "sl_buffer_atr": round(buf_k, 3),
            "sl_mode": sl_mode}


def build_breakout(zone: Zone, atr_val: float, cur_price: float, sl_buffer_atr: float = 0.15,
                   min_stop_atr: float = 1.0, max_trigger_atr: float = 3.0) -> dict | None:
    """Scénario B des cours : entrée en CASSURE CONFIRMÉE de la zone (ordre STOP).

    « Deux entrées sont enseignées : le repli sur zone (limite) ET la cassure (stop), la cassure
    exigeant une CLÔTURE de corps au-delà du niveau. On accepte deux scénarios sur la même zone. »

    - déclencheur = le NIVEAU qui confirme le scénario (haut de la zone en achat, bas en vente),
      dépassé d'une marge anti-mèche : un simple pic ne doit pas armer l'ordre ;
    - SL = sous/au-dessus du NIVEAU CASSÉ (et non le distal de la zone) + la même marge, puis
      PLANCHER min_stop_atr·ATR (les cours refusent un stop serré) ;
    - TP = 1R (règle mesurée, identique au scénario A).

    Retourne None si la géométrie n'est pas SAINE : R ≤ 0, SL du mauvais côté, déclencheur déjà
    dépassé par le marché (on ne court pas après un prix parti) ou trop loin (> max_trigger_atr·ATR).
    """
    if atr_val <= 0 or cur_price is None or cur_price <= 0:
        return None
    buf, buf_k = sl_buffer(atr_val, sl_buffer_atr)
    min_stop = min_stop_atr * atr_val
    if zone.side == "demand":                      # cassure HAUSSIÈRE du haut de la zone
        level = zone.zone_hi
        trigger = level + buf
        sl = level - buf
        if trigger - sl < min_stop:
            sl = trigger - min_stop
        if sl >= trigger or trigger <= cur_price:  # stop d'achat : toujours AU-DESSUS du marché
            return None
        risk = trigger - sl
        tp = trigger + risk
        direction = "long"
    else:                                          # cassure BAISSIÈRE du bas de la zone
        level = zone.zone_lo
        trigger = level - buf
        sl = level + buf
        if sl - trigger < min_stop:
            sl = trigger + min_stop
        if sl <= trigger or trigger >= cur_price:
            return None
        risk = sl - trigger
        tp = trigger - risk
        direction = "short"
    if risk <= 0:
        return None
    if abs(trigger - cur_price) > max_trigger_atr * atr_val:
        return None                                # cassure trop lointaine = plan théorique, pas un plan
    return {"entry": round(trigger, 8), "sl": round(sl, 8), "tp": round(tp, 8),
            "rr": 1.0, "direction": direction, "risk_dist": round(risk, 8),
            "order_kind": "stop", "trigger": round(trigger, 8), "scenario": "B",
            "level": round(level, 8),
            "sl_atr": round(risk / atr_val, 3), "sl_buffer_atr": round(buf_k, 3)}
