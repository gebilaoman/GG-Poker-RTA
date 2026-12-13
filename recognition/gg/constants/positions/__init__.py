# -*- coding: utf-8 -*-
"""
玩家位置配置入口文件

使用方式：
- POSITION.TOURNAMENT.has_hands - 8人桌有效玩家位置
- POSITION.SIX_MAX_TABLE.has_hands - 6人桌有效玩家位置
- POSITION.NINE_MAX_TABLE.has_hands - 9人桌有效玩家位置

位置格式: ((x, y, width, height), 'L位置编号')
坐标说明: 从左下开始顺时针排列 L1→L2→...→Ln
"""

from .tournament import TOURNAMENT
from .six_max_table import SIX_MAX_TABLE
from .nine_max_table import NINE_MAX_TABLE


class POSITION:
    """位置配置入口类"""
    
    # 8人桌配置 (锦标赛常用)
    TOURNAMENT = TOURNAMENT
    
    # 6人桌配置
    SIX_MAX_TABLE = SIX_MAX_TABLE
    
    # 9人桌配置
    NINE_MAX_TABLE = NINE_MAX_TABLE
