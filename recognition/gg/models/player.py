from pydantic import BaseModel
from typing import Dict, Optional, List, Union
from datetime import datetime
from enum import Enum


class RecognitionStatus(Enum):
    NO_NEED = "no_need"        # 无需识别
    WAITING = "waiting"        # 等待识别
    COMPLETED = "completed"    # 完成识别


class AllowAction(BaseModel):
    model_config = {"extra": "forbid"}
    
    can_check_or_call: bool
    can_fold: bool
    can_raise: bool
    check_or_call_bet: float
    raise_min_bet: float


class BetHistory(BaseModel):
    preflop: List[float]
    flop: List[float]
    turn: List[float]
    river: List[float]


class Player(BaseModel):
    all_in: bool
    allow_action: AllowAction
    bet_amount: Optional[float]
    bet_history: BetHistory
    chips: str
    hand_strength: Optional[float]
    has_bet: bool
    has_hands: bool
    has_win: bool
    initial_amount: str
    is_dealer: bool
    is_r: bool
    name: str
    original_chips: str
    player_index: int
    position: str
    position_flag: str
    total_bet: float
    unit: str
    cards_recognition_status: RecognitionStatus = RecognitionStatus.NO_NEED  # 手牌识别状态
    chips_recognition_status: RecognitionStatus = RecognitionStatus.NO_NEED  # 筹码识别状态
