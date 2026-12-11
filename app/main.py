"""程序入口。

主线程：PySide6 界面。引擎线程：asyncio。
"""

from __future__ import annotations

import logging
import multiprocessing
import sys

from app import paths
from engine.bus import MessageQueue, Mode
from engine.engine import Engine
from infra.config import load_config
from infra.logging_setup import setup_logging

logger = logging.getLogger(__name__)


def main() -> int:
    # 打包后 Screen Worker 子进程需要它（M1 起使用 multiprocessing）
    multiprocessing.freeze_support()

    messages = MessageQueue()
    setup_logging(paths.logs_dir(), sink=messages.put)
    config = load_config(paths.config_path())
    logger.info("数据目录：%s", paths.data_dir())

    # 先配置日志和读取配置，再 import Qt
    from PySide6.QtWidgets import QApplication

    from ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("GV VMOS")

    engine = Engine(config, messages)
    engine.start()

    window = MainWindow(engine.submit, messages, Mode(config.app.default_mode))
    window.show()
    try:
        return app.exec()
    finally:
        engine.shutdown()


if __name__ == "__main__":
    sys.exit(main())
