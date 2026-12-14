from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from enum import Enum

class RegionType(Enum):
    CARDS = "cards"
    POT = "pot"
    BET_AREA = "bet-area"
    PLAYER_CHIPS = "players_chips"
    WIN = "win"  # 新增win区域类型
    HANDS = "hands"  # 新增hands区域类型
    BLIND = "blind"  # 新增blind区域类型
    BAD_BEAT = "bad-beat"  # 新增bad-beat区域类型
    INSURANCE = "insurance"  # 新增insurance区域类型
    I_BACK = "i_back"  # 新增i_back区域类型
    TABLE_BUTTON = "table-button"  # 新增table-button区域类型，用于桌面操作按钮
    NEGOCIATION = "negociation"  # 新增negociation区域类型，用于谈判
    EMOJI = "emoji"  # 新增emoji区域类型，用于表情检测
    MASK_ANIMATION = "mask_animation"  # 新增mask_animation区域类型，用于遮罩动画检测
    GG_CARE = "gg_care"  # 新增gg_care区域类型，用于GGCare弹窗检测
    VMOS_CLARITY = "vmos_clarity"
    STRADDLE = "straddle"  # 新增straddle区域类型，用于straddle（盲抓）弹窗检测
    DEAL_CARD = "deal_card"  # 新增deal_card区域类型，用于发牌按钮检测

@dataclass
class RegionConfig:
    name: str
    coordinates: List[float]  # [x, y, width, height]

@dataclass
class ComparisonResult:
    is_different: bool
    reason: str
    region_type: RegionType
    details: Optional[List[str]] = None
    should_save_image: bool = False

@dataclass
class ImageComparisonConfig:
    regions: Dict[RegionType, List[RegionConfig]] 