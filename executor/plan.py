"""把决策换成要点的按钮。

- fold → 弃牌按钮；check / call → 过牌/跟注按钮。
- 兜底决策一律点左边的按钮：能过牌时它是"让牌/弃牌"，要跟注时它是"弃牌"，
  正好是兜底的意思（能过牌就过牌，否则弃牌）。识别出错时也不会变成跟注。
- bet / raise：金额（加注到的总额，BB）向上取整后用键盘输入。
- 全下：同样用键盘输入 hero 本街可下的最大额（向上取整）。
  不点下注快捷按钮，因为快捷按钮的内容由每个账号自己设置。
  全下、取整后达到最大额、或金额不小于 ALLIN_AMOUNT_BB 时都按全下处理。
  识别不到 hero 筹码时无法算出全下金额，不点击。
- 加注按钮不可用时（例如只能跟注全下），改成过牌/跟注。
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from decision.context import Decision, DecisionContext

ALLIN_AMOUNT_BB = 900

FOLD = "fold"
CHECK_CALL = "check_call"
CHECK_FOLD = "check_fold"
RAISE = "raise"
ALL_IN = "all_in"


@dataclass(frozen=True)
class ClickPlan:
    kind: str              # fold / check_fold / check_call / raise / all_in
    amount_text: str = ""  # raise / all_in 时键盘输入的金额（BB）


def plan_click(decision: Decision, ctx: DecisionContext, raise_button_available: bool = True) -> ClickPlan:
    if decision.source == "fallback":
        return ClickPlan(CHECK_FOLD)
    if decision.action == "fold":
        return ClickPlan(FOLD)
    if decision.action in ("check", "call"):
        return ClickPlan(CHECK_CALL)
    if decision.action not in ("bet", "raise"):
        raise ValueError(f"未知动作: {decision.action}")
    if not raise_button_available:
        return ClickPlan(CHECK_CALL)
    max_to = ctx.max_raise_to_bb
    amount = None if decision.amount_bb is None else math.ceil(decision.amount_bb - 1e-9)
    if decision.allin or amount is None or amount >= ALLIN_AMOUNT_BB or (
            max_to is not None and amount >= max_to - 1e-9):
        if max_to is None:
            raise ValueError("识别不到 hero 筹码，算不出全下金额")
        return ClickPlan(ALL_IN, str(math.ceil(max_to - 1e-9)))
    return ClickPlan(RAISE, str(amount))
