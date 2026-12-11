"""路径：数据目录、资源目录。

数据目录放配置、日志、牌局记录，不放在 App 包内。
资源目录放模板和模型，打包后位于 PyInstaller 的 _MEIPASS。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "gv-vmos"
DATA_DIR_ENV = "GV_VMOS_DATA_DIR"


def data_dir() -> Path:
    override = os.environ.get(DATA_DIR_ENV)
    if override:
        return Path(override).expanduser()
    return Path.home() / "Library" / "Application Support" / APP_NAME


def config_path() -> Path:
    return data_dir() / "config.toml"


def logs_dir() -> Path:
    return data_dir() / "logs"


def resource_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    # 开发环境：项目根目录（app/paths.py 往上两级）
    return Path(__file__).resolve().parents[1]
