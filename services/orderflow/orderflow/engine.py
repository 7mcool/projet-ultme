"""Moteur Order Flow par symbole : etat roulant en memoire, agregation en bougies, score de pression.

Decouple de l'I/O : on lui pousse des NormalizedTrade / NormalizedOrderBook, il expose un snapshot.
"""
from __future__ import annotations

import time
from collections import deque

from . import indicators as ind
from .config import settings
from .normalize import AggressorSide, NormalizedOrderBook, NormalizedTrade


class SymbolEngine:
    def __init__(self, exchange: str, symbol: str, candle_seconds: int | None = None):
        self.exchange = exchange
        self.symbol = symbol
        self.candle_seconds = candle_seconds or settings.crypto_candle_seconds
        self.cvd = 0.0
        self.cur = None                                  # bougie en cours
        self.recent_trades: deque = deque(maxlen=8000)   # percentile / VP / vitesse
        self.candles: deque = deque(maxlen=600)          # bougies cloturees (avec delta + cvd)
        self.big_trades: deque = deque(maxlen=300)
        self.last_book: NormalizedOrderBook | None = None
        self._tps_hist: deque = deque(maxlen=120)

    # ------- ingestion -------
    def on_trade(self, t: NormalizedTrade) -> None:
        self.recent_trades.append(t)
        bucket = (t.timestamp // 1000) // self.candle_seconds * self.candle_seconds
        if self.cur is None or self.cur["bucket"] != bucket:
            if self.cur is not None:
                self._close_candle()
            self.cur = {"bucket": bucket, "trades": [], "o": t.price, "h": t.price, "l": t.price, "c": t.price, "vol": 0.0}
        c = self.cur
        c["trades"].append(t)
        c["c"] = t.price
        c["h"] = max(c["h"], t.price)
        c["l"] = min(c["l"], t.price)
        c["vol"] += t.quantity
        if t.aggressor_side == AggressorSide.BUY:
            self.cvd += t.quote_volume
        elif t.aggressor_side == AggressorSide.SELL:
            self.cvd -= t.quote_volume
        thr = ind.big_trade_threshold(list(self.recent_trades), settings.crypto_big_trade_pctl, settings.crypto_big_trade_quote)
        if t.quote_volume >= thr and t.aggressor_side != AggressorSide.UNKNOWN:
            # .value ('buy'/'sell') et PAS str(enum) : AggressorSide est (str, Enum), donc str() donnerait
            # 'AggressorSide.BUY' → _bigtrade_norm (== 'buy'/'sell') échouait TOUJOURS (composante bigtrade morte,
            # score crypto dilué ~20 %) + labels faux vers Telegram/EA. Corrigé.
            self.big_trades.append({"ts": t.timestamp, "price": t.price, "quote": round(t.quote_volume, 2), "side": t.aggressor_side.value})

    def _close_candle(self) -> None:
        c = self.cur
        d = ind.trade_delta(c["trades"])
        self.candles.append({
            "ts": c["bucket"] * 1000, "open": c["o"], "high": c["h"], "low": c["l"], "close": c["c"],
            "volume": c["vol"], "delta": d["delta"], "buy": d["buy"], "sell": d["sell"], "cvd": self.cvd,
        })

    def on_book(self, ob: NormalizedOrderBook) -> None:
        self.last_book = ob

    # ------- metriques -------
    def trades_per_second(self) -> float:
        if not self.recent_trades:
            return 0.0
        # Ancré sur l'HORLOGE, pas sur le dernier trade reçu (corrigé 21/07) : ancré sur le dernier
        # trade, le tps restait figé à sa dernière valeur d'activité quand le flux s'arrêtait
        # (marché calme, WS coupé) — la composante speed du score mentait indéfiniment.
        ref = int(time.time() * 1000)
        w = settings.crypto_speed_window_s * 1000
        n = sum(1 for t in self.recent_trades if ref - t.timestamp <= w)
        return round(n / max(1, settings.crypto_speed_window_s), 2)

    def _cvd_norm(self) -> float:
        cs = list(self.candles)[-10:]
        if len(cs) < 2:
            return 0.0
        diff = self.cvd - cs[0]["cvd"]
        scale = sum(abs(x["delta"]) for x in cs) + 1e-9
        return ind.clamp(diff / scale)

    def _speed_norm(self, delta_sign: float) -> float:
        tps = self.trades_per_second()
        self._tps_hist.append(tps)
        avg = (sum(self._tps_hist) / len(self._tps_hist)) if self._tps_hist else 0.0
        intensity = ind.clamp((tps - avg) / (avg + 1e-9), 0.0, 1.0)
        return delta_sign * intensity

    def _bigtrade_norm(self) -> float:
        bs = list(self.big_trades)[-30:]
        buy = sum(x["quote"] for x in bs if x["side"] == "buy")
        sell = sum(x["quote"] for x in bs if x["side"] == "sell")
        tot = buy + sell
        return ((buy - sell) / tot) if tot > 0 else 0.0

    def snapshot(self) -> dict:
        cur_trades = self.cur["trades"] if self.cur else []
        d = ind.trade_delta(cur_trades)
        obi = ind.ob_imbalance(self.last_book.bids, self.last_book.asks, settings.crypto_ob_imbalance_levels) if self.last_book else 0.0
        delta_sign = 1.0 if d["delta"] > 0 else (-1.0 if d["delta"] < 0 else 0.0)
        comps = {
            "delta": d["delta_norm"],
            "cvd": self._cvd_norm(),
            "ob": obi,
            "speed": self._speed_norm(delta_sign),
            "bigtrade": self._bigtrade_norm(),
        }
        score = ind.pressure_score(comps, settings.weights)
        price = self.cur["c"] if self.cur else (self.recent_trades[-1].price if self.recent_trades else None)
        snap = {
            "exchange": self.exchange,
            "symbol": self.symbol,
            "price": price,
            "buy_volume": round(d["buy"], 2),
            "sell_volume": round(d["sell"], 2),
            "delta": round(d["delta"], 2),
            "cvd": round(self.cvd, 2),
            "ob_imbalance": round(obi, 4),
            "trades_per_second": self.trades_per_second(),
            # data_ts = fraîcheur RÉELLE des données Binance (dernier trade/carnet reçu), pas
            # l'heure d'écriture : c'est lui qui doit alimenter crypto_of_state.ts pour que le
            # garde-fou strategy_of_max_age_seconds mesure l'âge des DONNÉES, pas de la boucle.
            "data_ts": max([t for t in (
                self.recent_trades[-1].timestamp if self.recent_trades else None,
                getattr(self.last_book, "timestamp", None)) if t is not None], default=None),
            "buy_pct": round(d["buy_pct"], 1),
            "components": {k: round(v, 4) for k, v in comps.items()},
            "score": score,
            "label": ind.score_label(score),
            "big_trades": list(self.big_trades)[-5:],
        }
        if settings.crypto_advanced_of and price:
            snap.update(self._advanced_of(price))
        return snap

    def _advanced_of(self, price: float) -> dict:
        """Capacités dormantes activées : volume profile (POC/VAL/VAH) + absorption (stacked imbalances)."""
        trades = list(self.recent_trades)
        bin_size = settings.crypto_of_bin_size or max(price * 0.0005, 1e-6)
        vp = ind.volume_profile(trades, bin_size)
        fp = ind.footprint(trades, bin_size)
        stacks = ind.stacked_imbalances(fp, settings.crypto_absorption_ratio, settings.crypto_absorption_min_vol)
        return {
            "poc": vp.get("poc"), "vah": vp.get("vah"), "val": vp.get("val"),
            "vwap": ind.vwap(trades),   # VWAP câblé (n'était pas exposé) : repère de valeur intra-journalier
            "absorption_buy": sum(1 for s in stacks if s["side"] == "buy"),
            "absorption_sell": sum(1 for s in stacks if s["side"] == "sell"),
        }
