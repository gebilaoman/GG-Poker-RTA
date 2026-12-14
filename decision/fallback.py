"""兜底：拿不到策略时的动作和原因。

兜底动作：能 check 就 check，否则 fold。
"""

from __future__ import annotations

from enum import Enum

from decision.context import Decision, DecisionContext


class FallbackReason(str, Enum):
    MULTIWAY = "MULTIWAY"                       # 多人底池
    HEADS_UP_TABLE = "HEADS_UP_TABLE"           # 本手只有两人入座
    STRADDLE = "STRADDLE"                       # 有盲抓
    UNSUPPORTED_POT_TYPE = "UNSUPPORTED_POT_TYPE"
    UNSUPPORTED_STREET = "UNSUPPORTED_STREET"   # 这条街还没有接入
    UNSUPPORTED_POSITION = "UNSUPPORTED_POSITION"
    LOCAL_VALIDATION_FAILED = "LOCAL_VALIDATION_FAILED"
    NO_API_KEY = "NO_API_KEY"
    API_AUTH = "API_AUTH"                       # 401 / 403
    API_400 = "API_400"
    API_TIMEOUT = "API_TIMEOUT"
    API_QUOTA = "API_QUOTA"
    API_BUSY = "API_BUSY"                       # 429 busy / 5xx
    API_ERROR = "API_ERROR"                     # 其他网络错误或响应无法解析
    CACHE_MISS = "CACHE_MISS"                   # 404：没有这个局面的数据
    EMPTY_STRATEGY = "EMPTY_STRATEGY"
    NO_HERO_CARDS = "NO_HERO_CARDS"


def fallback_decision(ctx: DecisionContext, reason: FallbackReason, detail: str = "") -> Decision:
    action = "check" if ctx.can_check else "fold"
    return Decision(action=action, amount_bb=None, source="fallback",
                    fallback_reason=reason.value, detail=detail)
