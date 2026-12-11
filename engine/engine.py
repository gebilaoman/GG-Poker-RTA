"""引擎：在独立线程里运行 asyncio 事件循环。

界面线程只调用 start / submit / shutdown。
引擎只通过 MessageQueue 向界面发送消息，不调用 Qt。
"""

from __future__ import annotations

import asyncio
import logging
import threading
from typing import Callable

from engine.bus import (
    Command,
    DiscoverWindows,
    Message,
    MessageQueue,
    Mode,
    RequestScreenPermission,
    SessionState,
    SessionStatus,
    SetMode,
    StartSession,
    StopSession,
    WindowsDiscovered,
)
from infra.config import Config
from screen import discovery

logger = logging.getLogger(__name__)

_STOP = object()

DiscoverFn = Callable[[str], discovery.DiscoveryResult]
RequestPermissionFn = Callable[[], bool]


class Engine:
    def __init__(
        self,
        config: Config,
        messages: MessageQueue,
        discover: DiscoverFn = discovery.discover_windows,
        request_permission: RequestPermissionFn = discovery.request_screen_capture_access,
    ) -> None:
        self._config = config
        self._messages = messages
        self._discover = discover
        self._request_permission = request_permission

        self._thread: threading.Thread | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._commands: asyncio.Queue[object] | None = None
        self._ready = threading.Event()

        self._status = SessionStatus.IDLE
        self._mode = Mode(config.app.default_mode)
        self._window_title: str | None = None
        self._pad_code: str | None = None

    # ---------- 界面线程调用 ----------

    def start(self, timeout: float = 5.0) -> None:
        if self._thread is not None:
            raise RuntimeError("引擎已经启动")
        self._thread = threading.Thread(target=self._run, name="engine", daemon=True)
        self._thread.start()
        if not self._ready.wait(timeout):
            raise RuntimeError("引擎线程启动超时")

    def submit(self, command: Command) -> None:
        self._post(command)

    def shutdown(self, timeout: float = 5.0) -> None:
        if self._thread is None:
            return
        self._post(_STOP)
        self._thread.join(timeout)
        if self._thread.is_alive():
            logger.warning("引擎线程没有在 %.1fs 内退出", timeout)

    def _post(self, item: object) -> None:
        loop, commands = self._loop, self._commands
        if loop is None or commands is None or loop.is_closed():
            logger.warning("引擎没有运行，丢弃命令：%r", item)
            return
        try:
            loop.call_soon_threadsafe(commands.put_nowait, item)
        except RuntimeError:  # 事件循环刚好关闭
            logger.warning("引擎正在退出，丢弃命令：%r", item)

    # ---------- 引擎线程 ----------

    def _run(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        self._commands = asyncio.Queue()
        self._ready.set()
        try:
            loop.run_until_complete(self._main())
        except Exception:
            logger.exception("引擎主循环异常退出")
        finally:
            loop.close()
            logger.info("引擎线程已退出")

    async def _main(self) -> None:
        assert self._commands is not None
        logger.info("引擎已启动，模式=%s", self._mode.value)
        self._emit_session_state()
        await self._handle(DiscoverWindows())

        while True:
            item = await self._commands.get()
            if item is _STOP:
                break
            try:
                await self._handle(item)  # type: ignore[arg-type]
            except Exception:
                logger.exception("处理命令失败：%r", item)

        if self._status is SessionStatus.RUNNING:
            await self._handle(StopSession())

    async def _handle(self, command: Command) -> None:
        if isinstance(command, DiscoverWindows):
            await self._discover_windows()
        elif isinstance(command, RequestScreenPermission):
            granted = await asyncio.to_thread(self._request_permission)
            logger.info("屏幕录制权限请求结果：%s（授权后要重启 App）", granted)
        elif isinstance(command, StartSession):
            self._start_session(command)
        elif isinstance(command, StopSession):
            self._stop_session()
        elif isinstance(command, SetMode):
            self._mode = command.mode
            logger.info("模式切换为 %s", self._mode.value)
            self._emit_session_state()
        else:
            logger.warning("未知命令：%r", command)

    async def _discover_windows(self) -> None:
        keyword = self._config.capture.window_keyword
        result = await asyncio.to_thread(self._discover, keyword)
        pad_codes = {
            w.title: self._config.vmos.pad_codes[w.title]
            for w in result.windows
            if w.title in self._config.vmos.pad_codes
        }
        logger.info("发现 %d 个窗口（关键字=%r）", len(result.windows), keyword)
        if result.error:
            logger.warning(result.error)
        self._emit(
            WindowsDiscovered(
                windows=result.windows,
                pad_codes=pad_codes,
                permission_ok=result.permission_ok,
                error=result.error,
            )
        )

    def _start_session(self, command: StartSession) -> None:
        if self._status is not SessionStatus.IDLE:
            logger.warning("已有会话在运行，先停止再开始")
            return
        self._status = SessionStatus.RUNNING
        self._mode = command.mode
        self._window_title = command.window_title
        self._pad_code = command.pad_code or None
        if not self._pad_code:
            logger.warning("没有 pad_code：仅建议模式可以运行，自动执行模式无法下发动作")
        logger.info(
            "会话开始：窗口=%s pad_code=%s 模式=%s（截图循环在 M2 实现）",
            self._window_title,
            self._pad_code,
            self._mode.value,
        )
        self._emit_session_state()

    def _stop_session(self) -> None:
        if self._status is SessionStatus.IDLE:
            return
        logger.info("会话停止：窗口=%s", self._window_title)
        self._status = SessionStatus.IDLE
        self._window_title = None
        self._pad_code = None
        self._emit_session_state()

    def _emit_session_state(self) -> None:
        self._emit(
            SessionState(
                status=self._status,
                mode=self._mode,
                window_title=self._window_title,
                pad_code=self._pad_code,
            )
        )

    def _emit(self, message: Message) -> None:
        self._messages.put(message)
