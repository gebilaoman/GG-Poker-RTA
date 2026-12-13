"""识别黑盒。

截图循环只通过 Recognizer 接口使用识别功能：
- create_game：每个捕获会话创建一个 game 对象（保存这张牌桌的识别状态）。
- compare：比较前后两帧，决定这一帧要不要处理。
- process：处理一帧（识别、更新牌局状态、请求决策）。

实现是 GGRecognizer（recognition/gg_recognizer.py）。
"""

from recognition.base import Recognizer
from recognition.placeholder import PlaceholderRecognizer


def create_recognizer() -> Recognizer:
    """当前使用的识别实现。截图循环和回放工具都从这里取。第一次调用会加载 OCR 模型。"""
    from recognition.gg_recognizer import GGRecognizer
    return GGRecognizer()


__all__ = ["Recognizer", "PlaceholderRecognizer", "create_recognizer"]
