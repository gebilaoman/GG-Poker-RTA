"""飞书通知入口。

识别过程中的告警（行动超时、底池长时间不变、处理出错等）通过 FeishuUtil 发送。
告警还没有接入：现在只记录日志，不发送。以后从 config.toml [alert] 读取机器人地址。
"""

import logging
from enum import Enum
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class FeishuEnvironment(Enum):
    """飞书环境枚举"""
    TEST = "test"
    PRODUCTION = "production"
    AUTO_HOSTING = "auto_hosting"
    IMAGE_COLLECTION = "image_collection"
    BALANCE_NOTIFICATION = "balance_notification"  # 余额通知
    MUST_HANDLE = "must_handle"  # 必看必处理


class FeishuUtil:
    """飞书消息发送工具类（未接入，只记日志）"""

    def __init__(self, environment: FeishuEnvironment = None, timeout: int = 10):
        self.environment = environment
        self.timeout = timeout

    def _skip(self, kind: str, text: str) -> Dict[str, Any]:
        logger.info(f"[告警未接入] 飞书{kind}: {text}")
        return {"success": False, "skipped": True}

    def upload_image(self, image_path: str) -> Optional[str]:
        self._skip("上传图片", image_path)
        return None

    def send_rich_text_message(self, title: str, content: str, mentions: list = None, image_key: Any = None,
                               **kwargs) -> Dict[str, Any]:
        return self._skip("富文本", title)

    def send_status_message(self, status: str, message: str,
                            environment_info: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        return self._skip("状态", f"{status} {message}")

    async def send_status_message_async(self, status: str, message: str,
                                        environment_info: Optional[Dict[str, str]] = None,
                                        mentions: list = None) -> Dict[str, Any]:
        return self._skip("状态", f"{status} {message}")
