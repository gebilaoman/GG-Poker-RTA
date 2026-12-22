"""事件总线：引擎和界面之间的消息与命令。

规则：
- 消息和命令都是不可变数据类，不引用引擎内部对象。
- 引擎把消息放进 MessageQueue；界面定时取出。引擎不调用 Qt。
- 界面通过 Engine.submit 发送命令。界面不调用引擎的其他方法。
- 每个窗口的捕获会话用 trace_id 标识。
"""

from __future__ import annotations

import queue
from dataclasses import dataclass
from typing import Union


@dataclass(frozen=True)
class WindowView:
    """WindowInfo 的只读副本，给界面用。"""

    title: str
    left: int
    top: int
    width: int
    height: int
    alias: str = ""


@dataclass(frozen=True)
class ConfigView:
    """WindowConfig 的只读副本，给界面用。"""

    trace_id: str
    window: WindowView
    is_auto_service: bool
    debug: bool = False


# ---------- 引擎 → 界面 ----------


@dataclass(frozen=True)
class WindowsFound:
    target_title: str
    windows: tuple[WindowView, ...]
    message: str = ""
    ok: bool = True


@dataclass(frozen=True)
class ConfigsChanged:
    configs: tuple[ConfigView, ...]
    players: int


@dataclass(frozen=True)
class CaptureStatus:
    trace_id: str
    title: str
    alias: str
    is_capturing: bool  # False 表示会话已结束
    is_auto_service: bool
    pad_code: str | None = None


@dataclass(frozen=True)
class WorkerStatus:
    """Screen Worker 状态。所有窗口共用一个 Worker。"""

    state: str  # STOPPED / STARTING / RUNNING / STOPPING / RESTARTING
    restart_count: int = 0
    last_error: str | None = None


@dataclass(frozen=True)
class LogLine:
    """一行日志。只在 config.toml [app] show_log = true 时发给界面。"""

    level: str
    source: str
    text: str
    at: float


@dataclass(frozen=True)
class DecisionMade:
    """hero 回合的一次决策结果。"""

    trace_id: str
    game_id: str
    street: str
    hero_position: str
    hole_cards: str
    board: str
    action: str
    amount_bb: float | None
    allin: bool
    source: str  # pokerai / fallback
    fallback_reason: str | None
    detail: str
    at: float


@dataclass(frozen=True)
class ActionExecuted:
    """AUTO 模式按决策点击云手机的结果。"""

    trace_id: str
    game_id: str
    street: str
    kind: str          # fold / check_call / raise / all_in；没点击时为空
    amount_text: str   # raise 时输入的金额（BB）
    ok: bool
    detail: str
    at: float


Message = Union[WindowsFound, ConfigsChanged, CaptureStatus, WorkerStatus, LogLine, DecisionMade, ActionExecuted]


# ---------- 界面 → 引擎 ----------


@dataclass(frozen=True)
class FindWindows:
    target_title: str


@dataclass(frozen=True)
class ResetWindows:
    """用最近一次 FindWindows 找到的窗口生成配置，整体替换 autoconfig.json。"""

    players: int
    is_auto_service: bool


@dataclass(frozen=True)
class StartAllCaptures:
    pass


@dataclass(frozen=True)
class StopAllCaptures:
    pass


@dataclass(frozen=True)
class StartCapture:
    trace_id: str


@dataclass(frozen=True)
class StopCapture:
    trace_id: str


@dataclass(frozen=True)
class UpdateAllAutoService:
    is_auto_service: bool


@dataclass(frozen=True)
class CheckPermissions:
    pass


Command = Union[
    FindWindows,
    ResetWindows,
    StartAllCaptures,
    StopAllCaptures,
    StartCapture,
    StopCapture,
    UpdateAllAutoService,
    CheckPermissions,
]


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
