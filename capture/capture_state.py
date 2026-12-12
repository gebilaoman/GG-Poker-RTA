"""一个窗口的捕获会话状态。会话的 key 是 trace_id。
"""

from __future__ import annotations

from typing import Optional

from capture.models import WindowInfo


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
