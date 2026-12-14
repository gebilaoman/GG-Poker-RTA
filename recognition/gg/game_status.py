from enum import Enum


class GameStatus(Enum):
    """游戏状态枚举"""
    WAITING = "waiting"  # 等待开始
    RUNNING = "running"  # 进行中
    PAUSED = "paused"  # 暂停
    FINISHED = "finished"  # 已结束
