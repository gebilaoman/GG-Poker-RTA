"""引擎：在独立线程里运行 asyncio 事件循环。

界面线程只调用 start / submit / shutdown。
引擎只通过 MessageQueue 向界面发送消息，不调用 Qt。

- 启动：先加载 VMOS pad 映射，再预热 Worker。
- 有窗口在捕获时，拒绝查找窗口。
- 全部开始：先停止现有捕获，再按配置启动。
- 退出：只取消截图任务，窗口配置保留。
"""

from __future__ import annotations

import asyncio
import logging
import threading
from typing import Optional

from capture.capture_service import CaptureService
from capture.models import WindowConfig, WindowInfo
from capture.setting_service import SettingService
from capture.window_config_builder import build_window_configs, reset_windows, update_all_auto_service
from decision.provider import PokeraiDecisionProvider
from engine.bus import (
    CheckPermissions,
    Command,
    ConfigsChanged,
    ConfigView,
    FindWindows,
    Message,
    MessageQueue,
    ResetWindows,
    StartAllCaptures,
    StartCapture,
    StopAllCaptures,
    StopCapture,
    UpdateAllAutoService,
    WindowsFound,
    WindowView,
    WorkerStatus,
)
from executor.vmos_executor import VmosExecutor
from infra.config import Config
from screen.proxy import screen_proxy
from vmos.cloud_api import VmosCloudApiClient
from vmos.pad_mapping import load_vmos_mapping
from vmos.window_size import STANDARD_WINDOW_SIZE, set_window_size

logger = logging.getLogger(__name__)

_STOP = object()


def window_view(info: WindowInfo) -> WindowView:
    return WindowView(
        title=info.title,
        left=info.box["left"],
        top=info.box["top"],
        width=info.size["width"],
        height=info.size["height"],
        alias=info.alias or "",
    )


def config_view(config: WindowConfig) -> ConfigView:
    return ConfigView(
        trace_id=config.trace_id,
        window=window_view(config.window_info),
        is_auto_service=config.is_auto_service,
        debug=config.debug,
    )


def build_executor(config: Config) -> Optional[VmosExecutor]:
    """[executor] click_enabled = true 且有云手机密钥时才点击。"""
    if not config.executor.click_enabled:
        logger.info("[Engine] 自动点击已关闭（[executor] click_enabled = false）")
        return None
    cfg = config.vmoscloud
    if not cfg.access_key or not cfg.secret_key:
        logger.warning("[Engine] 自动点击已打开，但没有配置 [vmoscloud] access_key / secret_key，不点击")
        return None
    client = VmosCloudApiClient(api_host=cfg.api_host, access_key=cfg.access_key, secret_key=cfg.secret_key,
                                timeout_s=15)
    logger.info("[Engine] 自动点击已打开：模式为\"自动执行\"的窗口会点击云手机")
    return VmosExecutor(client, poll_interval_s=config.executor.task_poll_interval_s,
                        max_polls=config.executor.max_task_polls)


class Engine:
    def __init__(
        self,
        config: Config,
        messages: MessageQueue,
        screen=screen_proxy,
        setting_service: Optional[SettingService] = None,
        capture_service: Optional[CaptureService] = None,
        load_pad_mapping=None,
        resize_window=set_window_size,
    ) -> None:
        self._config = config
        self._messages = messages
        self._screen = screen
        self._settings = setting_service or SettingService()
        self._capture = capture_service or CaptureService(
            setting_service=self._settings,
            screen=screen,
            emit=self._emit,
            capture_interval_ms=config.capture.interval_ms,
            debug=config.capture.debug,
            decision_provider=PokeraiDecisionProvider(config.pokerai),
            executor=build_executor(config),
        )
        self._load_pad_mapping = load_pad_mapping or self._load_pad_mapping_from_api
        self._resize_window = resize_window
        self._found_windows: list[WindowInfo] = []

        self._thread: threading.Thread | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._commands: asyncio.Queue[object] | None = None
        self._ready = threading.Event()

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

    def shutdown(self, timeout: float = 8.0) -> None:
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
        logger.info("引擎已启动，窗口配置文件：%s", self._settings.config_path)
        self._emit_configs()
        # 处理命令前先加载 VMOS pad 映射，再预热 Worker
        mapping = await asyncio.to_thread(self._load_pad_mapping)
        self._capture.set_vmos_mapping(mapping)
        await self._warm_up_worker()
        monitor = asyncio.create_task(self._watch_worker_status())

        while True:
            item = await self._commands.get()
            if item is _STOP:
                break
            try:
                await self._handle(item)  # type: ignore[arg-type]
            except Exception:
                logger.exception("处理命令失败：%r", item)

        monitor.cancel()
        await self._cancel_all_captures()
        logger.info("正在停止 Screen Worker")
        await asyncio.to_thread(self._screen.shutdown)
        self._emit_worker_status()

    async def _handle(self, command: Command) -> None:
        if isinstance(command, FindWindows):
            await self._find_windows(command.target_title)
        elif isinstance(command, ResetWindows):
            self._reset_windows(command)
        elif isinstance(command, StartAllCaptures):
            await self._start_all_captures()
        elif isinstance(command, StopAllCaptures):
            await self._capture.stop_all_captures()
            self._emit_configs()
        elif isinstance(command, StartCapture):
            await self._start_capture(command.trace_id)
        elif isinstance(command, StopCapture):
            await self._capture.stop_capture(command.trace_id)
            self._emit_configs()
        elif isinstance(command, UpdateAllAutoService):
            update_all_auto_service(self._settings, command.is_auto_service)
            self._emit_configs()
        elif isinstance(command, CheckPermissions):
            result = await self._screen.check_permissions(True)
            logger.info("屏幕权限检查结果：%s（授权后要重启 App）", result)
        else:
            logger.warning("未知命令：%r", command)
        self._emit_worker_status()

    # ---------- 各命令 ----------

    async def _find_windows(self, target_title: str) -> None:
        """查找标题包含 target_title 的窗口。有窗口在捕获时拒绝查找。"""
        logger.info(f"[Engine] 收到查找窗口请求，目标标题: {target_title}")
        running = [s for s in self._capture.capture_states.values() if s and s.is_capturing]
        if running:
            message = f"有 {len(running)} 个捕获任务正在运行，请先停止所有捕获任务后再查找新窗口"
            logger.warning(f"[Engine] {message}")
            self._emit(WindowsFound(target_title, (), message, ok=False))
            return

        windows = await self._capture._find_all_matched_window_async(target_title)
        windows = await self._fix_window_sizes(target_title, list(windows or []))
        self._found_windows = windows
        if not self._found_windows:
            message = f"No windows found matching '{target_title}'"
        else:
            message = f"Found {len(self._found_windows)} matching windows"
        logger.info(f"[Engine] {message}")
        self._emit(
            WindowsFound(target_title, tuple(window_view(w) for w in self._found_windows), message)
        )

    async def _fix_window_sizes(self, target_title: str, windows: list[WindowInfo]) -> list[WindowInfo]:
        """尺寸不是 520×933 的窗口，先设成 520×933，再重新查找，以实际尺寸和位置为准。"""
        width, height = STANDARD_WINDOW_SIZE
        wrong = [w for w in windows if (w.size["width"], w.size["height"]) != (width, height)]
        if not wrong:
            return windows
        for w in wrong:
            logger.info(
                f"[Engine] 窗口 {w.title} 尺寸为 {w.size['width']}×{w.size['height']}，设为 {width}×{height}"
            )
            await self._resize_window(w.title, width, height)
        windows = list(await self._capture._find_all_matched_window_async(target_title) or [])
        for w in windows:
            if (w.size["width"], w.size["height"]) != (width, height):
                logger.warning(
                    f"[Engine] 窗口 {w.title} 尺寸仍为 {w.size['width']}×{w.size['height']}，"
                    f"识别需要 {width}×{height}。请检查辅助功能权限"
                )
        return windows

    def _reset_windows(self, command: ResetWindows) -> None:
        """用最近一次找到的窗口生成配置，整体替换 autoconfig.json。"""
        if not self._found_windows:
            logger.error("[Engine] 没有可用的窗口配置。请先查找窗口")
            return
        configs = build_window_configs(self._found_windows, command.is_auto_service)
        result = reset_windows(self._settings, configs, command.players)
        logger.info(f"[Engine] 成功重置 {result.success_count} 个窗口配置（失败 {result.error_count}）")
        self._emit_configs()

    async def _start_all_captures(self) -> None:
        """先停止现有捕获，再按配置启动全部窗口。"""
        logger.info("[Engine] 收到启动所有窗口捕获请求")
        if self._capture.capture_states:
            logger.info(f"[Engine] 检测到 {len(self._capture.capture_states)} 个现有捕获状态，先执行清理")
            await self._capture.stop_all_captures()
        results = await self._capture.start_all_captures()
        logger.info(f"[Engine] 启动所有窗口捕获完成，结果: {results}")
        self._emit_configs()

    async def _start_capture(self, trace_id: str) -> None:
        """按 trace_id 取配置，启动这个窗口的捕获。"""
        config = self._settings.get_window_config(trace_id)
        if config is None:
            logger.error(f"[Engine] 未找到窗口配置: {trace_id}")
            return
        await self._capture.start_capture(
            window_title=config.window_info.title,
            debug=config.debug,
            trace_id=trace_id,
            window_info=config.window_info,
            is_auto_service=config.is_auto_service,
        )

    # ---------- 生命周期 ----------

    def _load_pad_mapping_from_api(self) -> dict[str, str]:
        cfg = self._config.vmoscloud
        if not cfg.access_key or not cfg.secret_key:
            logger.warning("[Engine] 没有配置 [vmoscloud] access_key / secret_key，跳过 VMOS pad 映射加载")
            return {}
        client = VmosCloudApiClient(
            api_host=cfg.api_host, access_key=cfg.access_key, secret_key=cfg.secret_key, timeout_s=15
        )
        return load_vmos_mapping(client)

    async def _warm_up_worker(self) -> None:
        """预热屏幕 Worker，确保处理命令时子进程已启动"""
        self._emit(WorkerStatus(state="STARTING"))
        ok = await asyncio.to_thread(self._screen.ensure_worker_running)
        if ok:
            logger.info("[Engine] 屏幕Worker预热完成")
        else:
            logger.warning("[Engine] 屏幕Worker预热失败")
        self._emit_worker_status()

    async def _watch_worker_status(self, interval_s: float = 1.0) -> None:
        """每秒检查一次 Worker 状态，变化时通知界面"""
        last = None
        while True:
            current = self._screen.worker_state()
            if current != last:
                last = current
                self._emit_worker_status()
            await asyncio.sleep(interval_s)

    async def _cancel_all_captures(self) -> None:
        """退出时只取消截图任务，不调用 stop_capture，所以窗口配置保留。"""
        for state in list(self._capture.capture_states.values()):
            state.is_capturing = False
            if state.capture_task:
                state.capture_task.cancel()
                try:
                    await state.capture_task
                except (asyncio.CancelledError, Exception):
                    pass

    # ---------- 消息 ----------

    def _emit_configs(self) -> None:
        configs = self._settings.get_all_configs()
        self._emit(
            ConfigsChanged(
                configs=tuple(config_view(c) for c in configs),
                players=self._settings.get_players_config(),
            )
        )

    def _emit_worker_status(self) -> None:
        state, restart_count = self._screen.worker_state()
        self._emit(
            WorkerStatus(
                state=state,
                restart_count=restart_count,
                last_error=self._screen.get_last_worker_error(),
            )
        )

    def _emit(self, message: Message) -> None:
        self._messages.put(message)
