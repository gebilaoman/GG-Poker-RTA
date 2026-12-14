from decision.context import context_from_result
from decision.fallback import FallbackReason, fallback_decision
from decision_samples import BLINDS, act, player, result, six_max


def test_not_hero_turn_gives_none():
    assert context_from_result(six_max("UTG", BLINDS, my_turn=False)) is None


def test_cards_are_normalized():
    r = six_max("BTN", BLINDS, hands=("10s", "AH"), board=("3H", "3C", "QC"), street="flop")
    ctx = context_from_result(r, trace_id="GVvmos_001")
    assert ctx.hole_cards == "TsAh"
    assert ctx.board == "3h3cQc"
    assert ctx.trace_id == "GVvmos_001"


def test_bad_card_gives_empty():
    ctx = context_from_result(six_max("BTN", BLINDS, hands=("Qc", "")))
    assert ctx.hole_cards == ""


def test_to_call_uses_street_totals():
    # UTG 加注到 3，BTN 跟注（增量 3），hero 在 BB：已投入 1，还要跟 2
    history = BLINDS + [act("UTG", "raise", 3.0, 97.0, 4.5), act("MP", "fold", 0, 100, 4.5),
                        act("CO", "fold", 0, 100, 4.5), act("BTN", "call", 3.0, 97.0, 7.5),
                        act("SB", "fold", 0, 99.5, 7.5)]
    ctx = context_from_result(six_max("BB", history))
    assert ctx.to_call_bb == 2.0
    assert not ctx.can_check


def test_bb_option_can_check():
    history = BLINDS + [act(p, "fold", 0, 100, 1.5) for p in ("UTG", "MP", "CO", "BTN")] \
        + [act("SB", "call", 0.5, 99.0, 2.0)]
    ctx = context_from_result(six_max("BB", history))
    assert ctx.can_check
    assert fallback_decision(ctx, FallbackReason.MULTIWAY).action == "check"


def test_fallback_folds_when_facing_bet():
    history = BLINDS + [act("UTG", "raise", 3.0, 97.0, 4.5)]
    ctx = context_from_result(six_max("MP", history))
    d = fallback_decision(ctx, FallbackReason.API_TIMEOUT, "4s")
    assert (d.action, d.source, d.fallback_reason) == ("fold", "fallback", "API_TIMEOUT")


def test_seated_and_active_positions():
    players = [player("BB", 34.4, 33.4), player("BTN", 50, 50, has_hands=False), player("SB", 50.8, 50.3)]
    ctx = context_from_result(result("SB", BLINDS, players))
    assert ctx.table_size == 3
    assert ctx.active_positions == ("BB", "SB")
    assert ctx.init_stacks_bb["BB"] == 34.4
