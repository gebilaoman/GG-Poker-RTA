"""占位识别：不做识别，只让截图循环能完整运行。

- compare：像素完全相同时，认为没有变化；否则认为有变化。没有区域事件。
- process：只记录日志，返回空结果。
"""

from __future__ import annotations

import logging
from types import SimpleNamespace
from typing import Any, Dict, Tuple

from PIL import Image, ImageChops

from recognition.base import CompareResult

logger = logging.getLogger(__name__)


class PlaceholderRecognizer:
    def create_game(self, game_config: Dict[str, Any], debug: bool) -> Any:
        return SimpleNamespace(
            image_need_resend=False,
            debug=debug,
            config=dict(game_config),
            state=SimpleNamespace(create_by=game_config.get("create_by")),
        )

    def compare(self, last_image: Image.Image, image: Image.Image, trace_id: str) -> CompareResult:
        if last_image.size != image.size:
            return True, {}
        return ImageChops.difference(last_image, image).getbbox() is not None, {}

    def negotiation_buttons(self, image: Image.Image) -> Tuple[bool, bool]:
        return False, False

    def process(
        self,
        game: Any,
        file_binary: bytes,
        file_base_name: str,
        user_name: str,
        file_ext: str,
        trace_alias: str | None,
    ) -> Dict[str, Any]:
        logger.debug(f"[Recognizer] 占位处理 {file_base_name}.{file_ext}，{len(file_binary)} 字节")
        return {}
