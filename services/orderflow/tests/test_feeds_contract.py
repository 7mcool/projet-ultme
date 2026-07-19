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
