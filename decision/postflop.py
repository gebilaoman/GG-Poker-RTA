"""翻后：判断底池类型，把牌桌上的行动对应到 pokerai 决策树的节点。

flop 树（POST /v1/gto/flop/tree）是固定模型：底池、筹码、下注尺寸都按标准开局计算，
节点名里的 BET_8 / RAISE_20 是模型底池下的绝对金额（BB），和牌桌实际金额不同。
所以：
- 对手的下注按底池比例匹配到最接近的节点；
- hero 的下注用 sizing_pot 乘以牌桌实际底池换回金额。

尺度定义（pokerai 文档「下注尺度」）：
- bet：下注额 ÷ 底池
- raise：(加注到 − 对手注额) ÷ 跟注后底池
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from decision.context import POSITIONS, ActionRecord, DecisionContext, commit_total, street_commitments
from decision.fallback import FallbackReason
from decision.translator import ALLIN_ACTIONS, TranslateError, choose_preflop_pack

AGGRESSIVE = ("raise",) + ALLIN_ACTIONS


@dataclass(frozen=True)
class PostflopSpot:
    pot_type: str                   # SRP / 3BET / 4BET / LIMP
    positions: Dict[str, str]       # 和 flop/tree 的 positions 相同
    hero: str
    villain: str
    hero_is_oop: bool


def _preflop_raisers(actions: Sequence[ActionRecord]) -> List[str]:
    """preflop 每次加注的位置（只算超过当前注额的加注和全下）。"""
    raisers: List[str] = []
    committed: Dict[str, float] = {}
    current_bet = 1.0
    for a in actions:
        if a.street != "preflop":
            continue
        if a.action == "straddle":
            raise TranslateError(FallbackReason.STRADDLE)
        total = commit_total(a, committed.get(a.position, 0.0))
        committed[a.position] = total
        if a.action in AGGRESSIVE and total > current_bet + 1e-9:
            raisers.append(a.position)
        current_bet = max(current_bet, total)
    return raisers


def postflop_players(ctx: DecisionContext) -> List[str]:
    """看到翻牌的玩家：入座、preflop 没有弃牌。"""
    folded = {a.position for a in ctx.actions if a.street == "preflop" and a.action == "fold"}
    return [p for p in POSITIONS if p in ctx.seated_positions and p not in folded]


def classify_spot(ctx: DecisionContext) -> PostflopSpot:
    hero = ctx.hero_position
    players = postflop_players(ctx)
    if hero not in players:
        raise TranslateError(FallbackReason.LOCAL_VALIDATION_FAILED, f"hero {hero} 不在翻后玩家 {players} 中")
    if len(players) > 2:
        raise TranslateError(FallbackReason.MULTIWAY, "、".join(players))
    if len(players) < 2:
        raise TranslateError(FallbackReason.LOCAL_VALIDATION_FAILED, "翻后只剩 hero")
    villain = players[0] if players[1] == hero else players[1]
    # 翻后 SB 最先行动，按 POSITIONS 顺序靠前的是 OOP
    hero_is_oop = POSITIONS.index(hero) < POSITIONS.index(villain)

    raisers = _preflop_raisers(ctx.actions)
    pair = {hero, villain}
    if not raisers:
        if "BB" not in pair:
            raise TranslateError(FallbackReason.UNSUPPORTED_POT_TYPE, "无加注底池但 BB 不在翻后")
        limper = villain if hero == "BB" else hero
        return PostflopSpot("LIMP", {"hero": hero, "limper": limper}, hero, villain, hero_is_oop)

    first = raisers[0]
    limped = any(a.street == "preflop" and a.action == "call" and a.position != first
                 for a in ctx.actions[:_first_raise_index(ctx.actions)])
    if limped:
        raise TranslateError(FallbackReason.UNSUPPORTED_POT_TYPE, "有人平跟后再加注")

    if len(raisers) == 1:
        if first not in pair:
            raise TranslateError(FallbackReason.UNSUPPORTED_POT_TYPE, f"加注者 {first} 不在翻后")
        caller = villain if first == hero else hero
        return PostflopSpot("SRP", {"hero": hero, "raiser": first, "caller": caller}, hero, villain, hero_is_oop)
    if len(raisers) == 2:
        if {first, raisers[1]} != pair:
            raise TranslateError(FallbackReason.UNSUPPORTED_POT_TYPE, f"3bet 底池玩家 {raisers} 与翻后 {sorted(pair)} 不同")
        return PostflopSpot("3BET", {"hero": hero, "raiser": first, "three_bettor": raisers[1]},
                            hero, villain, hero_is_oop)
    if len(raisers) == 3:
        if raisers[2] != first or {first, raisers[1]} != pair:
            raise TranslateError(FallbackReason.UNSUPPORTED_POT_TYPE, f"4bet 底池加注顺序 {raisers} 不支持")
        return PostflopSpot("4BET", {"hero": hero, "raiser": first, "three_bettor": raisers[1]},
                            hero, villain, hero_is_oop)
    raise TranslateError(FallbackReason.UNSUPPORTED_POT_TYPE, f"preflop 加注 {len(raisers)} 次")


def _first_raise_index(actions: Sequence[ActionRecord]) -> int:
    committed: Dict[str, float] = {}
    for i, a in enumerate(actions):
        total = commit_total(a, committed.get(a.position, 0.0))
        committed[a.position] = total
        if a.street == "preflop" and a.action in AGGRESSIVE and total > 1.0 + 1e-9:
            return i
    return len(actions)


def street_start_pot(ctx: DecisionContext, street: Optional[str] = None) -> float:
    """某条街（默认当前街）开始时的底池：之前各街投入之和。"""
    target = street or ctx.street
    pot = 0.0
    for street in ("preflop", "flop", "turn", "river"):
        if street == target:
            break
        committed, _ = street_commitments([a for a in ctx.actions if a.street == street])
        pot += sum(committed.values())
    return pot


def flop_tree_request(ctx: DecisionContext, spot: PostflopSpot, short_threshold_bb: float) -> Dict[str, Any]:
    if len(ctx.board) != 6:
        raise TranslateError(FallbackReason.LOCAL_VALIDATION_FAILED, f"公共牌 {ctx.board!r} 不是 3 张")
    return {
        "board": ctx.board,
        "pot_type": spot.pot_type,
        "positions": spot.positions,
        "preflop_pack": choose_preflop_pack(ctx, short_threshold_bb),
    }


# ---------- 节点匹配 ----------

def _parse_step(step: str) -> Tuple[str, Optional[float]]:
    """'BET_8' → ('BET', 8.0)；'CHECK' → ('CHECK', None)。"""
    kind, _, amount = step.partition("_")
    return kind, (float(amount) if amount else None)


def _children(nodes: Sequence[Dict[str, Any]], path: str) -> List[Tuple[str, str, Optional[float]]]:
    prefix = path + "/"
    out = []
    for n in nodes:
        name = n.get("node", "")
        if name.startswith(prefix) and "/" not in name[len(prefix):]:
            kind, amount = _parse_step(name[len(prefix):])
            out.append((name, kind, amount))
    return out


def node_path(ctx: DecisionContext, nodes: Sequence[Dict[str, Any]], tree_pot: float) -> str:
    """本街 hero 之前的行动 → hero 所在节点名。找不到对应节点时抛 TranslateError(CACHE_MISS)。"""
    real_pot = street_start_pot(ctx)
    committed: Dict[str, float] = {}
    real_bet = 0.0      # 牌桌本街当前注额
    tree_bet = 0.0      # 模型本街当前注额
    tree_committed = 0.0  # 模型里两人本街投入之和
    path = "root"

    for a in ctx.street_actions():
        before = committed.get(a.position, 0.0)
        total = commit_total(a, before)
        children = _children(nodes, path)
        if a.action == "check":
            want = [c for c in children if c[1] == "CHECK"]
        elif a.action == "fold":
            raise TranslateError(FallbackReason.LOCAL_VALIDATION_FAILED, f"{a.position} 已弃牌")
        elif total > real_bet + 1e-9 and (a.action in AGGRESSIVE):
            kind = "BET" if real_bet == 0 else "RAISE"
            real_size = _sizing(total, real_bet, real_pot + sum(committed.values()))
            cands = [c for c in children if c[1] == kind]
            if not cands:
                raise TranslateError(FallbackReason.CACHE_MISS, f"{path} 之后没有 {kind} 节点")
            want = [min(cands, key=lambda c: abs(_sizing(c[2], tree_bet, tree_pot + tree_committed) - real_size))]
            tree_committed += want[0][2]  # 树里只有一次加注，加注者之前本街投入为 0
            tree_bet = want[0][2]
        else:  # 跟注后本街结束，不会再轮到 hero
            raise TranslateError(FallbackReason.LOCAL_VALIDATION_FAILED, f"{a.position} {a.action} 后本街应已结束")
        if not want:
            raise TranslateError(FallbackReason.CACHE_MISS, f"{path} 之后没有 {a.action} 节点")
        path = want[0][0]
        committed[a.position] = total
        real_bet = max(real_bet, total)

    if not any(n.get("node") == path and n.get("is_hero") for n in nodes):
        raise TranslateError(FallbackReason.CACHE_MISS, f"节点 {path} 不是 hero 节点")
    return path


def _sizing(total: float, facing: float, pot_before: float, own: float = 0.0) -> float:
    """下注 / 加注到 total 的尺度。pot_before 是这次行动前的底池（含本街已投入），
    own 是行动者本街已投入。"""
    if facing <= 0:
        return total / pot_before if pot_before > 0 else 0.0
    pot_after_call = pot_before + (facing - own)
    return (total - facing) / pot_after_call if pot_after_call > 0 else 0.0


def action_sizing(ctx: DecisionContext, street: str, index: int) -> Tuple[str, float]:
    """某条街第 index 条行动的类型（bet / raise）和牌桌尺度。"""
    actions = [a for a in ctx.actions if a.street == street]
    committed: Dict[str, float] = {}
    current_bet = 0.0
    for a in actions[:index]:
        committed[a.position] = commit_total(a, committed.get(a.position, 0.0))
        current_bet = max(current_bet, committed[a.position])
    a = actions[index]
    own = committed.get(a.position, 0.0)
    total = commit_total(a, own)
    pot_before = street_start_pot(ctx, street) + sum(committed.values())
    kind = "bet" if current_bet <= 0 else "raise"
    return kind, _sizing(total, current_bet, pot_before, own)


def real_amount(ctx: DecisionContext, sizing_pot: float) -> float:
    """hero 按 sizing_pot 下注 / 加注时，本街加注到的总额（牌桌金额）。"""
    committed, current_bet = street_commitments(ctx.street_actions())
    pot_now = street_start_pot(ctx) + sum(committed.values())
    if current_bet <= 0:
        return sizing_pot * pot_now
    to_call = current_bet - committed.get(ctx.hero_position, 0.0)
    return current_bet + sizing_pot * (pot_now + to_call)
