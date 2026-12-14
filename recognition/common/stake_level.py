from enum import Enum


class StakeLevel(Enum):
    """
    Enumeration for stake levels in a poker game.
    Each member represents a table level with its small and big blinds.
    """
    SIX_MAX_001_002 = ("6人桌 0.01/0.02", "6max_001_002", 0.01, 0.02, 0.5, 1.0)
    SIX_MAX_002_005 = ("6人桌 0.02/0.05", "6max_002_005", 0.02, 0.05, 0.4, 1.0)
    SIX_MAX_005_010 = ("6人桌 0.05/0.10", "6max_005_01", 0.05, 0.10, 0.5, 1.0)
    SIX_MAX_01_025 = ("6人桌 0.10/0.25", "6max_010_025", 0.10, 0.25, 0.5, 1.0)
    SIX_MAX_025_05 = ("6人桌 0.25/0.50", "6max_025_05", 0.25, 0.50, 0.5, 1.0)
    SIX_MAX_05_1 = ("6人桌 0.50/1", "6max_05_1", 0.50, 1.00, 0.5, 1.0)
    SIX_MAX_1_2 = ("6人桌 1/2", "6max_1_2", 1.0, 2.0, 0.5, 1.0)
    SIX_MAX_2_5 = ("6人桌 2/5", "6max_2_5", 2.0, 5.0, 0.4, 1.0)
    SIX_MAX_5_10 = ("6人桌 5/10", "6max_5_10", 5.0, 10.0, 0.5, 1.0)
    SIX_MAX_10_20 = ("6人桌 10/20", "6max_10_20", 10.0, 20.0, 0.5, 1.0)

    def __init__(self, chinese_name: str, level_str: str, small_blind_stake: float, big_blind_stake: float,
                 small_blind: float, big_blind: float):
        self.chinese_name = chinese_name
        self.level_str = level_str
        self.small_blind_stake = small_blind_stake
        self.big_blind_stake = big_blind_stake
        self.small_blind = small_blind
        self.big_blind = big_blind
        self.standard_pot = small_blind + big_blind

    @classmethod
    def get_by_level_str(cls, level_str: str) -> "StakeLevel":
        """
        Get a StakeLevel member by its string representation (e.g., "6max_001_002" or "0.01/0.02").

        :param level_str: The string representation of the stake level.
        :return: The corresponding StakeLevel member.
        :raises ValueError: if no matching stake level is found.
        """
        for item in cls:
            # 1. 匹配 ID 标识符 (如 "6max_001_002")
            if item.level_str == level_str:
                return item
            
            # 2. 匹配中文名称中的数值部分 (如从 "6人桌 0.01/0.02" 中匹配 "0.01/0.02")
            if level_str in item.chinese_name:
                return item
                
        raise ValueError(f"Invalid stake level string: {level_str}")


__all__ = ["StakeLevel"]
