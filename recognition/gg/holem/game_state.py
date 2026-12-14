from typing import List, Dict, Optional
from dataclasses import dataclass, field
from copy import deepcopy

from recognition.common.enum_common import RoundFlag
from recognition.gg.models.player import Player
from recognition.gg.holem.poker_action_history_util import PokerActionHistory


@dataclass
class GGGameState:
    """GG游戏状态类"""
    # 游戏基本信息
    game_id: str = None
    game_unique_key: str = None
    game_name: str = "GG-Game"
    table_name: str = "GG-Table"
    table_type: str = "six"
    session_id: str = None
    create_by: str = None
    trace_id: str = None
    trace_alias: str = None

    # 游戏进程信息
    current_round: int = 0
    current_player_index: int = 0
    current_dealer: Optional[str] = None ##button
    street_name: str = RoundFlag.PRE_FLOP.value  # 当前阶段

    # 游戏场上信息
    # public_cards: List[str] = field(default_factory=list) ## 公共手牌
    pot: float = 0

    origin_players: List[Dict] = field(default_factory=list)  ## 原始玩家数据
    players: List[Player] = field(default_factory=list)

    ## hero 相关属性
    ## hero的手牌 {"left": {"rank": "10","suit": "D"},"right": {"rank": "9","suit": "H"}}

    hands_json: Dict = field(default_factory=dict)
    hand_cards: List[str] = field(default_factory=list)  ## hero的手牌 ["10D","9H"]
    current_bet: float = 0
    hero_total_bet: float = 0
    my_turn: bool = False
    hero_turn_start_time: Optional[float] = None  # Hero轮到行动的开始时间（时间戳）
    hero_turn_notified_at: List[int] = field(default_factory=list)  # 已通知的秒数列表 [15, 20, 25, 30]
    
    # 同一条街中 hero 决策时的 pot_size 跟踪
    hero_turn_pot_sizes: List[float] = field(default_factory=list)  # 记录同一条街中 hero 每次决策时的 pot_size
    hero_turn_unchanged_pot_notified: bool = False  # 标记是否已发送过 pot 不变的通知
    hero_turn_last_street: Optional[str] = None  # 记录上次 hero 决策时的街道名称

    # 公共牌信息,
    community_cards: List[str] = field(default_factory=list)
    community_cards_json: Dict = field(default_factory=dict)

    flop_cards: List[str] = field(default_factory=list)
    turn_card: List[str] = field(default_factory=list)
    river_card: List[str] = field(default_factory=list)


    # 行动记录
    last_action: Optional[Dict] = None
    round_actions: List[Dict] = field(default_factory=list)

    action_history: List[PokerActionHistory] = field(default_factory=list)

    active_players_position_flag: List[str] = field(default_factory=list)
    active_player_stacks: List[float] = field(default_factory=list)

    def clone(self) -> 'GGGameState':
        """创建当前状态的深拷贝"""
        return deepcopy(self)

    def diff(self, other: 'GGGameState') -> Dict:
        """比较两个状态的差异"""
        differences = {}
        for field_name, field_value in self.__dict__.items():
            other_value = getattr(other, field_name)
            if field_value != other_value:
                differences[field_name] = {
                    'old': other_value,
                    'new': field_value
                }
        return differences
