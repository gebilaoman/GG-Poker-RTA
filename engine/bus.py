"""事件总线：引擎和界面之间的消息与命令。

规则：
- 消息和命令都是不可变数据类，不引用引擎内部对象。
- 引擎把消息放进 MessageQueue；界面定时取出。引擎不调用 Qt。
- 界面通过 Engine.submit 发送命令。界面不调用引擎的其他方法。
"""

from __future__ import annotations

import queue
from dataclasses import dataclass, field
from enum import Enum
from typing import Union


class Mode(str, Enum):
    SUGGEST = "SUGGEST"  # 仅建议
    AUTO = "AUTO"  # 自动执行


class SessionStatus(str, Enum):
    IDLE = "IDLE"
    RUNNING = "RUNNING"
    STOPPING = "STOPPING"


@dataclass(frozen=True)
class WindowInfo:
    title: str
    owner: str
    pid: int | None
    window_id: int | None
    x: int
    y: int
    width: int
    height: int


# ---------- 引擎 → 界面 ----------


@dataclass(frozen=True)
class WindowsDiscovered:
    windows: tuple[WindowInfo, ...]
    pad_codes: dict[str, str] = field(default_factory=dict)  # 窗口标题 → pad_code
    permission_ok: bool = True
    error: str | None = None


@dataclass(frozen=True)
class SessionState:
    status: SessionStatus
    mode: Mode
    window_title: str | None = None
    pad_code: str | None = None


@dataclass(frozen=True)
class LogLine:
    level: str
    source: str
    text: str
    at: float


Message = Union[WindowsDiscovered, SessionState, LogLine]


# ---------- 界面 → 引擎 ----------


@dataclass(frozen=True)
class DiscoverWindows:
    pass


@dataclass(frozen=True)
class RequestScreenPermission:
    pass


@dataclass(frozen=True)
class StartSession:
    window_title: str
    pad_code: str | None
    mode: Mode


@dataclass(frozen=True)
class StopSession:
    pass


@dataclass(frozen=True)
class SetMode:
    mode: Mode


Command = Union[DiscoverWindows, RequestScreenPermission, StartSession, StopSession, SetMode]


class MessageQueue:
    """线程安全的消息队列。任何线程都可以 put；界面线程 drain。"""

    def __init__(self) -> None:
        self._queue: queue.SimpleQueue[Message] = queue.SimpleQueue()

    def put(self, message: Message) -> None:
        self._queue.put(message)

    def drain(self, max_items: int = 500) -> list[Message]:
        items: list[Message] = []
        while len(items) < max_items:
            try:
                items.append(self._queue.get_nowait())
            except queue.Empty:
                break
        return items
