import asyncio
import json

from orderflow.config import settings
from orderflow.storage import Storage
from orderflow.strategy import ai
from orderflow.strategy.types import Setup


def _setup(**meta_overrides):
    meta = {
        "source_status": {
            "tc": {"status": "OK"},
            "tc_detail": {"status": "OK"},
            "tv": {"status": "OK"},
            "macro_risk": {"status": "OK"},
            "ai_risk": {"status": "OK"},
            "news": {"status": "OK"},
            "dxy": {"status": "OK"},
        },
        "news": {"source_status": {"status": "OK"}},
        "bar_health": {
            "D1": {"status": "OK"}, "H4": {"status": "OK"},
            "M15": {"status": "OK"},
        },
        "of_status": "NOT_APPLICABLE",
        "synergy_veto_observed": False,
        "guard_reason": "",
    }
    meta.update(meta_overrides)
    return Setup(
        symbol="EURUSDm", instrument_class="forex", tf="H4", kind="OB",
        side="demand", direction="long", zone_id="Z", entry=1.1, sl=1.09,
        tp=1.11, rr=1.0, atr=0.01, risk_pct=1.0, bias_d1="long",
        bias_h4="long", pd_side="discount", fib_pos=0.25, swept=True,
        confirm_mode="price_action", confirm_score=0.8, meta=meta,
    )


def _raw(**overrides):
    value = {
        "verdict": "ALIGNED",
        "confidence": 0.8,
        "score_10": 8,
        "proposed_risk_multiplier": 1.4,
        "recommended_action": "KEEP",
        "market_regime": "TREND",
        "thesis": "Contexte cohérent",
        "confirms": ["D1 et H4 alignés"],
        "invalidates": ["cassure du stop"],
        "risks": ["news"],
        "monitor_next": ["tenir le pivot"],
        "history_assessment": "10 cas comparables, lecture encore prudente",
        "opposite_case": "la zone peut casser",
        "rationale": "sources alignées",
        "data_quality": "COMPLETE",
    }
    value.update(overrides)
    return value


def test_amplification_is_only_a_shadow_proposal_when_every_source_is_fresh():
    result = ai.normalize_analysis(_raw(), _setup())
    assert result["proposed_risk_multiplier"] == 1.4
    assert result["amplification_eligible"] is True
    assert result["recommended_action"] == "KEEP"
    assert result["market_regime"] == "TREND"


def test_stale_or_contradictory_source_caps_ai_proposal_at_one():
    stale_setup = _setup(source_status={"tc": {"status": "STALE"}})
    stale = ai.normalize_analysis(_raw(), stale_setup)
    assert stale["proposed_risk_multiplier"] == 1.0
    assert stale["amplification_eligible"] is False

    contradicted = ai.normalize_analysis(
        _raw(verdict="CONTRADICTED", proposed_risk_multiplier=1.5), _setup())
    assert contradicted["proposed_risk_multiplier"] == 1.0


def test_ai_text_is_escaped_before_telegram():
    result = ai.normalize_analysis(_raw(thesis="<script>alert(1)</script>"), _setup())
    message = ai.format_analysis(_setup(), result)
    assert "<script>" not in message
    assert "&lt;script&gt;" in message
    assert "aucun effet sur un ordre" in message
    assert "HISTORIQUE" in message and "ARGUMENT CONTRAIRE" in message


def test_ai_context_contains_measured_history_and_account_state():
    setup = _setup(
        historical_evidence={"window_days": 90, "scopes": [{"scope": "exact", "n": 12}]},
        account_snapshot={"equity": "9774.82", "zday_committed": "2.64"},
        gate_enabled=False,
        gate_note="famille retrogradee, mesure continue",
    )
    payload = json.loads(ai._rich_context(setup))
    assert payload["measured_history"]["scopes"][0]["n"] == 12
    assert payload["account_state"]["zday_committed"] == "2.64"
    assert payload["safety"]["gate_enabled"] is False


class _Response:
    def raise_for_status(self):
        return None

    def json(self):
        return {"choices": [{"message": {"content": json.dumps(_raw())}}]}


class _Client:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def post(self, *args, **kwargs):
        return _Response()


def test_deepseek_response_is_parsed_as_structured_shadow_data(monkeypatch):
    monkeypatch.setattr(settings, "deepseek_api_key", "test")
    monkeypatch.setattr(ai.httpx, "AsyncClient", _Client)
    result = asyncio.run(ai.analyze(_setup()))
    assert result["status"] == "OK"
    assert result["verdict"] == "ALIGNED"
    assert result["model"] == settings.deepseek_model


class _EvidenceConnection:
    def __init__(self):
        self.calls = []

    async def fetch(self, query, *args):
        self.calls.append((query, args))
        if "WITH resolved AS" in query:
            return [{"scope": "exact", "n": 12, "wins": 7,
                     "avg_r": 0.2, "sum_r": 2.4, "pf": 1.4}]
        return [{"verdict": "ALIGNED", "n": 8, "wins": 5,
                 "avg_r": 0.3, "pf": 1.6}]


class _Acquire:
    def __init__(self, con):
        self.con = con

    async def __aenter__(self):
        return self.con

    async def __aexit__(self, *args):
        return False


class _EvidencePool:
    def __init__(self):
        self.con = _EvidenceConnection()

    def acquire(self):
        return _Acquire(self.con)


def test_ai_evidence_keeps_exact_pair_and_family_populations_separate():
    storage = Storage()
    storage.pool = _EvidencePool()
    result = asyncio.run(storage.ai_evidence("EURUSDm", "OB", "H4", "long", days=90))
    assert result["scopes"][0]["scope"] == "exact"
    assert result["scopes"][0]["n"] == 12
    assert result["ai_calibration"][0]["verdict"] == "ALIGNED"
    assert storage.pool.con.calls[0][1] == ("EURUSDm", "OB", "H4", "long", 90)
