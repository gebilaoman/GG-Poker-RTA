"""日志：写文件（按天轮转，保留 14 天）和终端；可选发给界面。"""

from __future__ import annotations

import logging
import time
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from typing import Callable

from engine.bus import LogLine

FORMAT = "%(asctime)s [%(levelname)s] [%(threadName)s] %(name)s - %(message)s"


class SinkHandler(logging.Handler):
    """把日志行转成 LogLine，交给 sink。sink 必须线程安全。"""

    def __init__(self, sink: Callable[[LogLine], None], level: int = logging.INFO) -> None:
        super().__init__(level)
        self._sink = sink

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self._sink(
                LogLine(
                    level=record.levelname,
                    source=record.name,
                    text=record.getMessage(),
                    at=record.created or time.time(),
                )
            )
        except Exception:  # 日志不能影响业务
            self.handleError(record)


def setup_logging(log_dir: Path) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    for handler in list(root.handlers):
        root.removeHandler(handler)

    formatter = logging.Formatter(FORMAT)

    file_handler = TimedRotatingFileHandler(
        log_dir / "app.log", when="midnight", backupCount=14, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)

    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(formatter)
    root.addHandler(console)

    # 带 trace_id 的日志同时写进该会话的追踪日志（logs/game_trace/）
    from infra.trace_logger import TraceRoutingHandler

    routing = TraceRoutingHandler()
    routing.setLevel(logging.INFO)
    routing.setFormatter(formatter)
    root.addHandler(routing)


def add_ui_sink(sink: Callable[[LogLine], None]) -> None:
    """把 INFO 及以上的日志也发给界面（config.toml [app] show_log = true 时调用）。"""
    logging.getLogger().addHandler(SinkHandler(sink))
