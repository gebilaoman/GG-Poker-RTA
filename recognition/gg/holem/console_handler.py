"""控制台动作入口。

识别过程中发现需要操作牌桌的情况（例如关闭遮罩动画）时，通过 console_handler_instance 触发动作。
动作层还没有接入：现在只记录日志，不执行动作。
"""

import logging

logger = logging.getLogger(__name__)


class ConsoleHandler:
    def notify_feishu(self, trace_id, title, data=None):
        logger.info(f"[{trace_id}] [动作未接入] 飞书通知: {title} {data or {}}")

    def handle_mask_animation_close(self, trace_id, crop_hash, token=None):
        logger.info(f"[{trace_id}] [动作未接入] 关闭遮罩动画: hash={crop_hash}")


console_handler_instance = ConsoleHandler()
