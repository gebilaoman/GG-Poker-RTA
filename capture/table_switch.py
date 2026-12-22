"""盲抓换桌：截图循环每帧调用一次的状态机。

流程：
1. 发现盲抓（外部触发） -> CLICK_PAUSE
2. 点击离桌，允许继续打完当前这手 -> WAIT_FOR_END_OF_HAND
3. 出现发牌按钮，说明离桌成功 -> OPEN_TOOLBAR
4. 等出现"更换牌桌"文字 -> WAIT_FOR_SWITCH_MENU
5. 点击更换牌桌，检查是否变蓝 -> CLICK_SWITCH_TABLE / VERIFY_SWITCH_BLUE
6. 向下滑动 3 次 -> SWIPE_DOWN
7. 出现发牌按钮（持续 0.5 秒），点击发牌 -> WAIT_NEW_TABLE_DEAL
8. 结束 -> FINISHED（失败 -> FAILED）

process_frame 返回 True 表示这帧被任务占用，截图循环不做比较、不交给识别。
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Awaitable, Callable, Optional

import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)

W, H = 720, 1280

_global_ocr = None


def get_ocr():
    """全局 OCR 实例，避免重复加载。用 lite 模型提高速度。"""
    global _global_ocr
    if _global_ocr is None:
        from cnocr import CnOcr
        _global_ocr = CnOcr(model_name='densenet-lite-fc')
    return _global_ocr


def is_blue(pil_image: Image.Image) -> bool:
    """更换牌桌的选中标记（238, 814）是否是蓝色。"""
    x, y, w, h = 238, 814, 3, 3
    width_px, height_px = pil_image.size
    x = min(x, width_px - w)
    y = min(y, height_px - h)
    arr = np.array(pil_image.crop((x, y, x + w, y + h)).convert('RGB'))
    r_mean, g_mean, b_mean = (float(np.mean(arr[:, :, i])) for i in range(3))
    return b_mean > 120 and b_mean > r_mean * 1.2 and b_mean > g_mean * 1.2


def has_switch_menu_text(ocr, pil_image: Image.Image) -> bool:
    """屏幕下半部分有没有"更换牌桌"字样。"""
    w_px, h_px = pil_image.size
    ocr_res = ocr.ocr(pil_image.crop((0, int(h_px * 0.5), w_px, h_px)))
    if not ocr_res:
        return False
    text = "".join(item['text'] for item in ocr_res)
    lower = text.lower()
    return (any(kw in text for kw in ["更换", "牌桌"]) or "move table" in lower or "movetable" in lower
            or "switch" in lower or "table" in lower)


class TableSwitchTask:
    def __init__(self, trace_id: str, pad_code: str, client: Any,
                 deal_shown: Optional[Callable[[Image.Image], bool]] = None,
                 menu_shown: Optional[Callable[[Image.Image], bool]] = None,
                 clock: Callable[[], float] = time.time,
                 sleep: Callable[[float], Awaitable[None]] = asyncio.sleep) -> None:
        self.trace_id = trace_id
        self.pad_code = pad_code
        self.client = client
        self._clock = clock
        self._sleep = sleep
        if deal_shown is None or menu_shown is None:
            from recognition.gg.holem.community_cards_util import is_deal_card_button_shown_by_image
            ocr = get_ocr()
            deal_shown = deal_shown or (lambda img: is_deal_card_button_shown_by_image(ocr, img))
            menu_shown = menu_shown or (lambda img: has_switch_menu_text(ocr, img))
        self._deal_shown = deal_shown
        self._menu_shown = menu_shown

        self.state = "CLICK_PAUSE"
        self.wait_start_time = clock()
        self.finish_time: Optional[float] = None  # 任务结束时间，截图循环用来算冷却
        self.step_delay_until = 0.0
        self._deal_confirm_start = 0.0  # 发牌按钮二次确认计时

    async def _click(self, x: int, y: int) -> None:
        await asyncio.to_thread(self.client.simulate_click, [self.pad_code], x, y, W, H, True)

    async def process_frame(self, pil_image: Image.Image) -> bool:
        now = self._clock()
        if now < self.step_delay_until:
            return True
        tid = self.trace_id
        try:
            if self.state == "CLICK_PAUSE":
                logger.info(f"[{tid}] 换桌：点击离桌 (260, 61)")
                await self._click(260, 61)
                self.state = "WAIT_FOR_END_OF_HAND"
                self.wait_start_time = now
                self.step_delay_until = now + 1.0
                return True

            if self.state == "WAIT_FOR_END_OF_HAND":
                if now - self.wait_start_time > 180:
                    logger.warning(f"[{tid}] 换桌：等这手结束超时，强制进入换桌")
                    self.state = "OPEN_TOOLBAR"
                    return True
                if await asyncio.to_thread(self._deal_shown, pil_image):
                    logger.info(f"[{tid}] 换桌：出现发牌按钮，离桌成功，打开侧边菜单")
                    self.state = "OPEN_TOOLBAR"
                    self.step_delay_until = now + 0.5
                    return True
                return False  # 这手还没结束，照常打牌

            if self.state == "OPEN_TOOLBAR":
                logger.info(f"[{tid}] 换桌：点击打开工具栏 (630, 71)")
                await self._click(630, 71)
                self.state = "WAIT_FOR_SWITCH_MENU"
                self.wait_start_time = now
                self.step_delay_until = now + 1.5
                return True

            if self.state == "WAIT_FOR_SWITCH_MENU":
                if await asyncio.to_thread(self._menu_shown, pil_image):
                    logger.info(f"[{tid}] 换桌：识别到更换牌桌字样，点击换桌")
                    self.state = "CLICK_SWITCH_TABLE"
                elif now - self.wait_start_time > 5:
                    if await asyncio.to_thread(self._deal_shown, pil_image):
                        logger.warning(f"[{tid}] 换桌：等菜单超时，发牌按钮还在，侧边栏没打开，重试")
                        self.state = "OPEN_TOOLBAR"
                    elif now - self.wait_start_time > 15:
                        logger.error(f"[{tid}] 换桌：一直没识别到换桌文字，直接点击")
                        self.state = "CLICK_SWITCH_TABLE"
                return True

            if self.state == "CLICK_SWITCH_TABLE":
                if is_blue(pil_image):
                    logger.info(f"[{tid}] 换桌：更换牌桌已经是蓝色，直接滑动")
                    self.state = "SWIPE_DOWN"
                    return True
                logger.info(f"[{tid}] 换桌：点击更换牌桌 (356, 1206)")
                await self._click(356, 1206)
                self.state = "VERIFY_SWITCH_BLUE"
                self.wait_start_time = now
                self.step_delay_until = now + 1.0
                return True

            if self.state == "VERIFY_SWITCH_BLUE":
                if is_blue(pil_image):
                    logger.info(f"[{tid}] 换桌：已选中，准备滑动")
                    self.state = "SWIPE_DOWN"
                elif now - self.wait_start_time > 5:
                    logger.warning(f"[{tid}] 换桌：等变蓝超时，重新点击更换牌桌")
                    self.state = "CLICK_SWITCH_TABLE"
                return True

            if self.state == "SWIPE_DOWN":
                logger.info(f"[{tid}] 换桌：向下滑动 3 次")
                for _ in range(3):
                    await asyncio.to_thread(self.client.simulate_swipe, [self.pad_code], "TOP_TO_BOTTOM")
                    await self._sleep(0.5)
                self.state = "WAIT_NEW_TABLE_DEAL"
                self.step_delay_until = now + 3.0
                self.wait_start_time = now
                return True

            if self.state == "WAIT_NEW_TABLE_DEAL":
                if await asyncio.to_thread(self._deal_shown, pil_image):
                    if self._deal_confirm_start == 0.0:
                        self._deal_confirm_start = now
                        logger.info(f"[{tid}] 换桌：看到发牌按钮，等二次确认")
                    elif now - self._deal_confirm_start >= 0.5:
                        logger.info(f"[{tid}] 换桌：发牌按钮确认，点击开局 (501, 1211)")
                        await self._click(501, 1211)
                        self.state = "FINISHED"
                        self.finish_time = now
                        return True
                else:
                    self._deal_confirm_start = 0.0
                if now - self.wait_start_time > 30:
                    logger.error(f"[{tid}] 换桌：新牌桌上等发牌按钮超时")
                    self.state = "FAILED"
                    self.finish_time = now
                return True

            if self.state in ("FINISHED", "FAILED"):
                if self.finish_time is None:
                    self.finish_time = now
                return False

        except Exception as e:
            logger.error(f"[{tid}] 换桌任务出错: {e}")
            self.state = "FAILED"
            return False
        return False
