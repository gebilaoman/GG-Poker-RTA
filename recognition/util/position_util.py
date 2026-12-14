from typing import Dict, List
from recognition.common.enum_common import PositionFlag
from recognition.context.context import context


def get_player_position_by_L(position: str, player_nums=6) -> str:
    position_map_6 = {
        'L1': 'player-bottom-left',
        'L2': 'player-top-left',
        'L3': 'player-top-center',
        'L4': 'player-top-right',
        'L5': 'player-bottom-right',
        'L6': 'player-bottom-center',
    }
    position_ma8 = {
        'L1': 'player-bottom-left',  # 左下
        'L2': 'player-middle-left',  # 左中
        'L3': 'player-top-left',  # 左上
        'L4': 'player-top-center',  # 上中
        'L5': 'player-top-right',  # 右上
        'L6': 'player-middle-right',  # 右中
        'L7': 'player-bottom-right',  # 右下
        'L8': 'player-bottom-center',  # 下中(Hero位置)
    }
    if player_nums == 6:
        position_map = position_map_6
    else:  # 8 players
        position_map = position_ma8

    return position_map.get(position, None)


def get_position_flag_by_index(index: int, player_nums=None) -> str:
    if not player_nums:
        player_nums = context.ggconf.players
    """
    Get position flag based on index relative to dealer
    
    Args:
        index (int): Player index relative to dealer
        
    Returns:
        str: Position flag value
    """
    position_flags_9 = {
        0: PositionFlag.SB.value,
        1: PositionFlag.BB.value,
        2: PositionFlag.UTG.value,
        3: PositionFlag.UTG_PLUS_1.value,
        4: PositionFlag.UTG_PLUS_2.value,
        5: PositionFlag.MP.value,
        6: PositionFlag.MP_PLUS_1.value,
        7: PositionFlag.CO.value,
        8: PositionFlag.BTN.value,
    }

    position_flags_6 = {
        0: PositionFlag.SB.value,
        1: PositionFlag.BB.value,
        2: PositionFlag.UTG.value,
        3: PositionFlag.MP.value,
        4: PositionFlag.CO.value,
        5: PositionFlag.BTN.value,
    }

    if player_nums == 9:
        return position_flags_9.get(index, '')
    else:  # 6 players
        return position_flags_6.get(index, '')
