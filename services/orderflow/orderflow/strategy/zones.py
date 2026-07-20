"""Zones / PD arrays — PUR. Order Blocks + FVG, fidèle aux cours.

Cours (DEEP_SMART_MONEY_CONCEPTS §5-6) :
- Order Block : base candle (corps < 50 % amplitude) suivie d'une impulsion (≥ ERC) qui casse la zone
  opposée (BOS) et contient de l'imbalance (FVG). Demand en tendance haussière, supply en baissière.
  Proximal = niveau d'entrée, distal = mèche extrême = au-delà = stop. Zone mitigée (touchée) = exclue.
- FVG : vide entre la mèche haute de la 1re bougie et la mèche basse de la 3e (imbalance fraîche).
  On entre par la ZONE, jamais dans la FVG, jamais de SL dans la FVG. near + mitigation ≤ 1.
"""
from __future__ import annotations

from .structure import detect_bos
from .types import Bar, Swing, Zone


def find_fvg(bars: list[Bar], direction: int, symbol: str = "", tf: str = "") -> list[Zone]:
    """FVG (imbalance) sur triplets. direction 1 = demand (gap haussier), -1 = supply, 0 = les deux.
    `mitigations` = nombre de bougies postérieures qui ont pénétré le gap (0 = vierge)."""
    res: list[Zone] = []
    n = len(bars)
    for i in range(1, n - 1):
        a, c = bars[i - 1], bars[i + 1]
        if direction >= 0 and c.low > a.high:                       # gap haussier
            bot, top = a.high, c.low
            mit = sum(1 for b in bars[i + 2:] if b.low <= top)
            res.append(Zone(symbol, tf, "FVG", "demand", proximal=top, distal=bot,
                            impulse_hi=c.high, impulse_lo=a.low, created_ts=bars[i].ts,
                            formed_ts=c.ts, has_fvg=True, mitigations=mit))
        if direction <= 0 and c.high < a.low:                       # gap baissier
            top, bot = a.low, c.high
            mit = sum(1 for b in bars[i + 2:] if b.high >= bot)
            res.append(Zone(symbol, tf, "FVG", "supply", proximal=bot, distal=top,
                            impulse_hi=a.high, impulse_lo=c.low, created_ts=bars[i].ts,
                            formed_ts=c.ts, has_fvg=True, mitigations=mit))
    return res


def _one_ob(bars: list[Bar], swings: list[Swing], direction: int,
            symbol: str, tf: str, base_body_max: float,
            bos_lookback_pivots: int = 1) -> tuple[Zone | None, int]:
    """OB le plus récent dans le sens du biais sur `bars` : base candle (corps < base_body_max) avant
    l'impulsion qui a produit le dernier BOS. Retourne (zone|None, base_idx) — base_idx sert à borner la
    recherche de l'OB PRÉCÉDENT (multi-OB). broke_opposite=True ; has_fvg si imbalance dans l'impulsion.
    `bos_lookback_pivots` : nb de derniers pivots examinés pour retrouver la cassure (cf. structure)."""
    bos_idx = detect_bos(bars, swings, direction, lookback_pivots=bos_lookback_pivots)
    if bos_idx is None:
        return None, -1
    base_idx = None
    # STRICTEMENT avant la bougie BOS : detect_bos n'exige pas que la bougie de cassure soit du bon sens,
    # donc une bougie BOS de couleur OPPOSÉE (ex. gap-up qui clôture rouge mais au-dessus du swing) serait
    # sinon prise comme base → OB dégénéré sur la bougie d'impulsion elle-même. range(-1,-1,-1) = vide si bos_idx==0.
    for i in range(bos_idx - 1, -1, -1):
        b = bars[i]
        if direction > 0 and b.bearish:
            base_idx = i
            break
        if direction < 0 and b.bullish:
            base_idx = i
            break
    if base_idx is None:
        return None, -1
    base = bars[base_idx]
    leg = bars[base_idx:bos_idx + 1]
    hi = max(x.high for x in leg)
    lo = min(x.low for x in leg)
    has_fvg = bool(find_fvg(bars[max(0, base_idx - 1):bos_idx + 2], direction))
    erc = sum(1 for x in bars[base_idx + 1:bos_idx + 1] if x.body_ratio > 0.5)   # bougies ERC de l'impulsion
    # Proximal = bord du CORPS de la base candle (cours : "corps de clôture"), distal = mèche extrême.
    if direction > 0:
        side, proximal, distal = "demand", max(base.open, base.close), base.low
    else:
        side, proximal, distal = "supply", min(base.open, base.close), base.high
    z = Zone(symbol, tf, "OB", side, proximal=proximal, distal=distal,
             impulse_hi=hi, impulse_lo=lo, created_ts=base.ts, formed_ts=bars[bos_idx].ts,
             has_fvg=has_fvg, broke_opposite=True)
    # base fragile seulement si son corps ≥ seuil (pas une vraie base). L'exigence ≥2 ERC n'est PAS
    # un gate dur (elle réduit le volume sans preuve costée) — à re-coster avant de durcir. (erc=%d calculé)
    _ = erc
    if base.body_ratio >= base_body_max:
        z.status = "weak_base"
    return z, base_idx


def find_order_blocks(bars: list[Bar], swings: list[Swing], direction: int,
                      symbol: str = "", tf: str = "", base_body_max: float = 0.50,
                      max_ob: int = 1, bos_lookback_pivots: int = 1) -> list[Zone]:
    """Cartographie les `max_ob` Order Blocks les plus récents dans le sens du biais (cours :
    "cartographier À L'AVANCE les POI"). max_ob=1 = comportement historique (dernier OB seulement).
    Chaque OB additionnel est cherché STRICTEMENT avant la base candle du précédent (pas de doublon).
    Les swings sont filtrés par indice pour rester cohérents avec le préfixe de bougies analysé."""
    zones: list[Zone] = []
    end = len(bars)
    for _ in range(max(1, max_ob)):
        if end < 3:
            break
        seg = bars[:end]
        seg_swings = [s for s in swings if s.idx < end]   # indices alignés (seg = préfixe)
        z, base_idx = _one_ob(seg, seg_swings, direction, symbol, tf, base_body_max,
                              bos_lookback_pivots=bos_lookback_pivots)
        if z is None:
            break
        zones.append(z)
        end = base_idx           # l'OB suivant (plus ancien) se cherche STRICTEMENT avant cette base
    return zones


def zone_mitigation(zone: Zone, bars_after: list[Bar]) -> int:
    """Nombre de bougies postérieures qui ont touché la zone (une seule mèche suffit à mitiger)."""
    return sum(1 for b in bars_after if b.low <= zone.zone_hi and b.high >= zone.zone_lo)


def refresh_zone_status(zone: Zone, bars_after: list[Bar]) -> Zone:
    """Met à jour mitigations/status d'une zone au vu des bougies postérieures à sa création."""
    zone.mitigations = zone_mitigation(zone, bars_after)
    if zone.mitigations > 1 and zone.status in ("fresh", "armed"):
        zone.status = "mitigated"
    return zone
