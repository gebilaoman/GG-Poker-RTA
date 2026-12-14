from enum import Enum


# Define an enumeration for action types
class ActionType(Enum):
    SMALL_BLIND = 'small_blind'  # 小盲注
    BIG_BLIND = 'big_blind'  # 大盲注
    STRADDLE = 'straddle'  # 盲抓 https://help.ggpoker.be/en-US/article/Straddle-What-is-a-Straddle
    BET = 'raise'  # 下注
    CHECK = 'check'  # 过牌
    FOLD = 'fold'  # 弃牌
    RAISE = 'raise'  # 加注,比当前下注金额更高的下注。
    CALL = 'call'  # 跟注，跟上当前最大下注金额。
    ALL_IN = 'all_in'  # 全下，玩家将所有剩余筹码投入底池。
    WIN = 'win'  # 胜出，玩家获得 pot 的部分或全部。
    SHOW = 'show'  # 摊牌，玩家展示手牌
    RETURNED = 'returned'  # 摊牌，玩家展示手牌
    ERROR = 'error'  # 错误，无法识别的动作


# 定义一个枚举类来表示德州扑克中的不同轮次标志
class RoundFlag(Enum):
    # 底注轮次，玩家下底注
    BLIND = 'preflop'#'blind'
    # 洗牌后发给玩家两张底牌，但其他玩家不可见
    PRE_FLOP = 'preflop'
    # 发放前三张公共牌
    FLOP = 'flop'
    # 发放第四张公共牌
    TURN = 'turn'
    # 发放第五张也是最后一张公共牌
    RIVER = 'river'
    # 玩家结束游戏，游戏结束
    WINNER = 'winner'


# Define an enumeration for player positions
class PositionFlag(Enum):
    BTN = 'BTN'  # Button (庄家)
    SB = 'SB'  # Small Blind (小盲)
    BB = 'BB'  # Big Blind (大盲)
    UTG = 'UTG'  # Under the Gun (第一个行动的玩家)
    UTG_PLUS_1 = 'UTG1'  # Under the Gun +1（枪口：适用于9人桌）
    MP = 'MP'  # Middle Position (中间位置)
    CO = 'CO'  # Cutoff (庄家前一位)
    
    ## 8人桌 ['SB', 'BB', 'UTG', 'UTG1', 'LJ', 'HJ', 'CO', 'BTN']
    LJ = 'LJ'  # Lojack (枪口：适用于8人桌)
    HJ = 'HJ'  # High Jack (枪口：适用于8人桌)
    
    ## 9人桌 ['SB', 'BB', 'UTG', 'UTG1', 'UTG2', 'MP', 'MP+1', 'CO', 'BTN']
    MP_PLUS_1 = 'MP+1'  # Middle Position +1 (适用于9人桌)
    UTG_PLUS_2 = 'UTG2'  # Under the Gun +2 (枪口：适用于9人桌)


# Define an enumeration for hero action comparison results
class ComparisonResult(Enum):
    PERFECT_MATCH = 'matched'  # 完全匹配
    MISMATCH = 'mismatch'  # 完全不匹配
    FLOW_MISSING = 'flow缺失'  # Flow表中缺失该记录
    HAND_MISSING = 'hand缺失'  # Hand记录中缺失该记录
    OTHER = '其他'  # 其他情况
