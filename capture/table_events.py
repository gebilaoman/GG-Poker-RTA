"""牌桌弹窗和按钮：帧比较结果里的区域事件。

有区域事件的帧不交给识别处理（截图循环把 should_send 设为 False），只点击对应按钮：

- emoji：点表情入口，再点 boxing 表情。
- i_back（留座离桌）：正常时点"我回来了"；关闭模式下点"离开牌桌"，并停止捕获。
- negociation（协商）：有"是"按钮点同意；有选择按钮选发两次牌；都没有也点同意。
- insurance（保险）：点拒绝。
- gg_care：点关闭。
- deal_card（发牌按钮）：等 2.1 秒再点；关闭模式下不点。
- straddle（盲抓弹窗）：取消盲抓勾选，开始换桌（capture/table_switch.py）。
  start_table_switch 为 None 时（换桌关闭）不处理盲抓，这帧照常交给识别。

一帧里有多个区域事件时，按比较结果里的顺序全部处理。
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Awaitable, Callable, Dict, List, Mapping, Optional, Tuple

logger = logging.getLogger(__name__)

EMOJI = "emoji"
I_BACK = "i_back"
NEGOCIATION = "negociation"
INSURANCE = "insurance"
GG_CARE = "gg_care"
DEAL_CARD = "deal_card"
STRADDLE = "straddle"

DEAL_CARD_DELAY_S = 2.1

TapFn = Callable[[List[str], str], Awaitable[bool]]
NegotiationFn = Callable[[], Tuple[bool, bool]]


async def handle_region_events(details: Mapping[str, Any], state: Any, tap: TapFn,
                               negotiation_buttons: NegotiationFn,
                               start_table_switch: Optional[Callable[[], Awaitable[None]]],
                               sleep: Callable[[float], Awaitable[None]] = asyncio.sleep) -> bool:
    """处理区域事件。返回 True 表示这帧有区域事件，不交给识别处理。

    tap(按钮名列表, 日志标签)：依次点击按钮，返回是否成功。
    negotiation_buttons()：返回 (有"是"按钮, 有选择按钮)。
    start_table_switch()：取消盲抓勾选并挂上换桌任务（已经在换桌时什么都不做）。
    """
    tid = getattr(state, "trace_id", "")
    handled = False
    for region_type in (details or {}):
        if region_type == EMOJI:
            handled = True
            logger.info(f"[{tid}] 检测到 EMOJI 区域，触发 boxing")
            await tap(["boxing_entry", "boxing_confirm"], "boxing")

        elif region_type == I_BACK:
            handled = True
            if state.is_closing_mode:
                await tap(["i_back_leave"], "离开牌桌")
                state.is_capturing = False
                logger.info(f"[{tid}] 留座离桌（关闭模式）：点离开牌桌，停止捕获")
            else:
                logger.info(f"[{tid}] 留座离桌：点我回来了")
                await tap(["i_back"], "我回来了")

        elif region_type == NEGOCIATION:
            handled = True
            try:
                has_confirm, has_choice = negotiation_buttons()
                if has_confirm:
                    logger.info(f"[{tid}] 协商：有确认按钮，点同意")
                    await tap(["hero_agree_negotiation"], "同意协商")
                elif has_choice:
                    logger.info(f"[{tid}] 协商：有选择按钮，选发两次牌")
                    await tap(["hero_negotiation_choice_two_hands"], "协商发两次牌")
                else:
                    logger.warning(f"[{tid}] 协商区域有变化，但没匹配到确认或选择按钮，点同意")
                    await tap(["hero_agree_negotiation"], "同意协商")
            except Exception as e:
                logger.error(f"[{tid}] 处理协商出错: {e}")

        elif region_type == INSURANCE:
            handled = True
            logger.info(f"[{tid}] 检测到保险，点拒绝")
            await tap(["insurance_reject"], "拒绝保险")

        elif region_type == GG_CARE:
            handled = True
            logger.info(f"[{tid}] 检测到 GG Care 弹窗，点关闭")
            await tap(["gg_care_close"], "关闭 GG Care")

        elif region_type == DEAL_CARD:
            handled = True
            if state.is_closing_mode:
                logger.info(f"[{tid}] 检测到发牌按钮，关闭模式下不点")
            else:
                await sleep(DEAL_CARD_DELAY_S)
                logger.info(f"[{tid}] 检测到发牌按钮，点发牌")
                await tap(["deal_card"], "发牌")

        elif region_type == STRADDLE and start_table_switch is not None:
            handled = True
            try:
                await start_table_switch()
            except Exception as e:
                logger.error(f"[{tid}] 处理盲抓出错: {e}")
    return handled
