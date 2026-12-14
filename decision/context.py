"""决策上下文：从单帧处理结果（result_json）中取出决策需要的数据。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

POSITIONS = ("SB", "BB", "UTG", "MP", "CO", "BTN")
STREETS = ("preflop", "flop", "turn", "river")


@dataclass(frozen=True)
class ActionRecord:
    """一条行动记录，格式和 action_history_detail.update_action_history 相同。

    amount：blind / straddle / call 是本次新投入的金额；raise / all_in 是本街累计总额。
    """

    street: str
    position: str
    action: str
    amount: float
    stack: Optional[float]
    pot_size: Optional[float]
    original_action: Optional[str] = None


@dataclass(frozen=True)
class DecisionContext:
    trace_id: str
    game_id: str
    street: str
    hero_position: str
    hole_cards: str                       # 例如 "Qc3h"
    board: str                            # 例如 "3h3cQc"，preflop 为空
    actions: Tuple[ActionRecord, ...]
    seated_positions: Tuple[str, ...]     # 本手入座的位置
    active_positions: Tuple[str, ...]     # 仍持有手牌的位置
    init_stacks_bb: Dict[str, float] = field(default_factory=dict)
    stacks_bb: Dict[str, float] = field(default_factory=dict)

    @property
    def table_size(self) -> int:
        return len(self.seated_positions)

    def street_actions(self) -> Tuple[ActionRecord, ...]:
        return tuple(a for a in self.actions if a.street == self.street)

    @property
    def to_call_bb(self) -> float:
        """hero 还要跟注的金额。"""
        committed, current_bet = street_commitments(self.street_actions())
        return max(0.0, current_bet - committed.get(self.hero_position, 0.0))

    @property
    def min_raise_to_bb(self) -> float:
        """本街最小加注到的总额：当前注额 + 本街最大加注幅度（至少 1BB）。"""
        committed: Dict[str, float] = {}
        current_bet = 0.0
        raise_size = 1.0
        for a in self.street_actions():
            total = commit_total(a, committed.get(a.position, 0.0))
            committed[a.position] = total
            if total > current_bet:
                raise_size = max(raise_size, total - current_bet)
                current_bet = total
        return current_bet + raise_size

    @property
    def max_raise_to_bb(self) -> Optional[float]:
        """hero 全下时本街累计的总额。识别不到筹码时返回 None。"""
        stack = self.stacks_bb.get(self.hero_position)
        if stack is None or stack >= 999:
            return None
        committed, _ = street_commitments(self.street_actions())
        return committed.get(self.hero_position, 0.0) + stack

    @property
    def can_check(self) -> bool:
        return self.to_call_bb <= 1e-9

    @property
    def decision_key(self) -> Tuple[str, str, int]:
        """同一个决策点的标识：牌局、街、行动条数。"""
        return (self.game_id, self.street, len(self.actions))


@dataclass(frozen=True)
class Decision:
    action: str                           # fold / check / call / bet / raise
    amount_bb: Optional[float] = None     # bet / raise：加注到的总额（BB）
    allin: bool = False
    source: str = "pokerai"               # pokerai / fallback
    fallback_reason: Optional[str] = None
    detail: str = ""
    strategy: Tuple[Dict[str, Any], ...] = ()
    seed: Optional[int] = None


def street_commitments(actions) -> Tuple[Dict[str, float], float]:
    """一条街内各位置的累计投入，以及当前注额。"""
    committed: Dict[str, float] = {}
    current_bet = 0.0
    for a in actions:
        total = commit_total(a, committed.get(a.position, 0.0))
        committed[a.position] = total
        current_bet = max(current_bet, total)
    return committed, current_bet


def commit_total(a: ActionRecord, before: float) -> float:
    """这条行动之后，该位置本街的累计投入。"""
    if a.action in ("blind", "straddle", "call"):
        return before + a.amount
    if a.action in ("raise", "all_in", "legal allin", "illegal allin"):
        return max(before, a.amount)
    return before


def _card(text: Any) -> str:
    """'Qc' / 'QC' / '10c' → 'Qc'。不是有效牌返回空字符串。"""
    s = str(text or "").strip()
    if len(s) == 3 and s[:2] == "10":
        s = "T" + s[2]
    if len(s) != 2:
        return ""
    rank, suit = s[0].upper(), s[1].lower()
    if rank not in "23456789TJQKA" or suit not in "cdhs":
        return ""
    return rank + suit


def _cards(items: Any) -> str:
    cards = [_card(c) for c in (items or [])]
    if not cards or any(not c for c in cards):
        return ""
    return "".join(cards)


def is_hero_turn(result: Dict[str, Any]) -> bool:
    return bool(result.get("hero_my_turn")) and not result.get("error")


def context_from_result(result: Dict[str, Any], trace_id: str = "") -> Optional[DecisionContext]:
    """单帧处理结果 → DecisionContext。不是 hero 行动的帧返回 None。"""
    if not is_hero_turn(result):
        return None
    detail = result.get("action_history_detail") or {}
    inner = result.get("result") or {}
    street = detail.get("current_round_flag") or result.get("current_round_flag") or ""

    actions = tuple(
        ActionRecord(
            street=a.get("street"),
            position=a.get("position"),
            action=a.get("action"),
            amount=float(a.get("amount") or 0),
            stack=a.get("stack"),
            pot_size=a.get("pot_size"),
            original_action=a.get("original_action"),
        )
        for a in detail.get("update_action_history") or []
    )

    init_stacks: Dict[str, float] = {}
    stacks: Dict[str, float] = {}
    active: List[str] = []
    for p in inner.get("players") or []:
        flag = p.get("position_flag")
        if not flag:
            continue
        if p.get("init_chips") is not None:
            init_stacks[flag] = float(p["init_chips"])
        if p.get("chips") is not None:
            stacks[flag] = float(p["chips"])
        if p.get("has_hands"):
            active.append(flag)

    return DecisionContext(
        trace_id=trace_id,
        game_id=str(result.get("game_id") or ""),
        street=street,
        hero_position=detail.get("hero_player_position_flag") or "",
        hole_cards=_cards(inner.get("hero_hands")) if len(inner.get("hero_hands") or []) == 2 else "",
        board=_cards(inner.get("community_cards")),
        actions=actions,
        seated_positions=tuple(inner.get("init_active_players_position_flag") or ()),
        active_positions=tuple(active),
        init_stacks_bb=init_stacks,
        stacks_bb=stacks,
    )
