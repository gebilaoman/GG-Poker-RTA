"""一个窗口的捕获会话状态。会话的 key 是 trace_id。
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from capture.models import WindowInfo
from infra.perf_logger import PerfLogger
from infra.trace_logger import TraceLogger

logger = logging.getLogger(__name__)


class CaptureState:
    """表示窗口捕获会话的状态"""

    def __init__(self):
        self.is_capturing = False
        self.window_title = None
        self.trace_window_alias = None  ## 多开使用的window追踪别名
        self.pad_name = None  # VMOS padName，通常对应窗口标题
        self.pad_code = None  # VMOS padCode，供动作 API 直接使用
        self.last_capture_time = None
        self.capture_task = None
        self.debug = False
        self.last_window_position = None
        self.last_image_hash = None
        self.trace_id = None
        self.window_info: Optional[WindowInfo] = None  # 存储窗口信息
        self.last_check_time = None  # 上次检查窗口状态的时间
        self.last_image = None  # 存储上一张图片
        self.is_local = False  # 是否使用本地图片
        self.local_source = None  # 本地图片目录
        self.is_auto_service: bool = True
        self.consecutive_capture_failures = 0  # 连续截图失败计数
        self.is_closing_mode: bool = False  # 是否处于关闭窗口模式，影响 i_back 检测时的行为
        self.perf_logger = None  # 性能日志记录器
        self.trace_logger = None  # 追踪日志记录器

        # 多窗口状态追踪
        self.comparison_count = 0  # 比较次数计数
        self.send_count = 0  # 发送次数计数
        self.skip_count = 0  # 跳过发送次数计数
        self.last_comparison_result = None  # 最后一次比较结果

        # 识别用的 game 对象，在 start_capture 时创建
        self.game = None
        # 帧驱动任务（换桌）：每帧先交给它处理
        self.active_frame_task = None

        # 决策：同一个决策点（牌局、街、行动条数）只请求一次
        self.last_decision_key = None
        self.decision_task = None
        # 最近一帧的决策点；不是 hero 回合时为 None。点击前用它确认牌局没变
        self.current_decision_key = None
        self.last_live_summary = None  # 实时日志：上一条识别摘要

    def window_changed(self, window_info: WindowInfo) -> bool:
        """检查窗口位置或大小是否发生变化"""
        current_position = (
            window_info.box["left"],
            window_info.box["top"],
            window_info.size["width"],
            window_info.size["height"],
        )
        if self.last_window_position != current_position:
            self.last_window_position = current_position
            return True
        return False

    def update_comparison_stats(self, should_send: bool, comparison_result: Any = None):
        """更新比较统计信息"""
        self.comparison_count += 1
        self.last_comparison_result = comparison_result

        if should_send:
            self.send_count += 1
        else:
            self.skip_count += 1

        # 每100次比较输出一次统计信息
        if self.comparison_count % 100 == 0:
            send_ratio = (self.send_count / self.comparison_count) * 100
            logger.info(f"[Capture] 窗口 {self.trace_window_alias} 统计: 比较{self.comparison_count}次, 发送{self.send_count}次({send_ratio:.1f}%), 跳过{self.skip_count}次")

    def setup_perf_logging(self):
        """设置性能日志记录器"""
        self.perf_logger = PerfLogger.get_logger("capture", self.trace_id)

        # 记录会话开始
        self.perf_logger.info(f"开始新的捕获会话 - 窗口: {self.window_title}")
        self.perf_logger.info(f"调试模式: {self.debug}")

        return self.perf_logger

    def cleanup_perf_logging(self):
        """清理性能日志处理器"""
        if self.perf_logger and self.debug:
            PerfLogger.cleanup_logger("capture", self.trace_id)
            self.perf_logger = None

    def setup_trace_logging(self):
        """设置独立的追踪日志记录器"""
        self.trace_logger = TraceLogger.get_logger("process", self.trace_id)
        return self.trace_logger

    def cleanup_trace_logging(self):
        """清理追踪日志处理器"""
        if self.trace_logger:
            TraceLogger.cleanup_logger("process", self.trace_id)
            self.trace_logger = None
