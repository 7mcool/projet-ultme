import time

from orderflow.strategy import feeds
from orderflow.strategy.types import Bias, Setup


def _setup():
    return Setup(
        symbol="EURUSDm", instrument_class="fx", tf="H4", kind="OB", side="demand",
        direction="long", zone_id="EURUSDm:H4:OB:demand:1.10:1.09",
        entry=1.10, sl=1.09, tp=1.11, rr=1.0, atr=0.01, risk_pct=0.75,
        bias_d1="long", bias_h4="long", pd_side="discount", fib_pos=0.3,
        swept=True, confirm_mode="price_action", confirm_score=0.8,
    )


def test_poi_feed_carries_generation_expiry_and_risk(tmp_path):
    expiry = int(time.time() * 1000) + 3_600_000
    bias = Bias(symbol="EURUSDm", d1="long", h4="long", direction="long")
    feeds.write_feeds(str(tmp_path), "EURUSDm", bias, [_setup()], expiry)
    line = (tmp_path / "POI_EURUSDm.txt").read_text(encoding="utf-8")
    fields = dict(part.split("=", 1) for part in line.strip().split("|"))
    assert fields["risk_pct"] == "0.75"
    assert 0 < int(fields["generated"]) < int(fields["expiry"])
    assert int(fields["expiry"]) == expiry
    assert not (tmp_path / "POI_EURUSDm.txt.tmp").exists()


def test_write_feeds_skips_rewrite_when_useful_content_unchanged(tmp_path):
    """Anti-churn 19/07 : les champs volatils (generated/score) ne doivent PAS provoquer de
    réécriture du POI — seule une vraie dérive du plan (entry/sl/tp/armed/block) réécrit."""
    from orderflow.strategy import feeds
    from orderflow.strategy.types import Bias, Setup

    feeds._last_poi_sig.clear()
    feeds._last_poi_write.clear()
    bias = Bias(symbol="BTCUSDm", d1="long", h4="long", direction="long")

    def make(entry: float, score: float) -> Setup:
        return Setup(symbol="BTCUSDm", instrument_class="crypto", tf="H4", kind="FVG",
                     side="demand", direction="long", zone_id="Z1", entry=entry, sl=90.0,
                     tp=110.0, rr=1.0, atr=1.0, risk_pct=1.0, bias_d1="long", bias_h4="long",
                     pd_side="discount", fib_pos=0.3, swept=False, confirm_mode="order_flow",
                     confirm_score=score, meta={"expiry_ms": 1784764837824})

    poi = tmp_path / "POI_BTCUSDm.txt"
    feeds.write_feeds(str(tmp_path), "BTCUSDm", bias, [make(100.0, 0.10)], 1784764837824)
    assert poi.exists()
    # sentinelle : si write_feeds réécrit, elle disparaît
    poi.write_text("SENTINELLE", encoding="utf-8")

    # même plan, seul le score OF (volatil) change → PAS de réécriture
    feeds.write_feeds(str(tmp_path), "BTCUSDm", bias, [make(100.0, 0.35)], 1784764837824)
    assert poi.read_text(encoding="utf-8") == "SENTINELLE"

    # l'entrée dérive (vrai changement du plan) → réécriture
    feeds.write_feeds(str(tmp_path), "BTCUSDm", bias, [make(100.5, 0.35)], 1784764837824)
    txt = poi.read_text(encoding="utf-8")
    assert "entry=100.5" in txt and "SENTINELLE" not in txt
