"""路径：数据目录、资源目录。

数据目录放配置、日志、窗口配置，和程序放在同一个目录：
- 开发环境：项目根目录
- 打包后：执行文件所在的目录。如果是 macOS 的 .app 包，用 .app 所在的目录

目录结构：
    <数据目录>/
        config.toml
        logs/
        settings/autoconfig.json

资源目录放模板和模型，打包后位于 PyInstaller 的 _MEIPASS。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "gv-vmos"
DATA_DIR_ENV = "GV_VMOS_DATA_DIR"  # 设置后优先使用（测试用）

_PROJECT_ROOT = Path(__file__).resolve().parents[1]  # app/paths.py 往上两级


def data_dir() -> Path:
    override = os.environ.get(DATA_DIR_ENV)
    if override:
        return Path(override).expanduser()
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        for parent in exe_dir.parents:  # xxx.app/Contents/MacOS/xxx
            if parent.suffix == ".app":
                return parent.parent
        return exe_dir
    return _PROJECT_ROOT


def config_path() -> Path:
    return data_dir() / "config.toml"


def config_template_path() -> Path:
    return resource_dir() / "config.template.toml"


def logs_dir() -> Path:
    return data_dir() / "logs"


def resource_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return _PROJECT_ROOT


def recognition_resources_dir() -> Path:
    """识别用的区域定义和模板图片。"""
    return resource_dir() / "resources"


def recognition_work_dir() -> Path:
    """识别写日志、牌局数据的目录。"""
    return data_dir() / "work"
