"""云手机屏幕上的按钮区域（720×1280 竖屏坐标）。

每次点击在区域内随机取一个点。
"""

from __future__ import annotations

import random
from typing import Dict, Iterable, List, Optional, Tuple

SCREEN_WIDTH = 720
SCREEN_HEIGHT = 1280

Rect = Tuple[int, int, int, int]  # x, y, 宽, 高
Point = Tuple[int, int]

ACTION_RECTS: Dict[str, Rect] = {
    "fold": (100, 1204, 125, 45),
    "check_fold": (100, 1204, 125, 45),    # 和弃牌是同一个按钮，能过牌时显示"让牌/弃牌"
    "check_call": (300, 1204, 125, 45),
    "raise_entry": (298, 1069, 38, 38),    # 打开金额键盘
    "raise_confirm": (585, 1065, 60, 160),
    # 牌桌弹窗和按钮
    "i_back": (420, 795, 150, 55),          # 我回来了
    "i_back_leave": (150, 795, 150, 55),    # 留座离桌提示里的"离开牌桌"
    "boxing_entry": (270, 1000, 25, 15),
    "boxing_confirm": (315, 765, 85, 90),
    "hero_agree_negotiation": (580, 1125, 80, 35),
    "hero_negotiation_choice_one_hand": (80, 1160, 80, 45),
    "hero_negotiation_choice_two_hands": (290, 1160, 80, 45),
    "gg_care_close": (305, 960, 110, 45),
    "insurance_reject": (650, 920, 20, 18),
    "deal_card": (422, 1189, 196, 45),
}

KEYBOARD_RECTS: Dict[str, Rect] = {
    "1": (340, 993, 45, 40),
    "2": (420, 993, 45, 40),
    "3": (500, 993, 45, 40),
    "4": (340, 1062, 45, 40),
    "5": (420, 1062, 45, 40),
    "6": (500, 1062, 45, 40),
    "7": (340, 1130, 45, 40),
    "8": (420, 1130, 45, 40),
    "9": (500, 1130, 45, 40),
    ".": (340, 1200, 45, 40),
    "0": (420, 1200, 45, 40),
}


def sample_point(rect: Rect, rng: Optional[random.Random] = None) -> Point:
    x, y, w, h = rect
    if w <= 0 or h <= 0:
        raise ValueError(f"按钮区域无效: {rect}")
    r = rng or random
    return r.randint(x, x + w - 1), r.randint(y, y + h - 1)


def action_point(name: str, rng: Optional[random.Random] = None) -> Point:
    return sample_point(ACTION_RECTS[name], rng)


def keyboard_points(chars: Iterable[str], rng: Optional[random.Random] = None) -> List[Point]:
    return [sample_point(KEYBOARD_RECTS[c], rng) for c in chars]
