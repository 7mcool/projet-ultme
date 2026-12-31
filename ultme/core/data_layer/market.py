"""
Couche données — OHLCV via yfinance.
Fournit les candles W1/D1/H4 pour l'analyse de tendance.
"""

import pandas as pd
import yfinance as yf
from loguru import logger


# Mapping symboles Exness → yfinance
SYMBOL_MAP = {
    "EURUSDm": "EURUSD=X",
    "EURUSD":  "EURUSD=X",
    "USDJPYm": "USDJPY=X",
    "USDJPY":  "USDJPY=X",
    "XAUUSDm": "GC=F",
    "XAUUSD":  "GC=F",
    "GBPUSDm": "GBPUSD=X",
    "GBPUSD":  "GBPUSD=X",
    "BTCUSDm": "BTC-USD",
    "BTCUSD":  "BTC-USD",
}


def get_candles(symbol: str, interval: str = "1wk", period: str = "1y") -> pd.DataFrame:
    """
    Récupère les chandeliers OHLCV.

    interval : "1wk" (W1), "1d" (D1), "4h" (H4), "1h" (H1)
    period   : "6mo", "1y", "2y"
    """
    yf_sym = SYMBOL_MAP.get(symbol, symbol)
    logger.debug(f"yfinance {yf_sym} interval={interval} period={period}")
    df = yf.download(yf_sym, interval=interval, period=period, progress=False, auto_adjust=True)
    if df.empty:
        logger.warning(f"Aucune donnée pour {yf_sym}")
    # Aplatir colonnes multi-index si présent
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df.index = pd.to_datetime(df.index)
    return df


def calc_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Average True Range."""
    h, l, c = df["High"], df["Low"], df["Close"]
    tr = pd.concat([
        h - l,
        (h - c.shift()).abs(),
        (l - c.shift()).abs(),
    ], axis=1).max(axis=1)
    return tr.rolling(period).mean()


def calc_ma(df: pd.DataFrame, period: int = 20) -> pd.Series:
    """Simple Moving Average sur Close."""
    return df["Close"].rolling(period).mean()


def trend_analysis(symbol: str) -> dict:
    """
    Analyse de tendance macro sur W1 + D1.
    Retourne : direction, conviction, atr, dernier_prix
    """
    # --- Weekly (biais macro) ---
    w = get_candles(symbol, interval="1wk", period="2y")
    if w.empty or len(w) < 25:
        return {"direction": "FLAT", "conviction": "LOW", "reason": "Données insuffisantes"}

    ma20w = calc_ma(w, 20).iloc[-1]
    ma50w = calc_ma(w, 50).iloc[-1] if len(w) >= 50 else None
    close_w = float(w["Close"].iloc[-1])
    atr_w   = float(calc_atr(w, 14).iloc[-1])

    # Tendance semaine courante
    pct_change_4w = (close_w - float(w["Close"].iloc[-5])) / float(w["Close"].iloc[-5]) * 100

    above_ma20 = close_w > ma20w
    above_ma50 = close_w > ma50w if ma50w else above_ma20

    # --- Daily (momentum récent) ---
    d = get_candles(symbol, interval="1d", period="6mo")
    close_d   = float(d["Close"].iloc[-1]) if not d.empty else close_w
    atr_d_raw = float(calc_atr(d, 14).iloc[-1]) if not d.empty else atr_w
    # Plafond : ATR journalier ne peut pas dépasser 2% du prix (protège contre gaps rollover futures)
    atr_d     = min(atr_d_raw, close_d * 0.02)
    ma20d     = float(calc_ma(d, 20).iloc[-1]) if not d.empty else close_d
    above_ma20d = close_d > ma20d

    # --- Décision ---
    if above_ma20 and above_ma50 and above_ma20d:
        direction  = "BUY"
        conviction = "HIGH" if pct_change_4w > 1.0 else "MEDIUM"
    elif not above_ma20 and not above_ma50 and not above_ma20d:
        direction  = "SELL"
        conviction = "HIGH" if pct_change_4w < -1.0 else "MEDIUM"
    elif above_ma20 != above_ma50:
        direction  = "BUY" if above_ma20 else "SELL"
        conviction = "LOW"
    else:
        direction  = "FLAT"
        conviction = "LOW"

    result = {
        "symbol":        symbol,
        "direction":     direction,
        "conviction":    conviction,
        "close":         close_w,       # référence hebdomadaire (biais macro)
        "close_daily":   close_d,       # prix daily = plus récent (décision market vs limit)
        "atr_weekly":    round(atr_w, 5),
        "atr_daily":     round(atr_d, 5),
        "ma20_weekly":   round(ma20w, 5),
        "pct_4w":        round(pct_change_4w, 2),
        "reason": (
            f"Prix {'au-dessus' if above_ma20 else 'en-dessous'} MA20W, "
            f"{'au-dessus' if above_ma50 else 'en-dessous'} MA50W, "
            f"variation 4s={pct_change_4w:+.1f}%"
        ),
    }
    logger.info(f"{symbol} → {direction} ({conviction}) | {result['reason']}")
    return result
