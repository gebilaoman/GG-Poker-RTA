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

PREFLOP_PACK = "6max_RC_40bb"  # 固定 40BB：preflop、flop、turn、river 都用这个
# 临时：40BB 包在"hero 之前已有 2 个以上对手主动入池"的翻前局面没有数据（所有手牌都返回 100% 弃牌），
# 这类局面的翻前请求改用 6max 包（100BB）。pokerai 补上数据后删掉
MULTIWAY_PREFLOP_PACK = "6max"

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


def preflop_request(ctx: DecisionContext) -> Dict[str, Any]:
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
    # 新入座玩家补的大盲：算进底池和他的投入，但不发给接口；
    # 他第一次主动行动时，补的盲注并入这次行动的金额（效果和平跟一样）
    posted: Dict[str, float] = {}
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
        elif a.action == "blind":
            if a.position in posted or before > 0 or not _close(a.amount, 1.0):
                raise fail(i, a, "补盲只支持没有投入过的玩家补 1BB")
            total = before + a.amount
            posted[a.position] = a.amount
            item = {}
        elif a.position in posted and a.action == "check":
            if not _close(before, current_bet):
                raise fail(i, a, f"补盲后 check，但当前注额是 {current_bet}")
            item.update(action="call", amount=_round(posted.pop(a.position)))
            total = before
        elif a.action == "fold":
            # 补盲后弃牌：补的盲注成了死钱，接口表示不了，只按普通弃牌发送（底池少算约 1BB）
            posted.pop(a.position, None)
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
            item["amount"] = _round(total - before + posted.pop(a.position, 0.0))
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
        if item:
            out.append(item)

    # hero 自己补的盲注不发给接口，按普通的第一次行动处理。
    # GG 的"加注到"金额已经包含补的盲注，所以接口返回的加注额可以直接用
    posted.pop(ctx.hero_position, None)
    if posted:
        raise TranslateError(FallbackReason.LOCAL_VALIDATION_FAILED, f"{'、'.join(posted)} 补盲后还没有行动")
    if all(p in folded for p in POSITIONS if p != ctx.hero_position):
        raise TranslateError(FallbackReason.LOCAL_VALIDATION_FAILED, "其他人都已弃牌")
    # 行动记录要完整：下一个行动的人是 hero
    # 补的盲注不算一次行动：从最后一条真正的行动往后数
    last = next(a for i, a in reversed(list(enumerate(records))) if i < 2 or a.action != "blind")
    nxt = _next_to_act(last.position, folded, allin)
    if nxt != ctx.hero_position:
        raise TranslateError(FallbackReason.LOCAL_VALIDATION_FAILED,
                             f"下一个行动的是 {nxt}，不是 hero {ctx.hero_position}（行动记录不完整）")

    entrants = {a["position"] for a in out if a["action"] in ("raise", "call") and a["position"] != ctx.hero_position}
    return {
        "hole_cards": ctx.hole_cards,
        "positions": {"hero": ctx.hero_position},
        "preflop_pack": MULTIWAY_PREFLOP_PACK if len(entrants) >= 2 else PREFLOP_PACK,
        "preflop_actions": _cap_to_hero_stack(out, ctx.max_raise_to_bb),
    }


def _cap_to_hero_stack(out: List[Dict[str, Any]], cap: Optional[float]) -> List[Dict[str, Any]]:
    """对手投入超过 hero 能跟到的总额时，按 hero 的有效筹码截断（超出的部分 hero 跟不到）。

    截断后的加注算作全下；截断后不再大于当前注额的加注改成跟注。
    """
    if cap is None:
        return out
    totals: Dict[str, float] = {}
    current = 0.0
    result = []
    for item in out:
        item = dict(item)
        if item["action"] in ("raise", "call"):
            before = totals.get(item["position"], 0.0)
            total = before + item["amount"]
            if total > cap + 1e-9:
                total = cap
                if item["action"] == "raise":
                    item["allin"] = True
            if item["action"] == "raise" and total <= current + 1e-9:
                item["action"] = "call"
                item.pop("allin", None)
            item["amount"] = _round(total - before)
            totals[item["position"]] = total
            current = max(current, total)
        elif item["action"] in ("small blind", "big blind"):
            totals[item["position"]] = item["amount"]
            current = max(current, item["amount"])
        result.append(item)
    return result
