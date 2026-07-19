"""Verrous de non-régression des correctifs de la revue ultracode (findings confirmés).

Couvre : news fail-safe (#4 fichier vide = illisible, #12 fail-safe indépendant du seuil),
shadow-gate par brique dans write_feeds, et la boucle MESURE→GATE (#5/#9 : plus du code mort —
observe par défaut, shadow si activée)."""
import asyncio
import time

from orderflow.strategy import feeds, runner
from orderflow.strategy.types import Bias, Setup


def _setup(tag: str = "SHADOW démo — non prouvé", zone_id: str = "EURUSDm:H4:OB:demand:1.10:1.09"):
    return Setup(
        symbol="EURUSDm", instrument_class="fx", tf="H4", kind="OB", side="demand",
        direction="long", zone_id=zone_id,
        entry=1.10, sl=1.09, tp=1.11, rr=1.0, atr=0.01, risk_pct=0.75,
        bias_d1="long", bias_h4="long", pd_side="discount", fib_pos=0.3,
        swept=True, confirm_mode="price_action", confirm_score=0.8, tag=tag,
    )


def _poi_block(tmp_path, setups, block_reason="", shadow_tags=None):
    bias = Bias(symbol="EURUSDm", d1="long", h4="long", direction="long")
    expiry = int(time.time() * 1000) + 3_600_000
    feeds.write_feeds(str(tmp_path), "EURUSDm", bias, setups, expiry,
                      block_reason=block_reason, shadow_tags=shadow_tags)
    lines = (tmp_path / "POI_EURUSDm.txt").read_text(encoding="utf-8").strip().splitlines()
    return [dict(p.split("=", 1) for p in ln.split("|")).get("block", "") for ln in lines]


# ---- shadow-gate par brique (write_feeds) ----
def test_write_feeds_shadow_tag_demotes_only_that_brick(tmp_path):
    good, bad = _setup(tag="GOOD", zone_id="Z:1"), _setup(tag="BAD", zone_id="Z:2")
    blocks = _poi_block(tmp_path, [good, bad], shadow_tags={"BAD"})
    assert blocks == ["", "SHADOW_GATE"]                    # seule la brique mesurée perdante est mise en shadow


def test_write_feeds_symbol_block_wins_over_shadow(tmp_path):
    blocks = _poi_block(tmp_path, [_setup(tag="BAD", zone_id="Z:1")],
                        block_reason="BLOCK_NEWS", shadow_tags={"BAD"})
    assert blocks == ["BLOCK_NEWS"]                          # un blocage compte prime sur le shadow gate


def test_write_feeds_no_shadow_by_default(tmp_path):
    assert _poi_block(tmp_path, [_setup(tag="X", zone_id="Z:1")]) == [""]   # observation : aucun effet


# ---- news fail-safe (#4, #12) ----
def test_news_empty_feed_is_stale_not_safe(tmp_path, monkeypatch):
    from orderflow.config import settings
    monkeypatch.setattr(settings, "strategy_news_require_feed", True, raising=False)
    (tmp_path / "AI_NEWS.txt").write_text("   \n", encoding="utf-8")     # présent mais VIDE
    assert runner._block_reason(str(tmp_path)) == "BLOCK_NEWS_STALE"      # #4 : vide != "safe"


def test_news_failsafe_independent_of_kill_threshold(tmp_path, monkeypatch):
    from orderflow.config import settings
    monkeypatch.setattr(settings, "strategy_news_kill_below", 0.0, raising=False)   # seuil DÉSACTIVÉ
    monkeypatch.setattr(settings, "strategy_news_require_feed", True, raising=False)
    # feed absent + seuil off : le fail-safe doit QUAND MÊME bloquer (#12), pas s'effacer en silence
    assert runner._block_reason(str(tmp_path)) == "BLOCK_NEWS_STALE"


def test_news_valid_feed_not_blocked(tmp_path, monkeypatch):
    from orderflow.config import settings
    monkeypatch.setattr(settings, "strategy_news_kill_below", 0.65, raising=False)
    monkeypatch.setattr(settings, "strategy_news_require_feed", False, raising=False)
    (tmp_path / "AI_NEWS.txt").write_text("1.0", encoding="utf-8")        # feed sain, pas de news
    assert runner._block_reason(str(tmp_path)) == ""                      # rien à bloquer


# ---- boucle MESURE→GATE (#5/#9 : n'est plus du code mort) ----
class _FakeStorage:
    def __init__(self, by_tag):
        self._by_tag = by_tag

    async def resolved_outcomes_by_tag(self, days):
        return self._by_tag


def _run_gate(by_tag, enabled, monkeypatch):
    from orderflow.config import settings
    monkeypatch.setattr(settings, "strategy_gate_enabled", enabled, raising=False)
    monkeypatch.setattr(settings, "strategy_gate_min_n", 3, raising=False)
    runner._gate_shadow_tags.clear()
    runner._gate_logged_reasons.clear()
    asyncio.run(runner._refresh_gate(_FakeStorage(by_tag)))
    return set(runner._gate_shadow_tags)


def test_gate_observe_mode_never_shadows(monkeypatch):
    by_tag = {"LOSER": [-1.0, -1.0, -1.0, -1.0], "WINNER": [1.0, 1.0, 1.0, 1.0]}
    assert _run_gate(by_tag, enabled=False, monkeypatch=monkeypatch) == set()   # observe = journalise, n'agit pas


def test_gate_enabled_shadows_measured_loser(monkeypatch):
    by_tag = {"LOSER": [-1.0, -1.0, -1.0, -1.0], "WINNER": [1.0, 1.0, 1.0, 1.0]}
    assert _run_gate(by_tag, enabled=True, monkeypatch=monkeypatch) == {"LOSER"}  # la mesure gouverne


def test_gate_insufficient_sample_keeps_measuring(monkeypatch):
    by_tag = {"THIN": [-1.0, -1.0]}                                 # n=2 < min_n=3 → aucun retrait a priori
    assert _run_gate(by_tag, enabled=True, monkeypatch=monkeypatch) == set()
