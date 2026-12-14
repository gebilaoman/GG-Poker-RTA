from decision.client import ApiError
from decision.context import context_from_result
from decision.fallback import FallbackReason
from decision.provider import PokeraiDecisionProvider
from decision.selector import select
from decision_samples import BLINDS, act, six_max
from infra.config import PokeraiConfig

STRATEGY = [{"action": "raise", "frequency": 0.25, "amount_bb": 9, "sizing_pot": 0.8},
            {"action": "call", "frequency": 0.75},
            {"action": "fold", "frequency": 0}]


class FakeClient:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    def post(self, path, body, timeout_s, retry=False):
        self.calls.append((path, body, timeout_s, retry))
        if self.error:
            raise self.error
        return self.response


def ctx(hero="MP", history=None, **kw):
    return context_from_result(six_max(hero, history or BLINDS + [act("UTG", "raise", 3.0, 97.0, 4.5)], **kw),
                               trace_id="GVvmos_001")


def provider(client):
    return PokeraiDecisionProvider(PokeraiConfig(api_key="gto_test_key", decision_timeout_s=3), client=client)


def test_select_is_reproducible_by_seed():
    picks = {select(STRATEGY, seed=s).action for s in range(200)}
    assert picks == {"raise", "call"}  # 频率 0 的 fold 不会被选中
    a, b = select(STRATEGY, seed=42), select(STRATEGY, seed=42)
    assert (a.action, a.amount_bb, a.seed) == (b.action, b.amount_bb, 42)


def test_select_raise_carries_amount():
    d = select([{"action": "raise", "frequency": 1, "amount_bb": 25, "allin": True}], seed=1)
    assert (d.action, d.amount_bb, d.allin) == ("raise", 25.0, True)
    assert select([{"action": "fold", "frequency": 0}]) is None


def test_preflop_calls_api_once():
    client = FakeClient({"situation": "Raise", "strategy": STRATEGY, "quota": {"used": 1, "limit": 100}})
    d = provider(client).decide(ctx())
    assert d.source == "pokerai"
    assert d.action in ("raise", "call")
    assert d.detail == "Raise 6max"
    path, body, timeout_s, retry = client.calls[0]
    assert (path, timeout_s, retry) == ("/v1/gto/preflop", 3, False)
    assert body["positions"] == {"hero": "MP"}


def test_api_error_falls_back():
    d = provider(FakeClient(error=ApiError(FallbackReason.API_TIMEOUT, detail="3s"))).decide(ctx())
    assert (d.action, d.source, d.fallback_reason) == ("fold", "fallback", "API_TIMEOUT")


def test_validation_failure_does_not_call_api():
    client = FakeClient({"strategy": STRATEGY})
    d = provider(client).decide(ctx(history=BLINDS + [act("UTG", "raise", 3.0, 90.0, 4.5)]))
    assert d.fallback_reason == "LOCAL_VALIDATION_FAILED"
    assert client.calls == []


def test_empty_strategy_and_postflop_fall_back():
    assert provider(FakeClient({"strategy": []})).decide(ctx()).fallback_reason == "EMPTY_STRATEGY"
    client = FakeClient({"strategy": STRATEGY})
    d = provider(client).decide(ctx(street="flop", board=("3H", "3C", "QC")))
    assert d.fallback_reason == "UNSUPPORTED_STREET"
    assert client.calls == []


def test_unexpected_error_falls_back():
    d = provider(FakeClient(error=RuntimeError("boom"))).decide(ctx())
    assert d.fallback_reason == "API_ERROR"
