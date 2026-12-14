"""识别运行环境：设置资源目录、工作目录，加载 OCR 模型。

识别代码通过全局的 context 和 GlobalVarManager 读取这些内容，所以使用识别前必须先调用 init_recognition()。
重复调用只初始化一次。
"""

from __future__ import annotations

import logging
import threading
from pathlib import Path

logger = logging.getLogger(__name__)

# 区域定义按 520×933 像素标定（resources/region/520_933）
RESOLUTION_RATIO = "520_933"
TABLE_PLAYERS = 6

_lock = threading.Lock()
_initialized = False


def init_recognition(resource_dir: Path, work_dir: Path) -> None:
    """resource_dir：resources/ 目录；work_dir：识别写日志、牌局数据的目录。"""
    global _initialized
    with _lock:
        if _initialized:
            return
        from recognition.context.context import context
        from recognition.util.global_var_manager import initialize_global_var_manager

        ggconf = context.ggconf
        ggconf.base_resources_dir = str(resource_dir)
        ggconf.upload_directory = str(work_dir)
        ggconf.resolution_ratio = RESOLUTION_RATIO
        ggconf.players = TABLE_PLAYERS
        ggconf.card_interval = 0.01
        ggconf.player_interval = 0.01
        Path(work_dir).mkdir(parents=True, exist_ok=True)

        from recognition.config.data_loader import DEFAULT_TABLE_SWITCH_CONDITIONS

        manager = initialize_global_var_manager()  # 加载 OCR 模型，需要几秒
        manager.set_value('gto_setting', {})  # 还没有 GTO 设置
        manager.set_value('table_switch_conditions', DEFAULT_TABLE_SWITCH_CONDITIONS)  # 还没有换桌设置
        _initialized = True
        logger.info(f"[Recognition] 识别环境已初始化：resources={resource_dir}, work_dir={work_dir}")
