"""Bougies H1 publiques, sans clé, stdlib seulement. Fournisseurs vérifiés le 2026-10-04 :

- Binance : `data-api.binance.vision` (miroir public market-data). `api.binance.com` répond 451
  depuis les IP US (runners GitHub compris) — ne pas l'utiliser ici.
- Yahoo   : `/v8/finance/chart` en 60m sur 60 jours (forex + futures or/argent). Volume forex = 0.

Seules les bougies CLÔTURÉES et alignées sur l'heure sont gardées (Yahoo ajoute un point « live »).
"""
from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass

from .config import TF_MS, Instrument

BINANCE_URL = "https://data-api.binance.vision/api/v3/klines?symbol={ticker}&interval=1h&limit=1000"
YAHOO_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=60m&range=60d"
USER_AGENT = "Mozilla/5.0 (omni-ai-trader; paper research)"


@dataclass(slots=True, frozen=True)
class Bar:
    ts: int          # ms epoch de l'OUVERTURE
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


def _clean(bars: list[Bar], now_ms: int) -> list[Bar]:
    seen: dict[int, Bar] = {}
    for b in bars:
        if b.ts % TF_MS or b.ts + TF_MS > now_ms:
            continue
        if not (b.low <= min(b.open, b.close) and b.high >= max(b.open, b.close) and b.low > 0):
            continue
        seen[b.ts] = b
    return [seen[t] for t in sorted(seen)]


def parse_binance(payload: list, now_ms: int) -> list[Bar]:
    out = []
    for k in payload:
        out.append(Bar(int(k[0]), float(k[1]), float(k[2]), float(k[3]), float(k[4]), float(k[5])))
    return _clean(out, now_ms)


def parse_yahoo(payload: dict, now_ms: int) -> list[Bar]:
    res = (payload.get("chart") or {}).get("result") or []
    if not res:
        return []
    r = res[0]
    ts = r.get("timestamp") or []
    q = ((r.get("indicators") or {}).get("quote") or [{}])[0]
    o, h, l, c, v = (q.get(k) or [] for k in ("open", "high", "low", "close", "volume"))
    out = []
    for i, t in enumerate(ts):
        try:
            vals = (o[i], h[i], l[i], c[i])
        except IndexError:
            break
        if any(x is None for x in vals):
            continue
        vol = v[i] if i < len(v) and v[i] is not None else 0.0
        out.append(Bar(int(t) * 1000, float(vals[0]), float(vals[1]), float(vals[2]), float(vals[3]), float(vol)))
    return _clean(out, now_ms)


def _get_json(url: str, timeout: float = 20.0):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch(inst: Instrument, now_ms: int) -> list[Bar]:
    if inst.provider == "binance":
        return parse_binance(_get_json(BINANCE_URL.format(ticker=inst.ticker)), now_ms)
    if inst.provider == "yahoo":
        return parse_yahoo(_get_json(YAHOO_URL.format(ticker=inst.ticker)), now_ms)
    raise ValueError(f"fournisseur inconnu : {inst.provider}")
