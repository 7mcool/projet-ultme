"""Fabriques de bougies pour les tests stratégie."""
from orderflow.strategy.types import Bar


def mkbar(o, h, l, c, i=0):
    return Bar(ts=i * 3_600_000, open=o, high=h, low=l, close=c, volume=1.0)


def series(rows):
    """rows = list de (o,h,l,c) → list[Bar] avec ts croissant."""
    return [mkbar(o, h, l, c, i) for i, (o, h, l, c) in enumerate(rows)]


# Tendance haussière propre : hauts 20/26/32 (HH), bas 11/15 (HL), puis BOS au-dessus de 32.
UPTREND = series([
    (9, 12, 8, 10),     # 0
    (10, 16, 10, 15),   # 1
    (15, 20, 16, 18),   # 2  pic1=20
    (18, 17, 13, 15),   # 3
    (15, 15, 11, 12),   # 4  creux1=11
    (12, 19, 15, 18),   # 5
    (18, 26, 21, 24),   # 6  pic2=26 (HH)
    (24, 22, 18, 20),   # 7
    (20, 20, 15, 17),   # 8  creux2=15 (HL)
    (17, 24, 20, 23),   # 9
    (23, 32, 27, 30),   # 10 pic3=32 (HH)
    (30, 28, 24, 26),   # 11
    (26, 26, 23, 24),   # 12
    (24, 30, 27, 29),   # 13
    (29, 36, 30, 35),   # 14 BOS : close 35 > 32
])

# UPTREND dont la base candle finale (idx12) a un corps fin → OB demand "fresh" exploitable.
UPTREND_OB = series([
    (9, 12, 8, 10), (10, 16, 10, 15), (15, 20, 16, 18), (18, 17, 13, 15),
    (15, 15, 11, 12), (12, 19, 15, 18), (18, 26, 21, 24), (24, 22, 18, 20),
    (20, 20, 15, 17), (17, 24, 20, 23), (23, 32, 27, 30), (30, 28, 24, 26),
    (24.3, 26, 23, 24.0),   # 12 base candle bearish à corps fin
    (24, 30, 27, 29),       # 13
    (29, 36, 30, 35),       # 14 BOS
])

# Petite séquence OB demand : base candle bearish à corps fin (idx4) puis impulsion qui casse le pic (BOS).
OB_DEMAND = series([
    (9, 10, 8, 9.5),      # 0
    (9.5, 11, 9, 10.5),   # 1
    (10.5, 14, 10, 13),   # 2  pic=14
    (13, 13, 11, 11.5),   # 3
    (10.2, 12, 9, 10.0),  # 4  base candle bearish, corps 0.2 / amp 3
    (10, 15, 10, 15),     # 5  ERC
    (15, 19, 15, 19),     # 6  BOS close 19 > 14
    (19, 21, 19, 20),     # 7
])
