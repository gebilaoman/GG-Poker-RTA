"""turn / river：持久翻后缓存的导航。缓存树和 token 都是模拟的。"""

import pytest

from decision.client import ApiError
from decision.context import context_from_result
from decision.fallback import FallbackReason
from decision.postflop_cache import COVERAGE_PATH, QUERY_PATH
from decision.provider import PokeraiDecisionProvider
from decision_samples import six_max
from infra.config import PokeraiConfig
from test_decision_postflop import SRP_PRE, flop_act

COVERAGE = {"items": [{"preflop_pack": "6max_RC_40bb", "board": "3c3dQc", "pot_type": "SRP",
                       "positions": {"raiser": "UTG", "caller": "BTN", "hero": "UTG"}}], "next_cursor": None}


def child(action, node, **kw):
    return {"action": action, "node": node, "cached": True, "token": f"tok:{node}", **kw}


# flop 根（UTG 先行动）→ 过牌 → BTN 过牌（chance）→ 2d → UTG 下注 → BTN（hero）
NODES = {
    "root": {"node": "root", "node_type": "action", "is_hero": False, "children": [
        child("check", "root/CHECK"), child("bet", "root/BET 2", amount_bb=2, sizing_pot=0.27)]},
    "root/CHECK": {"node": "root/CHECK", "node_type": "action", "is_hero": True, "children": [
        child("check", "root/CHECK/CHECK"), child("bet", "root/CHECK/BET 4", amount_bb=4, sizing_pot=0.53)]},
    "root/CHECK/CHECK/2d": {"node": "root/CHECK/CHECK/2d", "node_type": "action", "is_hero": False, "children": [
        child("check", "T/CHECK"), child("bet", "T/BET 2.5", amount_bb=2.5, sizing_pot=0.33),
        child("bet", "T/BET 5.6", amount_bb=5.6, sizing_pot=0.75), child("bet", "T/BET 97", amount_bb=97,
                                                                       sizing_pot=13, allin=True)]},
    "T/BET 5.6": {"node": "T/BET 5.6", "node_type": "action", "is_hero": True, "strategy": [
        {"action": "fold", "frequency": 0}, {"action": "call", "frequency": 0},
        {"action": "raise", "amount_bb": 16, "sizing_pot": 0.5, "frequency": 1}]},
    "T/CHECK": {"node": "T/CHECK", "node_type": "action", "is_hero": True, "strategy": [
        {"action": "check", "frequency": 1}]},
}


class CacheClient:
    def __init__(self, covered=True, root_error=None):
        self.covered = covered
        self.root_error = root_error
        self.calls = []

    def get(self, path, params, timeout_s, retry=True):
        self.calls.append(("GET", path, params))
        return COVERAGE if self.covered else {"items": [], "next_cursor": None}

    def post(self, path, body, timeout_s, retry=False):
        assert path == QUERY_PATH
        self.calls.append(("POST", "root" if "board" in body else body["node"], body, retry))
        if "board" in body:
            if self.root_error:
                raise self.root_error
            return NODES["root"]
        name = body["node"][len("tok:"):]
        if "turn_card" in body:
            name = f"{name}/{body['turn_card']}"
        return NODES[name]


def turn_ctx(turn_actions, hero="BTN"):
    history = SRP_PRE + [dict(flop_act("UTG", "check", 0)), dict(flop_act("BTN", "check", 0))] + [
        dict(a, street="turn") for a in turn_actions]
    r = six_max(hero, history, board=("QC", "3H", "3C", "2D"), street="turn", hands=("9s", "9d"))
    return context_from_result(r, trace_id="GVvmos_001")


def make(client):
    return PokeraiDecisionProvider(PokeraiConfig(api_key="gto_test_key"), client=client)


def test_turn_walks_flop_then_turn_card_then_turn_actions():
    client = CacheClient()
    d = make(client).decide(turn_ctx([flop_act("UTG", "raise", 5.0)]))  # 5 / 7.5 = 0.67 → 最接近 0.75
    assert (d.source, d.action, d.detail) == ("pokerai", "raise", "SRP T/BET 5.6")
    # 加注 0.5：跟注后底池 7.5 + 5 + 5 = 17.5 → 加注到 5 + 8.75
    assert d.amount_bb == pytest.approx(13.75)
    posts = [(c[1], c[3]) for c in client.calls if c[0] == "POST"]
    assert posts == [("root", False), ("tok:root/CHECK", True), ("tok:root/CHECK/CHECK", False),
                     ("tok:T/BET 5.6", True)]
    card = next(c[2] for c in client.calls if c[0] == "POST" and c[1] == "tok:root/CHECK/CHECK")
    assert card == {"node": "tok:root/CHECK/CHECK", "turn_card": "2d", "hole_cards": "9s9d"}


def test_paid_requests_are_not_repeated_in_same_hand():
    client = CacheClient()
    p = make(client)
    p.decide(turn_ctx([flop_act("UTG", "check", 0)]))
    p.decide(turn_ctx([flop_act("UTG", "check", 0)]))
    roots = [c for c in client.calls if c[0] == "POST" and c[1] == "root"]
    cards = [c for c in client.calls if c[0] == "POST" and "turn_card" in c[2]]
    assert len(roots) == 1 and len(cards) == 1
    assert len([c for c in client.calls if c[0] == "GET"]) == 1


def test_not_covered_does_not_pay():
    client = CacheClient(covered=False)
    d = make(client).decide(turn_ctx([flop_act("UTG", "check", 0)]))
    assert d.fallback_reason == "CACHE_MISS"
    assert all(c[0] == "GET" for c in client.calls)


def test_root_miss_is_cached():
    client = CacheClient(root_error=ApiError(FallbackReason.CACHE_MISS, 404, "not_cached"))
    p = make(client)
    assert p.decide(turn_ctx([flop_act("UTG", "check", 0)])).fallback_reason == "CACHE_MISS"
    assert p.decide(turn_ctx([flop_act("UTG", "check", 0)])).fallback_reason == "CACHE_MISS"
    assert len([c for c in client.calls if c[0] == "POST"]) == 1


def test_allin_action_matches_allin_child():
    from decision.postflop_cache import match_child

    ctx = turn_ctx([dict(flop_act("UTG", "all_in", 97.0), original="legal allin")])
    children = NODES["root/CHECK/CHECK/2d"]["children"]
    a = ctx.street_actions()[0]
    assert match_child(children, ctx, "turn", 0, a)["node"] == "T/BET 97"


def test_paid_timeout_is_not_repeated():
    client = CacheClient(root_error=ApiError(FallbackReason.API_TIMEOUT, None, "12s"))
    p = make(client)
    assert p.decide(turn_ctx([flop_act("UTG", "check", 0)])).fallback_reason == "API_TIMEOUT"
    assert p.decide(turn_ctx([flop_act("UTG", "check", 0)])).fallback_reason == "API_TIMEOUT"
    assert len([c for c in client.calls if c[0] == "POST"]) == 1
