"""由找到的窗口生成窗口配置，并整体替换 autoconfig.json。

规则：
- trace_id = {毫秒时间戳}_{6 位 base36 随机串}
- alias = 窗口标题
- debug = False，gv_server = "localhost"，is_auto_service = 当前操作模式
- 替换：先备份，再清空，再写 players，再逐个添加
"""

from __future__ import annotations

import logging
import os
import random
import shutil
import string
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, List

from capture.models import WindowConfig, WindowInfo
from capture.setting_service import SettingService

logger = logging.getLogger(__name__)

_BASE36 = string.digits + string.ascii_lowercase


def _random_base36(length: int = 6) -> str:
    # 对应 JS：Math.random().toString(36).substring(2, 8)
    return "".join(random.choice(_BASE36) for _ in range(length))


def new_trace_id() -> str:
    return f"{int(time.time() * 1000)}_{_random_base36()}"


def build_window_configs(
    found_windows: Iterable[WindowInfo], is_auto_service: bool
) -> List[WindowConfig]:
    configs = []
    for window in found_windows:
        info = window.model_copy()
        info.alias = window.title
        configs.append(
            WindowConfig(
                trace_id=new_trace_id(),
                window_info=info,
                debug=False,
                is_auto_service=is_auto_service,
                gv_server="localhost",
            )
        )
    return configs


@dataclass
class ResetResult:
    success_count: int
    error_count: int
    windows: List[WindowConfig]
    players: int


def reset_windows(
    setting_service: SettingService, window_configs: List[WindowConfig], players: int
) -> ResetResult:
    logger.info(f"[Settings] 收到重置窗口配置请求，共 {len(window_configs)} 个配置，players: {players}")

    if not window_configs:
        logger.warning("[Settings] 重置配置列表为空，不执行重置操作")
        raise ValueError("Configuration list is empty, reset operation aborted")

    # 创建备份
    config_path = setting_service.config_path
    if os.path.exists(config_path):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        config_dir = os.path.dirname(config_path)
        backup_path = os.path.join(config_dir, f"autoconfig_bak_{timestamp}.json")
        shutil.copy2(config_path, backup_path)
        logger.info(f"[Settings] 已创建配置备份: {backup_path}")
    else:
        logger.warning(f"[Settings] 配置文件不存在，无法创建备份: {config_path}")

    setting_service.clear_all_configs()
    logger.info("[Settings] 已清空所有现有窗口配置")

    setting_service.set_players_config(players)
    logger.info(f"[Settings] 已设置全局 players 配置: {players}")

    success_count = 0
    error_count = 0
    for config in window_configs:
        try:
            if setting_service.add_window_config(config):
                success_count += 1
            else:
                error_count += 1
                logger.warning(f"[Settings] 添加窗口配置失败: {config.window_info.title}")
        except Exception as e:
            error_count += 1
            logger.error(f"[Settings] 添加窗口配置时出错: {str(e)}")

    windows = setting_service.get_all_configs()
    logger.info(f"[Settings] 重置窗口配置完成，成功添加: {success_count}, 失败: {error_count}")
    return ResetResult(success_count, error_count, windows, players)


def update_all_auto_service(setting_service: SettingService, is_auto_service: bool) -> List[WindowConfig]:
    """把所有窗口配置的 is_auto_service 改成同一个值。
    只改配置文件；已经在运行的窗口，下次启动时生效。"""
    logger.info(f"[Settings] 收到批量更新 is_auto_service 请求: {is_auto_service}")
    windows = setting_service.get_all_configs()
    for window_config in windows:
        window_config.is_auto_service = is_auto_service
        setting_service.update_window_config(window_config.trace_id, window_config)
    logger.info(f"[Settings] 成功批量更新 is_auto_service 为 {is_auto_service}，共 {len(windows)} 个窗口")
    return setting_service.get_all_configs()
