"""决策上下文 → pokerai 请求，发请求前做本地校验。

行动记录的金额格式见 decision.context.ActionRecord。pokerai preflop 要每次新投入的增量：

    增量 = 行动后本街累计投入 − 行动前本街累计投入

本地校验（任一项失败 → 不发请求，兜底）：
1. 增量 = 该位置筹码的减少量。
2. 增量 = 底池的增加量。
3. 加注后累计额 ≥ 当前注额 + 上一次加注幅度；跟注后累计额 = 当前注额。全下时不检查。
另外，行动记录必须完整：最后一条记录之后，下一个要行动的人是 hero。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from decision.context import POSITIONS, ActionRecord, DecisionContext, commit_total
from decision.fallback import FallbackReason

TOLERANCE_BB = 0.05
UNKNOWN_STACK_BB = 999  # 识别不到筹码时的占位值

PACK_DEFAULT = "6max"
PACK_SHORT = "6max_RC_40bb"

FIRST_ORBIT = ("UTG", "MP", "CO", "BTN")
ALLIN_ACTIONS = ("all_in", "legal allin", "illegal allin")


class TranslateError(Exception):
    def __init__(self, reason: FallbackReason, detail: str = "") -> None:
        super().__init__(f"{reason.value}: {detail}")
        self.reason = reason
        self.detail = detail


def _close(a: float, b: float) -> bool:
    return abs(a - b) <= TOLERANCE_BB + 1e-9


def _round(x: float) -> float:
    return round(x + 0.0, 2)


def _known(stack: Optional[float]) -> bool:
    return stack is not None and stack < UNKNOWN_STACK_BB


def effective_stack_bb(ctx: DecisionContext) -> Optional[float]:
    """hero 和对手中最大筹码取小。识别不到时返回 None。"""
    hero = ctx.init_stacks_bb.get(ctx.hero_position)
    others = [v for k, v in ctx.init_stacks_bb.items()
              if k != ctx.hero_position and k in ctx.active_positions and _known(v)]
    if not _known(hero) or not others:
        return None
    return min(hero, max(others))


def choose_preflop_pack(ctx: DecisionContext, short_threshold_bb: float) -> str:
    eff = effective_stack_bb(ctx)
    if eff is not None and eff < short_threshold_bb:
        return PACK_SHORT
    return PACK_DEFAULT


def _with_empty_seat_folds(ctx: DecisionContext, actions: List[ActionRecord]) -> List[ActionRecord]:
    """空座位当作第一圈弃牌，按位置顺序插进行动记录。"""
    pending = [p for p in FIRST_ORBIT if p not in ctx.seated_positions]
    if not pending:
        return actions

    def fold(p: str) -> ActionRecord:
        return ActionRecord(street="preflop", position=p, action="fold", amount=0.0, stack=None, pot_size=None)

    def flush_before(position: str) -> List[ActionRecord]:
        if position in FIRST_ORBIT:
            limit = FIRST_ORBIT.index(position)
            out = [p for p in pending if FIRST_ORBIT.index(p) < limit]
        else:  # SB / BB 在第一圈最后行动
            out = list(pending)
        for p in out:
            pending.remove(p)
        return [fold(p) for p in out]

    result: List[ActionRecord] = []
    for i, a in enumerate(actions):
        if i >= 2:
            result.extend(flush_before(a.position))
        result.append(a)
    result.extend(flush_before(ctx.hero_position))
    return result


def _next_to_act(last_position: str, folded: set, allin: set) -> Optional[str]:
    i = POSITIONS.index(last_position)
    for step in range(1, len(POSITIONS) + 1):
        p = POSITIONS[(i + step) % len(POSITIONS)]
        if p not in folded and p not in allin:
            return p
    return None


def preflop_request(ctx: DecisionContext, short_threshold_bb: float = 60.0) -> Dict[str, Any]:
    """生成 POST /v1/gto/preflop 的请求体。不满足条件时抛 TranslateError。"""
    if ctx.street != "preflop":
        raise TranslateError(FallbackReason.UNSUPPORTED_STREET, ctx.street)
    if ctx.hero_position not in POSITIONS:
        raise TranslateError(FallbackReason.UNSUPPORTED_POSITION, ctx.hero_position)
    if ctx.table_size <= 2:
        raise TranslateError(FallbackReason.HEADS_UP_TABLE, f"入座 {ctx.table_size} 人")
    if not ctx.hole_cards:
        raise TranslateError(FallbackReason.NO_HERO_CARDS)

    records = [a for a in ctx.actions if a.street == "preflop"]
    if any(a.action == "straddle" for a in records):
        raise TranslateError(FallbackReason.STRADDLE)
    if len(records) < 2 or [(a.position, a.action) for a in records[:2]] != [("SB", "blind"), ("BB", "blind")]:
        raise TranslateError(FallbackReason.LOCAL_VALIDATION_FAILED, "前两条不是 SB / BB 盲注")
    records = _with_empty_seat_folds(ctx, records)

    def fail(i: int, a: ActionRecord, why: str) -> TranslateError:
        return TranslateError(FallbackReason.LOCAL_VALIDATION_FAILED,
                              f"第 {i + 1} 条 {a.position} {a.action} {a.amount}：{why}")

    committed: Dict[str, float] = {}
    last_stack: Dict[str, float] = {p: s for p, s in ctx.init_stacks_bb.items() if _known(s)}
    current_bet = 0.0
    last_raise_size = 1.0  # 大盲
    pot = 0.0
    folded: set = set()
    allin: set = set()
    out: List[Dict[str, Any]] = []

    for i, a in enumerate(records):
        before = committed.get(a.position, 0.0)
        item: Dict[str, Any] = {"position": a.position}

        if i < 2:
            want = 0.5 if i == 0 else 1.0
            if not _close(a.amount, want):
                raise fail(i, a, f"盲注应为 {want}")
            item.update(action="small blind" if i == 0 else "big blind", amount=want)
            total = want
        elif a.action == "fold":
            item["action"] = "fold"
            folded.add(a.position)
            total = before
        elif a.action == "check":
            raise fail(i, a, "hero 行动前不应有 check")
        elif a.action in ("raise", "call") or a.action in ALLIN_ACTIONS:
            total = commit_total(a, before)
            is_allin = a.action in ALLIN_ACTIONS
            if is_allin:
                allin.add(a.position)
                item["allin"] = True
            if total > current_bet + 1e-9 and (a.action == "raise" or is_allin):
                if not is_allin and total + 1e-9 < current_bet + last_raise_size - TOLERANCE_BB:
                    raise fail(i, a, f"加注到 {total} 小于最小加注 {current_bet + last_raise_size}")
                item["action"] = "raise"
            elif a.action == "raise":
                raise fail(i, a, f"加注到 {total} 不大于当前注额 {current_bet}")
            else:
                if not is_allin and not _close(total, current_bet):
                    raise fail(i, a, f"跟注后 {total} 不等于当前注额 {current_bet}")
                item["action"] = "call"
            item["amount"] = _round(total - before)
        else:
            raise fail(i, a, "未知行动")

        increment = total - before
        # 校验 1：筹码减少量
        if a.stack is not None and _known(a.stack) and a.position in last_stack:
            if not _close(last_stack[a.position] - a.stack, increment):
                raise fail(i, a, f"筹码 {last_stack[a.position]} → {a.stack}，与增量 {increment:.2f} 不符")
        if a.stack is not None and _known(a.stack):
            last_stack[a.position] = a.stack
        # 校验 2：底池增加量
        pot += increment
        if a.pot_size is not None and not _close(pot, float(a.pot_size)):
            raise fail(i, a, f"底池 {a.pot_size} 与累计 {pot:.2f} 不符")

        if total > current_bet:
            if i >= 2:
                last_raise_size = max(last_raise_size, total - current_bet)
            current_bet = total
        committed[a.position] = total
        out.append(item)

    if all(p in folded for p in POSITIONS if p != ctx.hero_position):
        raise TranslateError(FallbackReason.LOCAL_VALIDATION_FAILED, "其他人都已弃牌")
    # 行动记录要完整：下一个行动的人是 hero
    nxt = _next_to_act(records[-1].position, folded, allin)
    if nxt != ctx.hero_position:
        raise TranslateError(FallbackReason.LOCAL_VALIDATION_FAILED,
                             f"下一个行动的是 {nxt}，不是 hero {ctx.hero_position}（行动记录不完整）")

    return {
        "hole_cards": ctx.hole_cards,
        "positions": {"hero": ctx.hero_position},
        "preflop_pack": choose_preflop_pack(ctx, short_threshold_bb),
        "preflop_actions": out,
    }
