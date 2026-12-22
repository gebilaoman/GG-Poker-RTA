"""决策 → 要点的按钮。"""

from decision.context import Decision, context_from_result
from decision_samples import BLINDS, act, six_max
from executor.plan import ALL_IN, CHECK_CALL, CHECK_FOLD, FOLD, RAISE, ClickPlan, plan_click


def ctx(stack=100.0):
    history = [dict(a, stack=stack - a["amount"]) for a in BLINDS] + [act("UTG", "raise", 3.0, stack - 3, 4.5)]
    return context_from_result(six_max("MP", history, stack=stack), trace_id="GVvmos_001")


def test_fold_check_call():
    assert plan_click(Decision("fold"), ctx()) == ClickPlan(FOLD)
    assert plan_click(Decision("check"), ctx()) == ClickPlan(CHECK_CALL)
    assert plan_click(Decision("call"), ctx()) == ClickPlan(CHECK_CALL)


def test_raise_amount_rounds_up():
    assert plan_click(Decision("raise", 9.0), ctx()) == ClickPlan(RAISE, "9")
    assert plan_click(Decision("bet", 5.61), ctx()) == ClickPlan(RAISE, "6")


def test_allin_types_full_stack():
    assert plan_click(Decision("raise", 100.0, allin=True), ctx()) == ClickPlan(ALL_IN, "100")
    assert plan_click(Decision("raise", 39.2), ctx(stack=40.0)) == ClickPlan(ALL_IN, "40")  # 取整后等于全部筹码
    assert plan_click(Decision("raise", None), ctx(stack=97.5)) == ClickPlan(ALL_IN, "98")


def test_allin_without_stack_is_not_clicked():
    import pytest

    with pytest.raises(ValueError):
        plan_click(Decision("raise", 9.0, allin=True), ctx(stack=999.0))


def test_fallback_clicks_check_fold():
    for action in ("check", "fold"):
        assert plan_click(Decision(action, source="fallback"), ctx()) == ClickPlan(CHECK_FOLD)


def test_raise_button_unavailable_becomes_check_call():
    assert plan_click(Decision("raise", 9.0), ctx(), raise_button_available=False) == ClickPlan(CHECK_CALL)
