import pytest

from decision.context import context_from_result
from decision.fallback import FallbackReason
from decision.hand_cache import HandCache
from decision.postflop import classify_spot, flop_tree_request, node_path, real_amount, street_start_pot
from decision.provider import PokeraiDecisionProvider
from decision.translator import TranslateError
from decision_samples import BLINDS, act, six_max
from infra.config import PokeraiConfig

FOLDS = lambda *ps: [act(p, "fold", 0, 100, None) for p in ps]  # noqa: E731

# UTG 开局到 3，BTN 跟注，盲注弃牌：底池 7.5
SRP_PRE = BLINDS + [act("UTG", "raise", 3.0, 97.0, 4.5)] + FOLDS("MP", "CO") + [
    act("BTN", "call", 3.0, 97.0, 7.5)] + FOLDS("SB", "BB")
BOARD = ("QC", "3H", "3C")

# 和真实 SRP 树相同的节点名（token 是假的）
NODES = [{"node": n, "is_hero": h, "token": f"tok:{n}"} for n, h in [
    ("root", False), ("root/CHECK", True), ("root/BET_2", True), ("root/BET_4", True), ("root/BET_8", True),
    ("root/BET_97", True), ("root/CHECK/BET_2", False), ("root/CHECK/BET_4", False),
    ("root/BET_2/RAISE_8", False), ("root/BET_4/RAISE_12", False),
    ("root/CHECK/BET_2/RAISE_8", True), ("root/CHECK/BET_4/RAISE_12", True), ("root/CHECK/BET_4/RAISE_20", True),
]]
TREE = {"pot": 7.5, "effective_stack": 97, "nodes": NODES, "quota": {"used": 1, "limit": 100}}


def flop_ctx(hero="BTN", flop=(), pre=SRP_PRE, **kw):
    history = pre + [dict(a, street="flop") for a in flop]
    return context_from_result(six_max(hero, history, board=BOARD, street="flop", hands=("9s", "9d"), **kw),
                               trace_id="GVvmos_001")


def flop_act(position, action, amount):
    return act(position, action, amount, None, None, street="flop")


def test_srp_spot():
    ctx = flop_ctx()
    spot = classify_spot(ctx)
    assert (spot.pot_type, spot.positions, spot.hero_is_oop) == (
        "SRP", {"hero": "BTN", "raiser": "UTG", "caller": "BTN"}, False)
    assert street_start_pot(ctx) == 7.5
    assert flop_tree_request(ctx, spot) == {
        "board": "Qc3h3c", "pot_type": "SRP", "positions": {"hero": "BTN", "raiser": "UTG", "caller": "BTN"},
        "preflop_pack": "6max_RC_40bb"}


def test_3bet_4bet_spots_and_limp_unsupported():
    pre3 = BLINDS + FOLDS("UTG", "MP") + [act("CO", "raise", 2.5, 97.5, 4.0)] + [
        act("BTN", "raise", 8.0, 92.0, 12.0)] + FOLDS("SB", "BB") + [act("CO", "call", 5.5, 92.0, 17.5)]
    assert classify_spot(flop_ctx("CO", pre=pre3)).positions == {"hero": "CO", "raiser": "CO", "three_bettor": "BTN"}
    pre4 = pre3[:-1] + [act("CO", "raise", 20.0, 80.0, 29.5), act("BTN", "call", 12.0, 80.0, 41.5)]
    spot = classify_spot(flop_ctx("BTN", pre=pre4))
    assert (spot.pot_type, spot.positions) == ("4BET", {"hero": "BTN", "raiser": "CO", "three_bettor": "BTN"})
    limp = BLINDS + FOLDS("UTG", "MP", "CO", "BTN") + [act("SB", "call", 0.5, 99.0, 2.0)]
    with pytest.raises(TranslateError) as e:
        classify_spot(flop_ctx("BB", pre=limp))
    assert e.value.reason == FallbackReason.UNSUPPORTED_POT_TYPE


@pytest.mark.parametrize("pre,reason", [
    (BLINDS + [act("UTG", "raise", 3.0, 97.0, 4.5)] + FOLDS("MP", "CO") + [act("BTN", "call", 3.0, 97.0, 7.5),
                                                                         act("SB", "call", 2.5, 97.0, 10.0)]
     + FOLDS("BB"), FallbackReason.MULTIWAY),
])
def test_unsupported_spots(pre, reason):
    hero = "BTN"
    with pytest.raises(TranslateError) as e:
        classify_spot(flop_ctx(hero, pre=pre))
    assert e.value.reason == reason


def test_node_path_matches_by_pot_ratio():
    assert node_path(flop_ctx(flop=[flop_act("UTG", "check", 0)]), NODES, 7.5) == "root/CHECK"
    # 2.5 / 7.5 = 0.33，最接近 BET_2（0.27），而不是 BET_4（0.53）
    assert node_path(flop_ctx(flop=[flop_act("UTG", "raise", 2.5)]), NODES, 7.5) == "root/BET_2"
    assert node_path(flop_ctx(flop=[flop_act("UTG", "raise", 4.5)]), NODES, 7.5) == "root/BET_4"


def test_hero_bet_then_facing_check_raise():
    # UTG 过牌，hero 下注 4，UTG 加注到 12 → 轮到 hero
    ctx = flop_ctx("BTN", flop=[flop_act("UTG", "check", 0), flop_act("BTN", "raise", 4.0),
                                flop_act("UTG", "raise", 12.0)])
    assert node_path(ctx, NODES, 7.5) == "root/CHECK/BET_4/RAISE_12"


def test_hero_turn_must_be_hero_node():
    # 树是 BTN 视角：root 是 UTG 的节点，hero 不能在 root 行动
    with pytest.raises(TranslateError) as e:
        node_path(flop_ctx("BTN"), NODES, 7.5)
    assert e.value.reason == FallbackReason.CACHE_MISS


def test_node_not_in_tree_is_cache_miss():
    ctx = flop_ctx(flop=[flop_act("UTG", "raise", 2.5)])
    with pytest.raises(TranslateError) as e:
        node_path(ctx, [n for n in NODES if not n["node"].startswith("root/BET")], 7.5)
    assert e.value.reason == FallbackReason.CACHE_MISS


def test_real_amount_uses_table_pot():
    # 实际底池 7.5，hero 先手下注 0.5 pot → 3.75
    assert real_amount(flop_ctx(flop=[flop_act("UTG", "check", 0)]), 0.5) == pytest.approx(3.75)
    # 对手下注 2.5，hero 加注 0.5：跟注后底池 7.5+2.5+2.5=12.5 → 加注到 2.5+6.25
    assert real_amount(flop_ctx(flop=[flop_act("UTG", "raise", 2.5)]), 0.5) == pytest.approx(8.75)


def test_hand_cache_fetches_once_and_skips_errors():
    cache, calls = HandCache(max_items=2), []

    def fetch():
        calls.append(1)
        return {"n": len(calls)}

    k = HandCache.key("1", {"a": 1})
    assert cache.get_or_fetch(k, fetch) == {"n": 1}
    assert cache.get_or_fetch(k, fetch) == {"n": 1}
    with pytest.raises(RuntimeError):
        cache.get_or_fetch(HandCache.key("2", {}), lambda: (_ for _ in ()).throw(RuntimeError()))
    assert len(cache) == 1
    cache.get_or_fetch(HandCache.key("3", {}), fetch)
    cache.get_or_fetch(HandCache.key("4", {}), fetch)
    assert len(cache) == 2


class FlopClient:
    def __init__(self, strategy):
        self.strategy = strategy
        self.calls = []

    def post(self, path, body, timeout_s, retry=False):
        self.calls.append((path, body, retry))
        if path.endswith("/tree"):
            return TREE
        return {"node": body["node"], "is_hero": True, "strategy": self.strategy}


def test_provider_flop_fetches_tree_once_per_hand():
    client = FlopClient([{"action": "bet", "frequency": 1, "amount_bb": 4, "sizing_pot": 0.5333}])
    p = PokeraiDecisionProvider(PokeraiConfig(api_key="gto_test_key"), client=client)
    d = p.decide(flop_ctx(flop=[flop_act("UTG", "check", 0)]))
    assert (d.source, d.action, d.amount_bb, d.detail) == ("pokerai", "bet", 4.0, "SRP root/CHECK")
    p.decide(flop_ctx(flop=[flop_act("UTG", "check", 0)]))
    paths = [c[0] for c in client.calls]
    assert paths.count("/v1/gto/flop/tree") == 1
    assert paths.count("/v1/gto/flop/node") == 2
    node_call = client.calls[1]
    assert node_call[1] == {"node": "tok:root/CHECK", "hole_cards": "9s9d"} and node_call[2] is True


def test_provider_flop_multiway_falls_back_without_request():
    client = FlopClient([])
    pre = BLINDS + [act("UTG", "raise", 3.0, 97.0, 4.5)] + FOLDS("MP", "CO") + [
        act("BTN", "call", 3.0, 97.0, 7.5), act("SB", "call", 2.5, 97.0, 10.0)] + FOLDS("BB")
    d = PokeraiDecisionProvider(PokeraiConfig(api_key="k"), client=client).decide(flop_ctx(pre=pre))
    assert d.fallback_reason == "MULTIWAY"
    assert client.calls == []


def test_tree_404_is_cached_per_hand():
    from decision.client import ApiError

    class MissClient:
        calls = 0

        def post(self, path, body, timeout_s, retry=False):
            MissClient.calls += 1
            raise ApiError(FallbackReason.CACHE_MISS, 404, "no_solution")

    p = PokeraiDecisionProvider(PokeraiConfig(api_key="k"), client=MissClient())
    ctx = flop_ctx(flop=[flop_act("UTG", "check", 0)])
    assert p.decide(ctx).fallback_reason == "CACHE_MISS"
    assert p.decide(ctx).fallback_reason == "CACHE_MISS"
    assert MissClient.calls == 1


def test_iso_raise_over_limper_is_srp():
    pre = BLINDS + [act("UTG", "call", 1.0, 99.0, 2.5)] + FOLDS("MP", "CO") + [act("BTN", "raise", 4.0, 96.0, 6.5)] \
        + FOLDS("SB", "BB") + [act("UTG", "call", 3.0, 96.0, 9.5)]
    spot = classify_spot(flop_ctx("BTN", pre=pre))
    assert (spot.pot_type, spot.positions) == ("SRP", {"hero": "BTN", "raiser": "BTN", "caller": "UTG"})
    assert street_start_pot(flop_ctx("BTN", pre=pre)) == 9.5
