"""控制台动作入口。

识别过程中发现需要操作牌桌的情况（关闭遮罩动画、换桌、取消等待盲注、切换单位等）时，
通过 console_handler_instance 触发动作。
动作层还没有接入：现在只记录日志，不执行动作。
"""

import logging

logger = logging.getLogger(__name__)


class ConsoleHandler:
    def _skip(self, trace_id, action, detail=""):
        logger.info(f"[{trace_id}] [动作未接入] {action} {detail}".rstrip())

    def notify_feishu(self, trace_id, title, data=None):
        self._skip(trace_id, "飞书通知", f"{title} {data or {}}")

    def handle_mask_animation_close(self, trace_id, crop_hash, token=None):
        self._skip(trace_id, "关闭遮罩动画", f"hash={crop_hash}")

    def handle_change_table(self, token, trace_id):
        self._skip(trace_id, "换桌")

    def handle_cancel_waiting(self, token, trace_id):
        self._skip(trace_id, "取消等待盲注")

    def handle_unit_switch(self, token, trace_id):
        self._skip(trace_id, "切换单位")

    def handle_wait_change_table(self, token, trace_id):
        self._skip(trace_id, "等待换桌")

    def handle_gto_analyze(self, token, trace_id, result_data) -> str:
        self._skip(trace_id, "请求 GTO 分析")
        return None

    def release_solver(self, token, trace_id, game_state, solver_mode, callback=None, max_retries=3,
                       retry_delay=0.1, request_id=None):
        self._skip(trace_id, "释放 solver")


console_handler_instance = ConsoleHandler()
