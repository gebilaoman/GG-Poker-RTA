import pytest

from decision.context import context_from_result
from decision.fallback import FallbackReason
from decision.translator import TranslateError, preflop_request
from decision_samples import BLINDS, SIX, act, player, result, six_max


def request(r, **kw):
    return preflop_request(context_from_result(r), **kw)


def reason(r):
    with pytest.raises(TranslateError) as e:
        request(r)
    return e.value.reason


def test_open_raise_spot():
    req = request(six_max("MP", BLINDS + [act("UTG", "raise", 3.0, 97.0, 4.5)]))
    assert req == {
        "hole_cards": "Qc3h",
        "positions": {"hero": "MP"},
        "preflop_pack": "6max_RC_40bb",
        "preflop_actions": [
            {"position": "SB", "action": "small blind", "amount": 0.5},
            {"position": "BB", "action": "big blind", "amount": 1.0},
            {"position": "UTG", "action": "raise", "amount": 3.0},
        ],
    }


def test_amounts_become_increments():
    # SB 跟注（增量 0.5）后 BB 加注到 4（增量 3），回到 SB；call 金额已经是增量
    history = BLINDS + [act(p, "fold", 0, 100, 1.5) for p in ("UTG", "MP", "CO", "BTN")] + [
        act("SB", "call", 0.5, 99.0, 2.0), act("BB", "raise", 4.0, 96.0, 5.0)]
    req = request(six_max("SB", history))
    assert req["preflop_actions"][-2:] == [
        {"position": "SB", "action": "call", "amount": 0.5},
        {"position": "BB", "action": "raise", "amount": 3.0},
    ]


def test_empty_seats_fold_in_order():
    # 4 人桌：MP、CO 空座
    players = [player(f, 100, 100) for f in ("SB", "BB", "UTG", "BTN")]
    history = BLINDS + [act("UTG", "raise", 2.5, 97.5, 4.0)]
    req = request(result("BTN", history, players))
    assert [(a["position"], a["action"]) for a in req["preflop_actions"]] == [
        ("SB", "small blind"), ("BB", "big blind"), ("UTG", "raise"), ("MP", "fold"), ("CO", "fold")]


def test_allin_over_bet_is_raise_with_flag():
    history = BLINDS + [act("UTG", "raise", 3.0, 97.0, 4.5), act("MP", "all_in", 20.0, 0.0, 24.5,
                                                                   original="legal allin")]
    players = [player(f, 100, 100) for f in ("SB", "BB", "UTG", "CO", "BTN")] + [player("MP", 20, 0)]
    req = request(result("CO", history, players))
    assert req["preflop_actions"][-1] == {"position": "MP", "action": "raise", "amount": 20.0, "allin": True}


def test_short_allin_under_bet_is_call_with_flag():
    history = BLINDS + [act("UTG", "raise", 3.0, 97.0, 4.5), act("MP", "all_in", 2.0, 0.0, 6.5,
                                                                   original="illegal allin")]
    players = [player(f, 100, 100) for f in ("SB", "BB", "UTG", "CO", "BTN")] + [player("MP", 2, 0)]
    req = request(result("CO", history, players))
    assert req["preflop_actions"][-1] == {"position": "MP", "action": "call", "amount": 2.0, "allin": True}


def test_raise_below_min_raise_fails():
    # UTG 到 3 之后，MP "加注到 3.5"，最小加注是 5
    history = BLINDS + [act("UTG", "raise", 3.0, 97.0, 4.5), act("MP", "raise", 3.5, 96.5, 8.0)]
    assert reason(six_max("CO", history)) == FallbackReason.LOCAL_VALIDATION_FAILED


def test_stack_mismatch_fails():
    history = BLINDS + [act("UTG", "raise", 3.0, 95.0, 4.5)]  # 筹码少了 5，增量是 3
    assert reason(six_max("MP", history)) == FallbackReason.LOCAL_VALIDATION_FAILED


def test_pot_mismatch_fails():
    history = BLINDS + [act("UTG", "raise", 3.0, 97.0, 6.0)]
    assert reason(six_max("MP", history)) == FallbackReason.LOCAL_VALIDATION_FAILED


def test_missing_action_before_hero_fails():
    # BTN 入座但还没有行动记录，就轮到 SB
    players = [player(f, 50, 50) for f in ("SB", "BB", "BTN")]
    assert reason(result("SB", BLINDS, players)) == FallbackReason.LOCAL_VALIDATION_FAILED


def test_everyone_folded_fails():
    history = BLINDS + [act(p, "fold", 0, 100, 1.5) for p in ("UTG", "MP", "CO", "BTN", "SB")]
    assert reason(six_max("BB", history)) == FallbackReason.LOCAL_VALIDATION_FAILED


def test_straddle_heads_up_and_cards():
    assert reason(six_max("MP", BLINDS + [act("UTG", "straddle", 2.0, 98.0, 3.5)])) == FallbackReason.STRADDLE
    players = [player(f, 100, 100) for f in ("SB", "BB")]
    assert reason(result("SB", BLINDS[:1], players)) == FallbackReason.HEADS_UP_TABLE
    assert reason(six_max("UTG", BLINDS, hands=("Qc",))) == FallbackReason.NO_HERO_CARDS
    assert reason(six_max("UTG", BLINDS, street="flop")) == FallbackReason.UNSUPPORTED_STREET


# ---------- 新入座玩家补盲 ----------


def test_posted_blind_then_check_is_a_limp():
    # 实测：UTG 补大盲，轮到他时 check
    history = BLINDS + [act("UTG", "blind", 1.0, 99.0, 2.5), act("UTG", "check", 0, 99.0, 2.5)]
    req = request(six_max("MP", history))
    assert req["preflop_actions"] == [
        {"position": "SB", "action": "small blind", "amount": 0.5},
        {"position": "BB", "action": "big blind", "amount": 1.0},
        {"position": "UTG", "action": "call", "amount": 1.0},
    ]


def test_posted_blind_then_call_adds_post():
    # CO 补大盲；UTG 加注到 3；MP 弃牌；CO 跟注（新投入 2）→ 接口里 CO call 3
    history = BLINDS + [act("CO", "blind", 1.0, 99.0, 2.5), act("UTG", "raise", 3.0, 97.0, 5.5),
                        act("MP", "fold", 0, 100, 5.5), act("CO", "call", 2.0, 97.0, 7.5)]
    acts = [(a["position"], a["action"], a.get("amount")) for a in request(six_max("BTN", history))["preflop_actions"]]
    assert acts == [("SB", "small blind", 0.5), ("BB", "big blind", 1.0), ("UTG", "raise", 3.0),
                    ("MP", "fold", None), ("CO", "call", 3.0)]


def test_posted_blind_then_raise_keeps_total():
    history = BLINDS + [act("UTG", "blind", 1.0, 99.0, 2.5), act("UTG", "raise", 3.0, 97.0, 4.5)]
    acts = [(a["position"], a["action"], a.get("amount")) for a in request(six_max("MP", history))["preflop_actions"]]
    assert acts[-1] == ("UTG", "raise", 3.0)


def test_posted_blind_then_fold_is_sent_as_fold():
    # 实测：CO 补大盲，UTG 加注到 3 后 CO 弃牌；补的 1BB 是死钱，接口里只写 fold
    history = BLINDS + [act("CO", "blind", 1.0, 99.0, 2.5), act("UTG", "raise", 3.0, 97.0, 5.5),
                        act("MP", "fold", 0, 100, 5.5), act("CO", "fold", 0, 99.0, 5.5), act("BTN", "fold", 0, 100, 5.5)]
    acts = [(a["position"], a["action"], a.get("amount")) for a in request(six_max("SB", history))["preflop_actions"]]
    assert acts[2:] == [("UTG", "raise", 3.0), ("MP", "fold", None), ("CO", "fold", None), ("BTN", "fold", None)]


def test_hero_posted_blind_is_not_sent():
    # 实测：hero 在 UTG 补大盲，轮到 hero 时需跟 0
    history = BLINDS + [act("UTG", "blind", 1.0, 99.0, 2.5)]
    acts = [(a["position"], a["action"], a.get("amount")) for a in request(six_max("UTG", history))["preflop_actions"]]
    assert acts == [("SB", "small blind", 0.5), ("BB", "big blind", 1.0)]


def test_villain_raise_above_hero_stack_is_capped():
    # 实测：hero CO 只有 41.5BB，SB 全下 100BB → 按 hero 能跟到的 44.5 截断
    history = BLINDS + [act("UTG", "fold", 0, 100, 1.5), act("MP", "fold", 0, 100, 1.5),
                        act("CO", "raise", 3.0, 41.5, 4.5), act("BTN", "raise", 9.0, 91.0, 13.5),
                        act("SB", "raise", 100.0, 0.0, 113.0), act("BB", "fold", 0, 99.0, 113.0)]
    acts = [(a["position"], a["action"], a.get("amount"), a.get("allin")) for a in
            request(result("CO", history, [player(f, 44.5, 41.5) if f == "CO" else player(f, 100, 100)
                                           for f in SIX]))["preflop_actions"]]
    assert acts[-2] == ("SB", "raise", 44.0, True)


def test_two_opponents_entered_uses_6max_pack():
    # 实测（QQ 在 SB）：CO 开池、BTN 跟注后轮到 SB，40BB 包没有数据，改用 6max
    history = BLINDS + [act("UTG", "fold", 0, 100, 1.5), act("MP", "fold", 0, 100, 1.5),
                        act("CO", "raise", 2.5, 97.5, 4.0), act("BTN", "call", 2.5, 97.5, 6.5)]
    assert request(six_max("SB", history))["preflop_pack"] == "6max"


def test_one_opponent_entered_keeps_40bb_pack():
    history = BLINDS + [act("UTG", "fold", 0, 100, 1.5), act("MP", "fold", 0, 100, 1.5),
                        act("CO", "raise", 2.5, 97.5, 4.0), act("BTN", "fold", 0, 100, 4.0)]
    assert request(six_max("SB", history))["preflop_pack"] == "6max_RC_40bb"
    # hero 开池、一个对手 3bet：只有一个对手入池
    history = BLINDS + [act("UTG", "raise", 2.5, 97.5, 4.0), act("MP", "raise", 8.0, 92.0, 12.0),
                        act("CO", "fold", 0, 100, 12.0), act("BTN", "fold", 0, 100, 12.0),
                        act("SB", "fold", 0, 99.5, 12.0), act("BB", "fold", 0, 99.0, 12.0)]
    assert request(six_max("UTG", history))["preflop_pack"] == "6max_RC_40bb"
