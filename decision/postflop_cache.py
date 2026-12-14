"""turn / river：持久翻后缓存（/v1/gto/postflop/cache/query）。

缓存树从 flop 根开始，一步一步导航：
- 根（board + pot_type + positions）：扣 1 次 cache 配额。
- 普通节点：用上一步返回的子节点 token 读取，免费。
- 每条街结束是 chance 节点：用它的 token 加 turn_card / river_card 选牌，各扣 1 次。

和 flop 树一样，缓存树的下注尺寸是固定模型，牌桌上的下注按底池比例匹配最接近的子节点。
先用免费的 coverage 接口确认有这个根，再付费查询。
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from decision.context import ActionRecord, DecisionContext
from decision.fallback import FallbackReason
from decision.postflop import PostflopSpot, action_sizing
from decision.translator import ALLIN_ACTIONS, TranslateError

QUERY_PATH = "/v1/gto/postflop/cache/query"
COVERAGE_PATH = "/v1/gto/postflop/cache/coverage"

STREETS = ("flop", "turn", "river")
CARD_FIELD = {"turn": "turn_card", "river": "river_card"}

# request(body, paid) → 响应 JSON；出错抛 ApiError
Request = Callable[[Dict[str, Any], bool], Dict[str, Any]]


def root_request(ctx: DecisionContext, spot: PostflopSpot, pack: str) -> Dict[str, Any]:
    return {
        "board": ctx.board[:6],
        "pot_type": spot.pot_type,
        "positions": spot.positions,
        "preflop_pack": pack,
        "hole_cards": ctx.hole_cards,
    }


def is_covered(items: List[Dict[str, Any]], spot: PostflopSpot, pack: str) -> bool:
    """coverage 列表里有没有这个底池类型和位置组合（不看 hero）。"""
    want = {k: v for k, v in spot.positions.items() if k != "hero"}
    for item in items:
        got = {k: v for k, v in (item.get("positions") or {}).items() if k != "hero"}
        if item.get("pot_type") == spot.pot_type and got == want and item.get("preflop_pack", pack) == pack:
            return True
    return False


def match_child(children: List[Dict[str, Any]], ctx: DecisionContext, street: str, index: int,
                a: ActionRecord) -> Dict[str, Any]:
    if a.action in ("check", "call"):
        want = [c for c in children if c.get("action") == a.action]
    elif a.action == "fold":
        raise TranslateError(FallbackReason.LOCAL_VALIDATION_FAILED, f"{a.position} 已弃牌")
    else:
        kind, size = action_sizing(ctx, street, index)
        cands = [c for c in children if c.get("action") == kind]
        if a.action in ALLIN_ACTIONS and any(c.get("allin") for c in cands):
            want = [c for c in cands if c.get("allin")]
        else:
            sized = [c for c in cands if c.get("sizing_pot") is not None and not c.get("allin")] or cands
            want = sorted(sized, key=lambda c: abs(float(c.get("sizing_pot") or 0) - size))[:1]
    if not want:
        raise TranslateError(FallbackReason.CACHE_MISS, f"{street} {a.position} {a.action} 没有对应节点")
    child = want[0]
    if not child.get("cached") or not child.get("token"):
        raise TranslateError(FallbackReason.CACHE_MISS, f"节点 {child.get('node')} 没有缓存")
    return child


def walk_to_hero(ctx: DecisionContext, root: Dict[str, Any], request: Request) -> Dict[str, Any]:
    """从根走到 hero 当前的节点，返回带 strategy 的节点响应。"""
    node: Optional[Dict[str, Any]] = root
    pending: Optional[Dict[str, Any]] = None  # 已选中、还没读取的子节点
    board_cards = [ctx.board[i:i + 2] for i in range(0, len(ctx.board), 2)]

    for s_index, street in enumerate(STREETS):
        if s_index > 0:
            if pending is None:
                raise TranslateError(FallbackReason.CACHE_MISS, f"{street} 之前的街没有结束")
            card = board_cards[2 + s_index]
            node = request({"node": pending["token"], CARD_FIELD[street]: card,
                            "hole_cards": ctx.hole_cards}, True)
            pending = None
        actions = [a for a in ctx.actions if a.street == street]
        for i, a in enumerate(actions):
            if pending is not None:
                node = request({"node": pending["token"]}, False)
            pending = match_child(node.get("children") or [], ctx, street, i, a)
        if street == ctx.street:
            break

    if pending is not None:
        node = request({"node": pending["token"], "hole_cards": ctx.hole_cards}, False)
    if not node or not node.get("is_hero"):
        raise TranslateError(FallbackReason.CACHE_MISS, f"节点 {node.get('node') if node else None} 不是 hero 节点")
    return node
