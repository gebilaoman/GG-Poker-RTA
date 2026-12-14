"""决策测试用的单帧处理结果（只保留决策用到的字段）。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


def act(position: str, action: str, amount: float, stack: float, pot: float,
        street: str = "preflop", original: Optional[str] = None) -> Dict[str, Any]:
    return {"street": street, "position": position, "action": action, "original_action": original,
            "amount": amount, "stack": stack, "pot_size": pot, "is_legal_raise": None}


def player(flag: str, init_chips: float, chips: float, has_hands: bool = True) -> Dict[str, Any]:
    return {"position_flag": flag, "init_chips": init_chips, "chips": chips, "has_hands": has_hands}


def result(hero: str, history: List[Dict[str, Any]], players: List[Dict[str, Any]],
           hands=("Qc", "3h"), board=(), street: str = "preflop", game_id: str = "1",
           my_turn: bool = True) -> Dict[str, Any]:
    return {
        "game_id": game_id,
        "hero_my_turn": my_turn,
        "current_round_flag": street,
        "action_history_detail": {
            "current_round_flag": street,
            "hero_player_position_flag": hero,
            "update_action_history": history,
        },
        "result": {
            "hero_hands": list(hands),
            "community_cards": list(board),
            "init_active_players_position_flag": [p["position_flag"] for p in players],
            "players": players,
        },
    }


SIX = ["SB", "BB", "UTG", "MP", "CO", "BTN"]


def six_max(hero: str, history, stack: float = 100.0, **kw) -> Dict[str, Any]:
    return result(hero, history, [player(f, stack, stack) for f in SIX], **kw)


BLINDS = [act("SB", "blind", 0.5, 99.5, 0.5), act("BB", "blind", 1.0, 99.0, 1.5)]
