from orderflow.engine import SymbolEngine
from orderflow.normalize import AggressorSide, NormalizedTrade


def mk(price, qty, side, ts):
    return NormalizedTrade("binance", "BTCUSDT", ts, price, qty, price * qty, side)


def test_cvd_delta_and_score_sign():
    e = SymbolEngine("binance", "BTCUSDT", candle_seconds=60)
    base = 1_700_000_000_000
    seq = [(100, 1, AggressorSide.BUY), (100, 1, AggressorSide.BUY), (101, 1, AggressorSide.BUY), (100, 0.5, AggressorSide.SELL)]
    for i, (p, q, s) in enumerate(seq):
        e.on_trade(mk(p, q, s, base + i * 1000))
    snap = e.snapshot()
    assert snap["cvd"] > 0
    assert snap["delta"] > 0
    assert snap["symbol"] == "BTCUSDT"
    assert -100 <= snap["score"] <= 100


def test_bigtrade_side_labeled_and_scored():
    """Régression (bug enum) : les gros trades doivent être étiquetés 'buy'/'sell' — PAS 'AggressorSide.BUY'.
    Sinon _bigtrade_norm (== 'buy'/'sell') renvoie toujours 0 → composante bigtrade morte + score dilué ~20 %,
    et le feed big_trades vers Telegram/EA est mal étiqueté."""
    e = SymbolEngine("binance", "BTCUSDT", candle_seconds=60)
    base = 1_700_000_000_000
    for i in range(5):
        e.on_trade(mk(100.0, 2000.0, AggressorSide.BUY, base + i * 1000))   # quote=200_000 > plancher 100_000
    assert e.big_trades, "aucun gros trade capturé (seuil ?)"
    assert all(bt["side"] == "buy" for bt in e.big_trades)                  # 'buy', pas 'AggressorSide.BUY'
    assert e._bigtrade_norm() > 0.0                                         # composante ACTIVE (valait 0.0 avec le bug)
    assert all(bt["side"] in ("buy", "sell") for bt in e.snapshot()["big_trades"])  # payload propre en aval


def test_candle_rollover():
    e = SymbolEngine("binance", "BTCUSDT", candle_seconds=60)
    base = 1_700_000_000_000
    e.on_trade(mk(100, 1, AggressorSide.BUY, base))
    e.on_trade(mk(101, 1, AggressorSide.BUY, base + 61_000))  # nouvelle bougie -> cloture la 1re
    assert len(e.candles) == 1
    assert e.candles[0]["close"] == 100


def test_tps_retombe_a_zero_quand_le_flux_s_arrete():
    """Corrigé 21/07 : ancré sur le DERNIER trade, le tps restait figé à sa valeur d'activité
    quand le flux s'arrêtait (WS coupé) — la composante speed du score mentait indéfiniment."""
    e = SymbolEngine("binance", "BTCUSDT", candle_seconds=60)
    vieux = 1_600_000_000_000                       # très loin dans le passé vs l'horloge
    for i in range(50):
        e.on_trade(mk(100, 1, AggressorSide.BUY, vieux + i * 100))
    assert e.trades_per_second() == 0.0             # plus rien dans la fenêtre ancrée sur MAINTENANT


def test_snapshot_expose_la_fraicheur_reelle_des_donnees():
    """data_ts = ts du dernier événement Binance reçu — c'est lui qui alimente crypto_of_state.ts
    pour que strategy_of_max_age_seconds mesure l'âge des DONNÉES, pas de la boucle d'écriture."""
    e = SymbolEngine("binance", "BTCUSDT", candle_seconds=60)
    assert e.snapshot()["data_ts"] is None          # aucune donnée = aucune fraîcheur à annoncer
    e.on_trade(mk(100, 1, AggressorSide.BUY, 1_700_000_000_123))
    assert e.snapshot()["data_ts"] == 1_700_000_000_123
