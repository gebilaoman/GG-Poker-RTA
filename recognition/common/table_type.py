from enum import Enum
from typing import Optional, Tuple
from recognition.gg.actions.game.button_positions import ButtonType
from recognition.gg.constants.positions.six_max_table import SIX_MAX_TABLE


class TableType(Enum):
    """
    一键开局牌桌类型配置枚举。
    将前端请求的 table_type 映射到具体的按钮动作和配置。
    """
    # 体验场
    DEMO = ("demo", ButtonType.JOIN_DEMO_100_200, None, None)
    # 6人桌 0.01/0.02
    NL2_6MAX = ("6max_001_002", ButtonType.JOIN_6MAX_001_002, 18, SIX_MAX_TABLE.game_level_six_001_002)
    # 6人桌 0.02/0.05
    NL5_6MAX = ("6max_002_005", ButtonType.JOIN_6MAX_002_005, 16, SIX_MAX_TABLE.game_level_six_002_005)
    # 6人桌 0.05/0.10
    NL10_6MAX = ("6max_005_01", ButtonType.JOIN_6MAX_005_010, 14, SIX_MAX_TABLE.game_level_six_005_01)
    # 6人桌 0.10/0.25
    NL25_6MAX = ("6max_01_025", ButtonType.JOIN_6MAX_010_025, 12, SIX_MAX_TABLE.game_level_six_01_025)
    # 6人桌 0.25/0.50
    NL50_6MAX = ("6max_025_05", ButtonType.JOIN_6MAX_025_050, 10, SIX_MAX_TABLE.game_level_six_025_05)
    # 6人桌 0.50/1.00
    NL100_6MAX = ("6max_05_1", ButtonType.JOIN_6MAX_050_100, 8, SIX_MAX_TABLE.game_level_six_05_1)
    # 6人桌 1/2
    NL200_6MAX = ("6max_1_2", ButtonType.JOIN_6MAX_1_2, 6, SIX_MAX_TABLE.game_level_six_1_2)
    # 6人桌 2/5
    NL500_6MAX = ("6max_2_5", ButtonType.JOIN_6MAX_2_5, 4, SIX_MAX_TABLE.game_level_six_2_5)
    # 6人桌 5/10
    NL1000_6MAX = ("6max_5_10", ButtonType.JOIN_6MAX_5_10, 2, SIX_MAX_TABLE.game_level_six_5_10)
    # 6人桌 10/20
    NL2000_6MAX = ("6max_10_20", ButtonType.JOIN_6MAX_10_20, 0, SIX_MAX_TABLE.game_level_six_10_20)

    def __init__(self, key: str, action_type: ButtonType, down_key_count: Optional[int], 
                 level_region: Optional[Tuple[int, int, int, int]]):
        self.key = key
        self.action_type = action_type
        self.down_key_count = down_key_count
        self.level_region = level_region

    @classmethod
    def get_by_key(cls, key: str) -> Optional["TableType"]:
        """
        根据请求key获取对应的配置枚举
        """
        for item in cls:
            if item.key == key:
                return item
        return None

    @classmethod
    def get_down_key_count_by_key(cls, key: str) -> Optional[int]:
        """
        根据请求key获取对应的down_key_count
        """
        item = cls.get_by_key(key)
        return item.down_key_count if item else None

    @classmethod
    def get_level_region_by_key(cls, key: str) -> Optional[Tuple[int, int, int, int]]:
        """
        根据请求key获取对应的level_region
        """
        item = cls.get_by_key(key)
        return item.level_region if item else None