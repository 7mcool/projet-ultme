"""Structure de marché — PUR (aucun I/O). BOS / CHoCH / biais, fidèle aux cours.

Cours (LA_METHODE_FORMATIONS §1, DEEP_FORMATION_SMC_ICT §2) :
- swing valide = demi-tour majeur ; on ne garde que les vrais pics/creux.
- BIAIS par la STRUCTURE seule : haussier = HH + HL (dernier creux casse le pic précédent).
- BOS = cassure DANS le sens de la tendance, par le CORPS.
- CHoCH = cassure du dernier creux/pic valide opposé, par le CORPS (alerte de retournement).
- displacement = cassure violente, ≥50 % du corps au-delà du niveau (mèche seule = piège).
"""
from __future__ import annotations

from .types import Bar, Swing


def find_swings(bars: list[Bar], lb: int = 2) -> list[Swing]:
    """Pivots fractals : haut si strictement > `lb` bougies avant et ≥ `lb` bougies après (miroir pour bas).
    Une seule bougie ne peut PAS être à la fois pivot haut ET bas (outside bar) : on départage par le sens
    de la bougie (clôture>ouverture → haut) pour ne pas compter une bougie unique comme deux pivots."""
    out: list[Swing] = []
    n = len(bars)
    for i in range(lb, n - lb):
        hi = bars[i].high
        lo = bars[i].low
        is_high = all(hi > bars[j].high for j in range(i - lb, i)) and all(hi >= bars[j].high for j in range(i + 1, i + lb + 1))
        is_low = all(lo < bars[j].low for j in range(i - lb, i)) and all(lo <= bars[j].low for j in range(i + 1, i + lb + 1))
        if is_high and is_low:                 # outside bar : garder un seul pivot (sens de la bougie)
            if bars[i].close >= bars[i].open:
                is_low = False
            else:
                is_high = False
        if is_high:
            out.append(Swing(i, bars[i].ts, hi, "high"))
        if is_low:
            out.append(Swing(i, bars[i].ts, lo, "low"))
    out.sort(key=lambda s: (s.idx, 0 if s.kind == "high" else 1))
    return out


def _alt(swings: list[Swing]) -> list[Swing]:
    """Ne garde qu'une alternance haut/bas propre (le pivot extrême quand deux mêmes types se suivent)."""
    seq: list[Swing] = []
    for s in swings:
        if not seq or seq[-1].kind != s.kind:
            seq.append(s)
        else:
            prev = seq[-1]
            if (s.kind == "high" and s.price >= prev.price) or (s.kind == "low" and s.price <= prev.price):
                seq[-1] = s
    return seq


def market_bias(swings: list[Swing]) -> str:
    """'long' si 2 derniers hauts montants ET 2 derniers bas montants (HH+HL) ; 'short' miroir ; sinon 'range'."""
    seq = _alt(swings)
    highs = [s for s in seq if s.kind == "high"]
    lows = [s for s in seq if s.kind == "low"]
    if len(highs) < 2 or len(lows) < 2:
        return "range"
    hh = highs[-1].price > highs[-2].price
    hl = lows[-1].price > lows[-2].price
    lh = highs[-1].price < highs[-2].price
    ll = lows[-1].price < lows[-2].price
    if hh and hl:
        return "long"
    if lh and ll:
        return "short"
    return "range"


def mark_valid_swings(swings: list[Swing]) -> list[Swing]:
    """Marque `valid` un pivot qui a cassé le pivot opposé précédent (a produit un BOS)."""
    seq = _alt(swings)
    last_high = last_low = None
    for s in seq:
        if s.kind == "high":
            if last_high is not None and s.price > last_high.price and last_low is not None:
                s.valid = True
            last_high = s
        else:
            if last_low is not None and s.price < last_low.price and last_high is not None:
                s.valid = True
            last_low = s
    return seq


def displacement_ratio(bar: Bar, level: float, direction: int) -> float:
    """Part du dépassement du `level` par la bougie, normalisée par l'amplitude. direction 1=haussier, -1=baissier.
    ≥0.50 = displacement (corps), ≥0.66 = fort. <0 si la clôture n'a pas dépassé le niveau."""
    if bar.amplitude <= 0:
        return 0.0
    over = (bar.close - level) if direction > 0 else (level - bar.close)
    return over / bar.amplitude


def _break_index(bars: list[Bar], ref: Swing, direction: int, min_disp: float) -> int | None:
    """Indice de la PREMIÈRE bougie qui casse `ref` par le CORPS avec displacement ≥ min_disp."""
    for i in range(ref.idx + 1, len(bars)):
        b = bars[i]
        broke = (b.close > ref.price) if direction > 0 else (b.close < ref.price)
        if broke and displacement_ratio(b, ref.price, direction) >= min_disp:
            return i
    return None


def detect_bos(bars: list[Bar], swings: list[Swing], direction: int, min_disp: float = 0.50,
               lookback_pivots: int = 1) -> int | None:
    """Indice de la bougie qui casse (par le CORPS, displacement ≥ min_disp) un pivot dans le sens.

    direction 1 : casse un swing haut ; -1 : casse un swing bas. None si aucune cassure.

    `lookback_pivots` = nombre de DERNIERS pivots du sens examinés ; on retient la cassure la PLUS
    RÉCENTE trouvée parmi eux. Pourquoi (mesure du 20/07) : un pivot n'est validé qu'après `lb`
    bougies, donc l'impulsion qui vient de casser la structure crée elle-même un nouveau pivot
    encore intact — en ne regardant QUE le dernier pivot, le BOS réel était oublié dès qu'il
    datait de quelques bougies (OB disponible sur 5,1 % des tours seulement ; 72 % avec k=3).
    La DÉFINITION du BOS est inchangée (clôture du corps au-delà d'un swing, displacement ≥ 0.50) :
    on élargit seulement la fenêtre de RECHERCHE. lookback_pivots=1 = comportement historique.
    """
    seq = _alt(swings)
    want = "high" if direction > 0 else "low"
    refs = [s for s in seq if s.kind == want]
    if not refs:
        return None
    refs = refs[-max(1, int(lookback_pivots)):]
    best: int | None = None
    for ref in refs:
        idx = _break_index(bars, ref, direction, min_disp)
        if idx is not None and (best is None or idx > best):
            best = idx                      # la cassure la plus RÉCENTE gouverne (BOS courant)
    return best


def detect_choch(bars: list[Bar], swings: list[Swing], direction: int, min_disp: float = 0.50,
                 lookback_pivots: int = 1) -> int | None:
    """CHoCH = cassure du DERNIER pivot opposé au biais courant, par le corps.
    direction = biais courant (1 haussier). Un CHoCH baissier casse le dernier creux.

    HONNÊTETÉ (docstring corrigée le 21/07, comportement INCHANGÉ) : la notion de pivot « VALIDE »
    des cours (un pivot qui a produit un BOS — `mark_valid_swings` existe) n'est PAS appliquée
    ici : on délègue à detect_bos(-direction), qui prend simplement le(s) dernier(s) pivot(s) du
    type opposé. L'ancienne docstring promettait « valide » sans que le code le fasse. Brancher
    mark_valid_swings changerait quelles zones sont périmées → pas sans mesure (règle d'or).
    `lookback_pivots` reste à 1 par défaut : le CHoCH ne fait que RETIRER des zones (péremption),
    l'élargir sans mesure supprimerait des setups — on ne durcit rien sans chiffre."""
    return detect_bos(bars, swings, -direction, min_disp, lookback_pivots=lookback_pivots)


def body_closed_beyond(bars: list[Bar], level: float, direction: int, since_ts: int = 0) -> bool:
    """True si une bougie CLÔTURÉE a fermé son CORPS au-delà de `level` (jamais une mèche).

    Cours : « la cassure exige une CLÔTURE de corps au-delà du niveau ». Sert au scénario B
    (entrée en cassure) : tant que c'est faux, la cassure n'est pas confirmée. `since_ts` borne la
    recherche aux bougies postérieures à un événement (formation de la zone)."""
    for b in bars:
        if b.ts <= since_ts:
            continue
        # « corps au-delà » = la CLÔTURE dépasse le niveau (même critère que detect_bos, qui juge la
        # cassure sur close) : une bougie dont seule la mèche dépasse ne confirme rien.
        if direction > 0 and b.close > level:
            return True
        if direction < 0 and b.close < level:
            return True
    return False
