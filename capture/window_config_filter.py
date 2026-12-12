"""按真实窗口标题划分可启动配置和残留配置。
"""

from __future__ import annotations

from typing import Iterable, List, Set, Tuple

from capture.models import WindowConfig


def split_configs_by_live_window_titles(
    window_configs: List[WindowConfig],
    actual_window_titles: Iterable[str],
) -> Tuple[List[WindowConfig], List[WindowConfig]]:
    """按真实窗口标题集合划分可启动配置和残留配置。"""
    live_titles: Set[str] = {str(title) for title in actual_window_titles}

    valid_configs: List[WindowConfig] = []
    missing_configs: List[WindowConfig] = []
    for config in window_configs:
        if config.window_info.title in live_titles:
            valid_configs.append(config)
        else:
            missing_configs.append(config)

    return valid_configs, missing_configs
