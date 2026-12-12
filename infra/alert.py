"""告警：飞书自定义机器人 webhook。

没有配置 webhook 时只写日志。发送在后台线程里进行，不阻塞调用方。
"""

from __future__ import annotations

import json
import logging
import threading
import urllib.request
from datetime import datetime

logger = logging.getLogger(__name__)

TIMEOUT_S = 10


class FeishuAlert:
    def __init__(self, webhook_url: str) -> None:
        self._webhook_url = (webhook_url or "").strip()

    @property
    def enabled(self) -> bool:
        return bool(self._webhook_url)

    def __call__(self, text: str) -> None:
        logger.warning("[告警] %s", text.replace("\n", " | "))
        if not self.enabled:
            return
        threading.Thread(target=self._send, args=(text,), name="feishu-alert", daemon=True).start()

    def _send(self, text: str) -> None:
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        body = json.dumps(
            {"msg_type": "text", "content": {"text": f"⏰ {stamp}\n{text}"}}, ensure_ascii=False
        ).encode("utf-8")
        request = urllib.request.Request(
            self._webhook_url, data=body, headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
                data = json.loads(response.read().decode("utf-8") or "{}")
            if data.get("code", 0) != 0:
                logger.error("飞书告警发送失败：%s", data)
        except Exception as exc:
            logger.error("飞书告警发送失败：%s", exc)
