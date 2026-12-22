"""GG 牌桌识别。

- compare：区域比较器（recognition.gg.compare_images_direct）。
- create_game：GGGame，保存一张牌桌的牌局状态。
- process：process_and_save_file_v3，保存截图、识别、更新牌局、整理结果。
  use_gto_analyze=False：决策不在这里请求，截图循环拿到结果后交给 decision。
"""

from __future__ import annotations

import os
from typing import Any, Dict, Tuple

import cv2
import numpy as np
from PIL import Image

from app import paths
from recognition.base import CompareResult
from recognition.runtime import init_recognition


def pil_to_cv2(pil_image: Image.Image) -> np.ndarray:
    """将 PIL Image 转换为 OpenCV 格式"""
    # 确保图片是 RGB 模式
    if pil_image.mode != 'RGB':
        pil_image = pil_image.convert('RGB')
    # 转换为 numpy array
    img_array = np.array(pil_image)
    # 转换颜色空间从 RGB 到 BGR
    return cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)


class GGRecognizer:
    def __init__(self) -> None:
        init_recognition(paths.recognition_resources_dir(), paths.recognition_work_dir())

    def create_game(self, game_config: Dict[str, Any], debug: bool) -> Any:
        from recognition.gg.holem.game import GGGame

        game = GGGame(players=[], game_config=game_config)
        game.debug = debug
        return game

    def compare(self, last_image: Image.Image, image: Image.Image, trace_id: str) -> CompareResult:
        from recognition.gg import compare_images_direct

        return compare_images_direct(pil_to_cv2(last_image), pil_to_cv2(image),
                                     return_details=True, trace_id=trace_id)

    def negotiation_buttons(self, image: Image.Image) -> Tuple[bool, bool]:
        from recognition.context.context import context
        from recognition.gg.holem.community_cards_util import (
            has_negotiation_choice_button, has_negotiation_confirm_button)

        suits_and_ranks_dir = os.path.join(context.ggconf.base_resources_dir, 'suits_and_ranks')
        return (has_negotiation_confirm_button(image, suits_and_ranks_dir),
                has_negotiation_choice_button(image, suits_and_ranks_dir))

    def process(self, game: Any, file_binary: bytes, file_base_name: str, user_name: str,
                file_ext: str, trace_alias: str | None) -> Dict[str, Any]:
        from recognition.gg.holem.gg_process_util import process_and_save_file_v3

        return process_and_save_file_v3(
            game=game,
            file_binary=file_binary,
            file_base_name=file_base_name,
            user_name=user_name,
            file_ext=file_ext,
            trace_alias=trace_alias,
            use_gto_analyze=False,
            token=None,
        )
