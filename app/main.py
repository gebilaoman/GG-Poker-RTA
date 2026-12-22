"""程序入口。

主线程：PySide6 界面。引擎线程：asyncio。
"""

from __future__ import annotations

import logging
import multiprocessing
import sys

from app import paths
from engine.bus import MessageQueue
from engine.engine import Engine
from infra.alert import FeishuAlert
from infra.config import load_config
from infra.live_log import setup_live_log
from infra.logging_setup import add_ui_sink, setup_logging

logger = logging.getLogger(__name__)


def main() -> int:
    # 打包后 Screen Worker 子进程需要它
    multiprocessing.freeze_support()

    messages = MessageQueue()
    setup_logging(paths.logs_dir())
    setup_live_log(paths.logs_dir())
    config = load_config(paths.config_path(), paths.config_template_path())
    logger.info("数据目录：%s", paths.data_dir())
    if config.app.show_log:
        add_ui_sink(messages.put)

    # 先配置日志和读取配置，再 import Qt
    from PySide6.QtWidgets import QApplication

    from ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("GV VMOS")

    # 所有窗口共用一个 Screen Worker；它的重启告警走飞书
    from screen.manager import get_worker_manager

    get_worker_manager().set_alert(FeishuAlert(config.alert.feishu_webhook))

    engine = Engine(config, messages)
    engine.start()

    window = MainWindow(
        engine.submit,
        messages,
        default_auto_service=config.app.default_mode == "AUTO",
        default_keyword=config.capture.window_keyword,
        show_log=config.app.show_log,
    )
    window.show()
    try:
        return app.exec()
    finally:
        engine.shutdown()


if __name__ == "__main__":
    sys.exit(main())
