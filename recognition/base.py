"""识别接口。"""

from __future__ import annotations

from typing import Any, Dict, Protocol, Tuple, Union

from PIL import Image

CompareResult = Union[bool, Tuple[bool, Dict[str, Any]]]


class Recognizer(Protocol):
    def create_game(self, game_config: Dict[str, Any], debug: bool) -> Any:
        """创建一个 game 对象。

        game 对象必须有属性 image_need_resend（bool）：为 True 时，下一帧不做比较，直接处理。
        """
        ...

    def compare(self, last_image: Image.Image, image: Image.Image, trace_id: str) -> CompareResult:
        """比较前后两帧（RGB）。

        返回 (is_different, details) 或 is_different。
        details：区域类型 → 该区域的比较结果；没有区域事件时为空字典。
        这个方法在线程池里调用，可以是耗时的同步代码。
        """
        ...

    def negotiation_buttons(self, image: Image.Image) -> Tuple[bool, bool]:
        """协商弹窗里有没有"是"确认按钮、有没有发牌次数选择按钮。"""
        ...

    def process(
        self,
        game: Any,
        file_binary: bytes,
        file_base_name: str,
        user_name: str,
        file_ext: str,
        trace_alias: str | None,
    ) -> Dict[str, Any]:
        """处理一帧。file_binary 是编码后的整张截图（file_ext：png / jpeg）。

        返回结果字典。有 game_id 时，截图循环用 game_id、current_round_flag、result.pot 更新牌局状态。
        """
        ...
