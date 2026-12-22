"""把决策换成要点的按钮。

- fold → 弃牌按钮；check / call → 过牌/跟注按钮。
- bet / raise：金额（加注到的总额，BB）向上取整后用键盘输入。
  全下、取整后达到 hero 可下的最大额、或金额不小于 ALLIN_AMOUNT_BB 时，点全下按钮。
- 加注按钮不可用时（例如只能跟注全下），改成过牌/跟注。
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from decision.context import Decision, DecisionContext

ALLIN_AMOUNT_BB = 900

FOLD = "fold"
CHECK_CALL = "check_call"
RAISE = "raise"
ALL_IN = "all_in"


@dataclass(frozen=True)
class ClickPlan:
    kind: str              # fold / check_call / raise / all_in
    amount_text: str = ""  # raise 时键盘输入的金额（BB）


def plan_click(decision: Decision, ctx: DecisionContext, raise_button_available: bool = True) -> ClickPlan:
    if decision.action == "fold":
        return ClickPlan(FOLD)
    if decision.action in ("check", "call"):
        return ClickPlan(CHECK_CALL)
    if decision.action not in ("bet", "raise"):
        raise ValueError(f"未知动作: {decision.action}")
    if not raise_button_available:
        return ClickPlan(CHECK_CALL)
    if decision.allin or decision.amount_bb is None:
        return ClickPlan(ALL_IN)
    amount = math.ceil(decision.amount_bb - 1e-9)
    max_to = ctx.max_raise_to_bb
    if amount >= ALLIN_AMOUNT_BB or (max_to is not None and amount >= max_to - 1e-9):
        return ClickPlan(ALL_IN)
    return ClickPlan(RAISE, str(amount))
