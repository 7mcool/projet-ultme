"""Ce que l'IA « voit » à la clôture d'une bougie — CAUSAL : la valeur en i n'utilise que les bougies ≤ i.

Les briques des cours sont des ENTRÉES, pas des règles : biais structurel H4/D1 (même code que le
cerveau OMNI, source de vérité unique), premium/discount, sweep de liquidité, displacement, killzones
(heure). L'IA apprend seule le poids de chacune — y compris un poids nul si la brique n'apporte rien.
"""
from __future__ import annotations

import math

from ._omni import OmniBar, find_swings, market_bias
from .config import ATR_N, FEATURE_CLIP, NAMES, TF_MS
from .data import Bar

BASE_FEATURES: tuple[str, ...] = (
    "ret_1", "ret_4", "ret_24", "ret_120", "vol_regime", "rsi", "ema50", "ema200",
    "pd_24", "pd_120", "bias_h4", "bias_d1", "sweep", "displacement", "volume_z",
    "hour_sin", "hour_cos", "weekend",
)
FEATURES: tuple[str, ...] = BASE_FEATURES + tuple(f"is_{n}" for n in NAMES)
N_FEATURES = len(FEATURES)

_H4_MS = 4 * TF_MS
_D1_MS = 24 * TF_MS
_BIAS_VAL = {"long": 1.0, "short": -1.0, "range": 0.0}


def _ema(values: list[float], n: int) -> list[float]:
    a = 2.0 / (n + 1)
    out, e = [], values[0]
    for v in values:
        e = a * v + (1 - a) * e
        out.append(e)
    return out


def _atr(bars: list[Bar], n: int) -> list[float]:
    out, a = [], 0.0
    for i, b in enumerate(bars):
        tr = b.high - b.low if i == 0 else max(b.high, bars[i - 1].close) - min(b.low, bars[i - 1].close)
        a = tr if i == 0 else (a * (n - 1) + tr) / n
        out.append(a)
    return out


def _rsi(closes: list[float], n: int = 14) -> list[float]:
    out, up, dn = [50.0], 0.0, 0.0
    for i in range(1, len(closes)):
        d = closes[i] - closes[i - 1]
        up = (up * (n - 1) + max(d, 0.0)) / n
        dn = (dn * (n - 1) + max(-d, 0.0)) / n
        out.append(50.0 if up + dn == 0 else 100.0 * up / (up + dn))
    return out


def _resample(bars: list[Bar], period_ms: int) -> list[OmniBar]:
    out: list[OmniBar] = []
    key = None
    for b in bars:
        k = b.ts // period_ms
        if k != key:
            out.append(OmniBar(k * period_ms, b.open, b.high, b.low, b.close, b.volume))
            key = k
        else:
            o = out[-1]
            o.high, o.low, o.close, o.volume = max(o.high, b.high), min(o.low, b.low), b.close, o.volume + b.volume
    return out


def htf_bias(bars: list[Bar], i: int, period_ms: int, lookback: int) -> float:
    """Biais HH/HL (règle des cours) sur les bougies HTF CLOSES à la clôture de la bougie i."""
    end = i + 1
    if (bars[i].ts + TF_MS) % period_ms:                 # bougie HTF en cours → exclue
        cur = bars[i].ts // period_ms
        while end > 0 and bars[end - 1].ts // period_ms == cur:
            end -= 1
    htf = _resample(bars[max(0, end - lookback):end], period_ms)
    return _BIAS_VAL[market_bias(find_swings(htf, lb=2))] if len(htf) >= 7 else 0.0


def _clip(x: float) -> float:
    return max(-FEATURE_CLIP, min(FEATURE_CLIP, x))


class Series:
    """Indicateurs précalculés d'un instrument (tous causaux) + vecteur de features à l'indice i."""

    def __init__(self, name: str, bars: list[Bar]):
        self.name = name
        self.bars = bars
        self.index = {b.ts: i for i, b in enumerate(bars)}
        closes = [b.close for b in bars]
        self.atr = _atr(bars, ATR_N) if bars else []
        self.ema50 = _ema(closes, 50) if bars else []
        self.ema200 = _ema(closes, 200) if bars else []
        self.rsi = _rsi(closes) if bars else []
        self.logv = [math.log1p(max(b.volume, 0.0)) for b in bars]
        self._cache: dict[int, list[float] | None] = {}

    def features(self, i: int) -> list[float] | None:
        if i in self._cache:
            return self._cache[i]
        self._cache[i] = x = self._compute(i)
        return x

    def _compute(self, i: int) -> list[float] | None:
        bars = self.bars
        if i < 200 or i >= len(bars):
            return None
        b, atr = bars[i], self.atr[i]
        c = b.close
        if atr <= 0 or c <= 0:
            return None
        atrp = atr / c

        def ret(n: int) -> float:
            return math.log(c / bars[i - n].close) / (atrp * math.sqrt(n))

        mean_atr = sum(self.atr[i - 119:i + 1]) / 120.0
        hi24 = max(x.high for x in bars[i - 23:i + 1])
        lo24 = min(x.low for x in bars[i - 23:i + 1])
        hi120 = max(x.high for x in bars[i - 119:i + 1])
        lo120 = min(x.low for x in bars[i - 119:i + 1])
        prev_hi = max(x.high for x in bars[i - 24:i])
        prev_lo = min(x.low for x in bars[i - 24:i])
        sweep = 0.0
        if b.low < prev_lo and c > prev_lo:
            sweep += 1.0                                  # liquidité vendeuse prise puis réintégrée
        if b.high > prev_hi and c < prev_hi:
            sweep -= 1.0
        amp = b.high - b.low
        disp = 0.0 if amp <= 0 else (c - b.open) / amp * min(amp / atr, 3.0)
        win = self.logv[i - 120:i]
        mu = sum(win) / len(win)
        sd = math.sqrt(sum((v - mu) ** 2 for v in win) / len(win))
        vol_z = 0.0 if sd <= 1e-12 else (self.logv[i] - mu) / sd
        close_ts = b.ts + TF_MS
        hour = (close_ts // TF_MS) % 24
        dow = (close_ts // (24 * TF_MS) + 3) % 7        # 0 = lundi (epoch = jeudi)

        base = [
            math.log(c / bars[i - 1].close) / atrp,
            ret(4), ret(24), ret(120),
            math.log(atr / mean_atr) if mean_atr > 0 else 0.0,
            (self.rsi[i] - 50.0) / 25.0,
            (c - self.ema50[i]) / atr / 3.0,
            (c - self.ema200[i]) / atr / 6.0,
            ((c - lo24) / (hi24 - lo24) - 0.5) * 2.0 if hi24 > lo24 else 0.0,
            ((c - lo120) / (hi120 - lo120) - 0.5) * 2.0 if hi120 > lo120 else 0.0,
            htf_bias(bars, i, _H4_MS, 480),
            htf_bias(bars, i, _D1_MS, 24 * 40),
            sweep,
            disp,
            vol_z,
            math.sin(2 * math.pi * hour / 24.0),
            math.cos(2 * math.pi * hour / 24.0),
            1.0 if dow >= 5 else 0.0,
        ]
        onehot = [1.0 if n == self.name else 0.0 for n in NAMES]
        return [_clip(v) for v in base] + onehot
