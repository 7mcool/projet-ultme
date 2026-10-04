"""Tests hors-ligne, déterministes. Le plus important : sur une marche aléatoire, l'IA ne doit trouver
AUCUN edge — sinon c'est qu'elle voit le futur (fuite) ou que le juge la flatte."""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai_trader import engine  # noqa: E402
from ai_trader.config import TF_MS, WARMUP  # noqa: E402
from ai_trader.data import Bar, parse_binance, parse_yahoo  # noqa: E402
from ai_trader.features import N_FEATURES, Series  # noqa: E402
from ai_trader.learners import OnlineLogit, Track, expected_r, label  # noqa: E402
from ai_trader.paper import Account, barrier_exit, r_multiple  # noqa: E402

T0 = 1_700_000_000_000 // TF_MS * TF_MS


def walk(n, seed, drift=0.0, start=100.0, vol=0.004):
    rng = random.Random(seed)
    out, c = [], start
    for i in range(n):
        o = c
        c = o * (1 + drift + rng.gauss(0, vol))
        h = max(o, c) * (1 + abs(rng.gauss(0, vol / 2)))
        lo = min(o, c) * (1 - abs(rng.gauss(0, vol / 2)))
        out.append(Bar(T0 + i * TF_MS, o, h, lo, c, rng.uniform(50, 150)))
    return out


def test_parse_binance_drops_unclosed():
    now = T0 + 2 * TF_MS + 5
    k = [[T0, "1", "2", "0.5", "1.5", "10"], [T0 + TF_MS, "1.5", "2", "1", "1.8", "5"],
         [T0 + 2 * TF_MS, "1.8", "1.9", "1.7", "1.75", "1"]]
    bars = parse_binance(k, now)
    assert [b.ts for b in bars] == [T0, T0 + TF_MS]


def test_parse_yahoo_skips_none_unaligned_and_unclosed():
    s = T0 // 1000
    payload = {"chart": {"result": [{"timestamp": [s, s + 3600, s + 7200, s + 7300],
                                     "indicators": {"quote": [{"open": [1, None, 1.1, 1.1], "high": [1.2, None, 1.2, 1.2],
                                                               "low": [0.9, None, 1.0, 1.0], "close": [1.1, None, 1.1, 1.1],
                                                               "volume": [0, 0, 0, 0]}]}}]}}
    bars = parse_yahoo(payload, T0 + 3 * TF_MS)
    assert [b.ts for b in bars] == [T0, T0 + 2 * TF_MS]


def test_features_are_causal():
    bars = walk(700, 1)
    full = Series("BTCUSD", bars)
    for i in (260, 401, 555, 699):
        assert Series("BTCUSD", bars[:i + 1]).features(i) == full.features(i)
    assert len(full.features(300)) == N_FEATURES


def test_barrier_rules_are_conservative():
    b = Bar(T0, 100, 103, 97, 100)
    assert barrier_exit(1, 98, 102, b, 1, 24) == (98, "SL")              # SL et TP même bougie → SL
    assert barrier_exit(-1, 102, 98, b, 1, 24) == (102, "SL")
    assert barrier_exit(1, 101, 105, Bar(T0, 100, 100.5, 99, 100), 1, 24) == (100, "SL_GAP")
    assert barrier_exit(1, 95, 105, Bar(T0, 100, 101, 99, 100.5), 24, 24) == (100.5, "TIME")
    assert r_multiple(1, 100, 98, 102) == 1.0 and r_multiple(-1, 100, 102, 104) == -2.0


def test_logit_learns_and_roundtrips():
    rng = random.Random(0)
    m = OnlineLogit(3, 0.1, 0.0)
    for _ in range(3000):
        x = [rng.uniform(-1, 1), rng.uniform(-1, 1), 0.0]
        m.update(x, 1.0 if x[0] > 0 else 0.0)
    assert m.proba([0.8, 0, 0]) > 0.8 and m.proba([-0.8, 0, 0]) < 0.2
    assert OnlineLogit.from_dict(json.loads(json.dumps(m.to_dict()))).proba([0.5, 0, 0]) == \
        OnlineLogit.from_dict(m.to_dict()).proba([0.5, 0, 0])
    assert abs(expected_r(label(0.3, 2.0), 2.0) - 0.3) < 1e-12


def test_guards_block_after_daily_loss_and_can_be_disabled():
    a = Account()
    a.roll(T0)
    a.book(-5.0, 50.0)                                                      # −250 $ = −2.5 %
    assert a.blocked(0, guards=True) == "BLOCK_DAILY_LOSS"
    assert a.blocked(0, guards=False) == ""


def test_no_fake_edge_on_random_walk():
    bars = {"BTCUSD": walk(1600, 11), "ETHUSD": walk(1600, 12), "EURUSD": walk(1600, 13, vol=0.001)}
    st = engine.new_state(T0)
    engine.run(st, bars, T0 + 2000 * TF_MS)
    for name, d in st["shadow"].items():
        t = Track.from_dict(d["all"])
        if t.n >= 200:
            assert t.mean < 0.05, (name, t.mean)                           # pas d'edge net sur du hasard
        hit = st["skill"][name]["L"]
        assert abs(hit["sign_ok"] / max(hit["sign_n"], 1) - 0.5) < 0.05


def test_learns_a_real_persistent_drift():
    bars = {"BTCUSD": walk(1600, 21, drift=0.0015), "ETHUSD": walk(1600, 22, drift=0.0015)}
    st = engine.new_state(T0)
    engine.run(st, bars, T0 + 2000 * TF_MS)
    t = Track.from_dict(st["shadow"]["charte_1R"]["all"])
    assert t.n > 100 and t.mean > 0.2


def test_idempotent_and_incremental():
    bars = {"BTCUSD": walk(600, 5)}
    st = engine.new_state(T0)
    engine.run(st, {"BTCUSD": bars["BTCUSD"][:500]}, T0 + 600 * TF_MS)
    assert st["runs"][-1]["events"] == 500 - WARMUP
    engine.run(st, {"BTCUSD": bars["BTCUSD"][:500]}, T0 + 600 * TF_MS)
    assert st["runs"][-1]["events"] == 0
    engine.run(st, bars, T0 + 700 * TF_MS)
    assert st["runs"][-1]["events"] == 100
    json.dumps(st)                                                          # état sérialisable
