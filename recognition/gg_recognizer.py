"""GG 牌桌识别。

- compare：区域比较器（recognition.gg.compare_images_direct）。
- create_game / process：还没有接入，暂时使用占位实现。
"""

from __future__ import annotations

from typing import Any, Dict

import cv2
import numpy as np
from PIL import Image

from app import paths
from recognition.base import CompareResult
from recognition.placeholder import PlaceholderRecognizer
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
        self._placeholder = PlaceholderRecognizer()

    def create_game(self, game_config: Dict[str, Any], debug: bool) -> Any:
        return self._placeholder.create_game(game_config, debug)

    def compare(self, last_image: Image.Image, image: Image.Image, trace_id: str) -> CompareResult:
        from recognition.gg import compare_images_direct

        return compare_images_direct(pil_to_cv2(last_image), pil_to_cv2(image),
                                     return_details=True, trace_id=trace_id)

    def process(self, game: Any, file_binary: bytes, file_base_name: str, user_name: str,
                file_ext: str, trace_alias: str | None) -> Dict[str, Any]:
        return self._placeholder.process(game, file_binary, file_base_name, user_name, file_ext, trace_alias)
