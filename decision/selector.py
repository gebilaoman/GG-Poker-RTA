"""按频率选择动作。

API 只返回各动作的频率，不给推荐动作。这里按频率随机抽样；
随机种子写入 Decision 和日志，便于复现。

bet / raise 的 amount_bb 是加注到的总额（BB），GG 加注框输入的也是总额。
"""

from __future__ import annotations

import random
from typing import Any, Dict, List, Optional, Sequence

from decision.context import Decision

ACTIONS = ("fold", "check", "call", "bet", "raise")


def usable_items(strategy: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [s for s in strategy or []
            if s.get("action") in ACTIONS and float(s.get("frequency") or 0) > 0]


def select(strategy: Sequence[Dict[str, Any]], seed: Optional[int] = None) -> Optional[Decision]:
    """按频率抽一个动作。没有可用动作时返回 None。"""
    items = usable_items(strategy)
    if not items:
        return None
    if seed is None:
        seed = random.randrange(2 ** 32)
    rng = random.Random(seed)
    total = sum(float(s["frequency"]) for s in items)
    point = rng.random() * total
    chosen = items[-1]
    for s in items:
        point -= float(s["frequency"])
        if point < 0:
            chosen = s
            break

    amount = chosen.get("amount_bb") if chosen["action"] in ("bet", "raise") else None
    return Decision(
        action=chosen["action"],
        amount_bb=round(float(amount), 2) if amount is not None else None,
        allin=bool(chosen.get("allin")),
        strategy=tuple(dict(s) for s in strategy),
        seed=seed,
    )
