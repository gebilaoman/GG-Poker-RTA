"""
Worker Manager - 管理 Screen Worker 进程的生命周期

此模块负责：
1. 启动和停止 Worker 进程
2. Watchdog 心跳监控 - 检测 Worker freeze
3. 自动重启 - Worker freeze 时 kill 并重新启动
4. IPC 通信 - 通过 Pipe 与 Worker 通信
5. 重启告警 - 通过 set_alert 注入的函数发送

设计目标：
- 主进程永不 freeze
- Worker freeze 时自动恢复
"""

import asyncio
import os
import signal
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from multiprocessing import Pipe, Process
from multiprocessing.connection import Connection
import logging
import socket
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger(__name__)

AlertFn = Callable[[str], None]


class WorkerLifecycleState(str, Enum):
    STOPPED = "STOPPED"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    STOPPING = "STOPPING"
    RESTARTING = "RESTARTING"


LIFECYCLE_ERROR_MESSAGES = {
    WorkerLifecycleState.STOPPED: "Worker stopped",
    WorkerLifecycleState.STARTING: "Worker starting",
    WorkerLifecycleState.STOPPING: "Worker stopping",
    WorkerLifecycleState.RESTARTING: "Worker restarting",
}


@dataclass
class WorkerSession:
    generation: int
    process: Process
    parent_conn: Connection
    child_conn: Optional[Connection] = None
    response_listener_thread: Optional[threading.Thread] = None
    response_listener_running: bool = False
    watchdog_thread: Optional[threading.Thread] = None
    watchdog_running: bool = False


class WorkerManager:
    """
    Worker 进程管理器 - 单例模式

    职责：
    - 管理 Screen Worker 进程的生命周期
    - 通过 Watchdog 监控 Worker 健康状态
    - 处理 Worker freeze 时的自动重启
    - 提供同步和异步的 RPC 调用接口
    """

    _instance = None
    _lock = threading.Lock()

    # Watchdog 配置
    HEARTBEAT_INTERVAL = 5.0
    HEARTBEAT_TIMEOUT = 6.0
    REQUEST_TIMEOUT = 12.0
    MAX_RESTART_COUNT = 10
    RESTART_COOLDOWN = 1.0

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self._initialized = True

        # 对外兼容的公开引用
        self.worker_process: Optional[Process] = None
        self.parent_conn: Optional[Connection] = None
        self.child_conn: Optional[Connection] = None
        self.is_running = False
        self.watchdog_thread: Optional[threading.Thread] = None
        self.response_listener_thread: Optional[threading.Thread] = None

        self.last_heartbeat_time = 0.0
        self.restart_count = 0
        self.monitor_enabled = False

        # 生命周期管理
        self._state = WorkerLifecycleState.STOPPED
        self._active_session: Optional[WorkerSession] = None
        self._next_generation = 0
        self._lifecycle_lock = threading.RLock()
        self._state_changed = threading.Condition(self._lifecycle_lock)

        # 请求响应映射
        self.pending_requests: Dict[str, Dict[str, Any]] = {}
        self.pending_requests_lock = threading.Lock()
        self.pending_sync_requests: Dict[str, Dict[str, Any]] = {}
        self._send_lock = threading.Lock()

        # 重启协调
        self.restart_lock = threading.Lock()
        self.restart_in_progress = False
        self.pending_restart_reasons = []
        self.last_restart_completed_at = 0.0

        # 告警：由上层注入（例如飞书），没有注入时只写日志
        self._alert: Optional[AlertFn] = None
        self._client_label = socket.gethostname()

        logger.info("[WorkerManager] 初始化完成")

    def get_lifecycle_state(self) -> str:
        with self._state_changed:
            return self._state.value

    def is_lifecycle_error(self, error_msg: Optional[str]) -> bool:
        message = (error_msg or "").strip()
        if not message:
            return False
        return any(token in message for token in LIFECYCLE_ERROR_MESSAGES.values())

    def start(self) -> bool:
        """启动 Worker 进程和监控线程"""
        session, error = self._get_or_start_session(self.REQUEST_TIMEOUT)
        if session:
            return True
        if error:
            logger.error(f"[WorkerManager] 启动 Worker 失败: {error}")
        return False

    def stop(self):
        """停止 Worker 进程和监控线程"""
        logger.info("[WorkerManager] 正在停止 Worker...")

        session_to_stop: Optional[WorkerSession] = None
        with self._state_changed:
            while self._state in (WorkerLifecycleState.STARTING, WorkerLifecycleState.RESTARTING):
                self._state_changed.wait(timeout=0.1)

            if self._state == WorkerLifecycleState.STOPPED and self._active_session is None:
                self.monitor_enabled = False
                self._sync_public_session_refs_locked()
                logger.info("[WorkerManager] Worker 已停止")
                return

            self.monitor_enabled = False
            session_to_stop = self._detach_active_session_locked(WorkerLifecycleState.STOPPING)
            self._state_changed.notify_all()

        self._release_pending_requests(LIFECYCLE_ERROR_MESSAGES[WorkerLifecycleState.STOPPED])

        if session_to_stop:
            self._shutdown_session(session_to_stop)

        with self._state_changed:
            self._state = WorkerLifecycleState.STOPPED
            self._sync_public_session_refs_locked()
            self._state_changed.notify_all()

        logger.info("[WorkerManager] Worker 已停止")

    def set_alert(self, alert: Optional[AlertFn], client_label: Optional[str] = None):
        """注入告警函数。alert 必须不阻塞太久，失败时自己处理异常。"""
        self._alert = alert
        if client_label:
            self._client_label = client_label

    def _notify_feishu(self, title: str, detail: str, data: Dict[str, Any] = None):
        """发送告警，失败不影响主流程"""
        if not self._alert:
            return
        try:
            parts = [title, detail]
            if data:
                data["Client ID"] = self._client_label
                for key, value in data.items():
                    parts.append(f"{key}: {value}")
            self._alert("\n".join(parts))
        except Exception as e:
            logger.warning(f"[WorkerManager] 发送飞书通知失败: {e}")

    def _format_restart_reasons(self, reasons: list) -> str:
        if not reasons:
            return "未提供"
        formatted = []
        for item in reasons:
            prefix = "合并" if item.get("coalesced") else "触发"
            ts = datetime.fromtimestamp(item.get("time", time.time())).strftime("%H:%M:%S")
            reason = item.get("reason") or "未提供"
            formatted.append(f"[{prefix}] {ts} {reason}")
        return "；".join(formatted)

    def _restart_worker(self):
        with self.restart_lock:
            reasons_snapshot = list(self.pending_restart_reasons)

        with self._state_changed:
            current_session = self._active_session
            current_pid = current_session.process.pid if current_session else "unknown"

        if self.restart_count >= self.MAX_RESTART_COUNT:
            logger.error(f"[WorkerManager] Worker 重启次数已达上限 ({self.MAX_RESTART_COUNT})，停止重启")
            self._notify_feishu(
                "⚠️ Worker 重启失败",
                f"{self._client_label} 达到最大重启次数 {self.MAX_RESTART_COUNT}",
                {"pid": current_pid},
            )
            return False

        attempt_number = self.restart_count + 1
        reason_text = self._format_restart_reasons(reasons_snapshot)
        previous_monitor_enabled = self.monitor_enabled

        logger.warning(f"[WorkerManager] 正在重启 Worker (第 {attempt_number} 次)...")

        session_to_stop: Optional[WorkerSession] = None
        with self._state_changed:
            while self._state in (WorkerLifecycleState.STARTING, WorkerLifecycleState.STOPPING):
                self._state_changed.wait(timeout=0.1)

            self.monitor_enabled = False
            session_to_stop = self._detach_active_session_locked(WorkerLifecycleState.RESTARTING)
            self._state_changed.notify_all()

        self._release_pending_requests(LIFECYCLE_ERROR_MESSAGES[WorkerLifecycleState.RESTARTING])

        if session_to_stop:
            self._shutdown_session(session_to_stop)

        time.sleep(self.RESTART_COOLDOWN)

        session, error = self._bootstrap_session(self.REQUEST_TIMEOUT)
        self.restart_count = attempt_number

        if session is None:
            with self._state_changed:
                self._state = WorkerLifecycleState.STOPPED
                self._sync_public_session_refs_locked()
                self._state_changed.notify_all()

            logger.error("[WorkerManager] Worker 重启失败：start 阶段未完成")
            self._notify_feishu(
                "❌ Worker 重启失败",
                f"{self._client_label} start 阶段未完成/心跳失败",
                {"尝试次数": attempt_number, "触发原因": reason_text, "错误": error or "未知"},
            )
            return False

        with self._state_changed:
            self._publish_session_locked(session)
            self._state = WorkerLifecycleState.RUNNING
            self._sync_public_session_refs_locked()
            self._state_changed.notify_all()

        if previous_monitor_enabled:
            self.enable_watchdog_monitor("restart")

        with self.restart_lock:
            reasons_snapshot = list(self.pending_restart_reasons)

        merged_count = max(0, len(reasons_snapshot) - 1)
        self.last_restart_completed_at = time.time()
        logger.info(f"[WorkerManager] Worker 重启成功，新 PID: {session.process.pid}, 合并请求: {merged_count}")
        self._notify_feishu(
            "✅ Worker 重启成功",
            f"{self._client_label} Worker 已重新启动并进入运行状态",
            {
                "新PID": session.process.pid,
                "已重启次数": self.restart_count,
                "合并请求数": merged_count,
                "触发原因": self._format_restart_reasons(reasons_snapshot),
            },
        )
        return True

    def request_restart(self, reason: str = "") -> bool:
        """对外暴露的重启请求接口，避免上层直接调用私有方法"""
        now = time.time()
        reason_text = reason or "未提供"

        with self.restart_lock:
            entry = {"time": now, "reason": reason_text, "coalesced": False}
            if self.restart_in_progress:
                entry["coalesced"] = True
                self.pending_restart_reasons.append(entry)
                logger.warning(f"[WorkerManager] 正在重启中，合并重启请求（不重复执行）: {reason_text}")
                return False

            self.restart_in_progress = True
            self.pending_restart_reasons = [entry]
            logger.warning(f"[WorkerManager] 收到重启请求，原因: {reason_text}")

        try:
            return self._restart_worker()
        finally:
            with self.restart_lock:
                coalesced = [r for r in self.pending_restart_reasons if r.get("coalesced")]
                if coalesced:
                    logger.info(
                        f"[WorkerManager] 本次重启期间合并 {len(coalesced)} 个额外重启请求: "
                        f"{self._format_restart_reasons(coalesced)}"
                    )
                self.pending_restart_reasons.clear()
                self.restart_in_progress = False

    def enable_watchdog_monitor(self, reason: str = ""):
        with self._state_changed:
            self.monitor_enabled = True
            self.last_heartbeat_time = time.time()
        logger.info(f"[WorkerManager] 已启用Watchdog监控，原因: {reason or '未提供'}")

    def _response_listener_loop(self, session: WorkerSession):
        logger.info("[WorkerManager] 响应监听启动")

        while session.response_listener_running:
            try:
                if not session.parent_conn.poll(timeout=0.1):
                    continue

                response = session.parent_conn.recv()
                if not isinstance(response, dict):
                    logger.warning(f"[WorkerManager] 收到无效响应格式: {type(response)}")
                    continue

                request_id = response.get("request_id")
                if not request_id:
                    logger.warning("[WorkerManager] 响应缺少 request_id")
                    continue

                with self.pending_requests_lock:
                    async_waiter = self.pending_requests.pop(request_id, None)
                    sync_waiter = None
                    if async_waiter is None:
                        sync_waiter = self.pending_sync_requests.pop(request_id, None)

                if async_waiter:
                    self._resolve_async_waiter(async_waiter, response)
                elif sync_waiter:
                    sync_waiter["response"] = response
                    sync_waiter["event"].set()
                else:
                    logger.debug(f"[WorkerManager] 收到未知 request_id 的响应: {request_id}")

            except EOFError:
                logger.warning("[WorkerManager] Worker 连接已关闭")
                break
            except OSError as e:
                if session.response_listener_running:
                    logger.warning(f"[WorkerManager] 响应监听终止: {e}")
                break
            except Exception as e:
                if session.response_listener_running:
                    logger.error(f"[WorkerManager] 响应监听异常: {e}")
                break

        session.response_listener_running = False
        with self._state_changed:
            if self._active_session is session:
                self.response_listener_thread = None
        logger.info("[WorkerManager] 响应监听停止")

    def _watchdog_loop(self, session: WorkerSession):
        logger.info("[WorkerManager] Watchdog 监控启动")

        while session.watchdog_running:
            try:
                time.sleep(self.HEARTBEAT_INTERVAL)
                if not session.watchdog_running:
                    break

                with self._state_changed:
                    if self._active_session is not session or self._state != WorkerLifecycleState.RUNNING:
                        break

                result = self._call_sync_on_session(session, "ping", timeout=self.REQUEST_TIMEOUT)
                if result and result.get("success"):
                    self.last_heartbeat_time = time.time()
                    if self.restart_count > 0:
                        logger.info("[WorkerManager] Worker 恢复正常，重置重启计数")
                        self.restart_count = 0
                else:
                    logger.warning(f"[WorkerManager] 心跳响应异常: {result}")

                if not self.monitor_enabled:
                    continue

                if time.time() - self.last_heartbeat_time > self.HEARTBEAT_TIMEOUT:
                    logger.error(
                        f"[WorkerManager] Worker 心跳超时，可能已 freeze，上次心跳时间: {self.last_heartbeat_time}"
                    )
                    self.request_restart("心跳超时，可能已 freeze")
                    break

            except Exception as e:
                logger.error(f"[WorkerManager] Watchdog 循环异常: {e}")

        session.watchdog_running = False
        with self._state_changed:
            if self._active_session is session:
                self.watchdog_thread = None
        logger.info("[WorkerManager] Watchdog 监控停止")

    def _blocking_call_on_connection(
        self,
        conn: Connection,
        cmd: str,
        args: Dict = None,
        timeout: float = None,
    ) -> Dict:
        if timeout is None:
            timeout = self.REQUEST_TIMEOUT

        request_id = str(uuid.uuid4())
        request = {"cmd": cmd, "args": args or {}, "request_id": request_id}

        try:
            with self._send_lock:
                conn.send(request)

            start_time = time.time()
            while time.time() - start_time < timeout:
                if conn.poll(timeout=0.1):
                    response = conn.recv()
                    if response.get("request_id") == request_id:
                        return response
            return {"success": False, "error": "Request timeout"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _call_sync_on_session(
        self,
        session: WorkerSession,
        cmd: str,
        args: Dict = None,
        timeout: float = None,
    ) -> Dict:
        if timeout is None:
            timeout = self.REQUEST_TIMEOUT

        request_id = str(uuid.uuid4())
        request = {"cmd": cmd, "args": args or {}, "request_id": request_id}

        waiter = {"event": threading.Event(), "response": None}
        with self.pending_requests_lock:
            self.pending_sync_requests[request_id] = waiter

        try:
            with self._send_lock:
                session.parent_conn.send(request)

            if waiter["event"].wait(timeout):
                return waiter["response"] or {"success": False, "error": "Empty response"}
            return {"success": False, "error": "Request timeout"}
        except Exception as e:
            return {"success": False, "error": str(e)}
        finally:
            with self.pending_requests_lock:
                self.pending_sync_requests.pop(request_id, None)

    def call_sync(self, cmd: str, args: Dict = None, timeout: float = None) -> Dict:
        if timeout is None:
            timeout = self.REQUEST_TIMEOUT

        session, error = self._get_or_start_session(timeout)
        if session is None:
            return {"success": False, "error": error or "Worker not running and failed to start"}

        return self._call_sync_on_session(session, cmd, args=args, timeout=timeout)

    async def call_async(self, cmd: str, args: Dict = None, timeout: float = None) -> Dict:
        if timeout is None:
            timeout = self.REQUEST_TIMEOUT

        session, error = self._get_or_start_session(timeout)
        if session is None:
            return {"success": False, "error": error or "Worker not running and failed to start"}

        request_id = str(uuid.uuid4())
        request = {"cmd": cmd, "args": args or {}, "request_id": request_id}

        loop = asyncio.get_event_loop()
        future = loop.create_future()

        with self.pending_requests_lock:
            self.pending_requests[request_id] = {"future": future, "loop": loop}

        try:
            with self._send_lock:
                session.parent_conn.send(request)

            return await asyncio.wait_for(future, timeout=timeout)
        except asyncio.TimeoutError:
            with self.pending_requests_lock:
                self.pending_requests.pop(request_id, None)
            return {"success": False, "error": "Request timeout"}
        except Exception as e:
            with self.pending_requests_lock:
                self.pending_requests.pop(request_id, None)
            return {"success": False, "error": str(e)}

    def ensure_running(self) -> bool:
        session, _ = self._get_or_start_session(self.REQUEST_TIMEOUT)
        return session is not None

    def _resolve_async_waiter(self, waiter: Dict[str, Any], response: Dict[str, Any]):
        future = waiter.get("future")
        loop = waiter.get("loop")
        if not future or future.done():
            return
        try:
            if loop and not loop.is_closed() and loop.is_running():
                loop.call_soon_threadsafe(lambda: future.set_result(response) if not future.done() else None)
            else:
                future.set_result(response)
        except Exception:
            pass

    def _release_pending_requests(self, error_message: str):
        with self.pending_requests_lock:
            async_waiters = list(self.pending_requests.values())
            sync_waiters = list(self.pending_sync_requests.values())
            self.pending_requests.clear()
            self.pending_sync_requests.clear()

        response = {"success": False, "error": error_message}
        for waiter in async_waiters:
            self._resolve_async_waiter(waiter, response)

        for waiter in sync_waiters:
            waiter["response"] = response
            waiter["event"].set()

    def _state_error(self, state: WorkerLifecycleState) -> str:
        return LIFECYCLE_ERROR_MESSAGES.get(state, "Worker stopped")

    def _sync_public_session_refs_locked(self):
        session = self._active_session
        self.worker_process = session.process if session else None
        self.parent_conn = session.parent_conn if session else None
        self.child_conn = session.child_conn if session else None
        self.watchdog_thread = session.watchdog_thread if session else None
        self.response_listener_thread = session.response_listener_thread if session else None
        self.is_running = (
            self._state == WorkerLifecycleState.RUNNING
            and session is not None
            and session.process.is_alive()
        )

    def _detach_active_session_locked(self, next_state: WorkerLifecycleState) -> Optional[WorkerSession]:
        session = self._active_session
        self._active_session = None
        self._state = next_state
        self._sync_public_session_refs_locked()
        return session

    def _publish_session_locked(self, session: WorkerSession):
        self._active_session = session
        self.last_heartbeat_time = time.time()
        self.monitor_enabled = False
        self._start_response_listener_locked(session)
        self._start_watchdog_locked(session)
        self._sync_public_session_refs_locked()

    def _start_response_listener_locked(self, session: WorkerSession):
        session.response_listener_running = True
        session.response_listener_thread = threading.Thread(
            target=self._response_listener_loop,
            args=(session,),
            daemon=True,
            name=f"WorkerResponseListener-{session.generation}",
        )
        session.response_listener_thread.start()

    def _start_watchdog_locked(self, session: WorkerSession):
        session.watchdog_running = True
        session.watchdog_thread = threading.Thread(
            target=self._watchdog_loop,
            args=(session,),
            daemon=True,
            name=f"WorkerWatchdog-{session.generation}",
        )
        session.watchdog_thread.start()

    def _bootstrap_session(self, timeout: Optional[float]) -> tuple[Optional[WorkerSession], Optional[str]]:
        parent_conn, child_conn = Pipe()
        session: Optional[WorkerSession] = None

        try:
            from screen.worker import worker_main

            with self._state_changed:
                self._next_generation += 1
                generation = self._next_generation

            process = Process(target=worker_main, args=(child_conn,), daemon=True)
            process.start()
            session = WorkerSession(
                generation=generation,
                process=process,
                parent_conn=parent_conn,
                child_conn=child_conn,
            )
            logger.info(f"[WorkerManager] Worker 进程已启动，PID: {process.pid}")

            try:
                child_conn.close()
                session.child_conn = None
            except Exception:
                pass

            time.sleep(1.0)
            heartbeat_timeout = timeout if timeout and timeout > 0 else self.REQUEST_TIMEOUT
            result = self._blocking_call_on_connection(parent_conn, "ping", timeout=heartbeat_timeout)
            if result and result.get("success"):
                logger.info("[WorkerManager] Worker 初始心跳成功")
                return session, None

            logger.error(f"[WorkerManager] Worker 初始心跳失败: {result}")
            self._shutdown_session(session)
            return None, (result or {}).get("error") or "Worker initial heartbeat failed"
        except Exception as e:
            logger.error(f"[WorkerManager] Worker 初始心跳异常: {e}")
            if session is not None:
                self._shutdown_session(session)
            else:
                try:
                    parent_conn.close()
                except Exception:
                    pass
                try:
                    child_conn.close()
                except Exception:
                    pass
            return None, str(e)

    def _shutdown_session(self, session: WorkerSession):
        session.response_listener_running = False
        session.watchdog_running = False

        if session.parent_conn:
            try:
                session.parent_conn.send(
                    {"cmd": "shutdown", "args": {}, "request_id": str(uuid.uuid4())}
                )
            except Exception:
                pass

        if session.process and session.process.is_alive():
            session.process.join(timeout=1.0)
            if session.process.is_alive():
                logger.warning("[WorkerManager] Worker 未响应关闭命令，强制终止")
                self._kill_process(session.process)

        if session.parent_conn:
            try:
                session.parent_conn.close()
            except Exception:
                pass

        if session.child_conn:
            try:
                session.child_conn.close()
            except Exception:
                pass

        current = threading.current_thread()
        if (
            session.watchdog_thread
            and session.watchdog_thread.is_alive()
            and session.watchdog_thread != current
        ):
            session.watchdog_thread.join(timeout=1.0)

        if (
            session.response_listener_thread
            and session.response_listener_thread.is_alive()
            and session.response_listener_thread != current
        ):
            session.response_listener_thread.join(timeout=1.0)

    def _kill_process(self, process: Process):
        if process and process.pid:
            try:
                os.kill(process.pid, signal.SIGKILL)
                logger.warning(f"[WorkerManager] 已强制终止 Worker 进程 PID: {process.pid}")
            except ProcessLookupError:
                pass
            except Exception as e:
                logger.error(f"[WorkerManager] 终止 Worker 进程失败: {e}")

    def _get_or_start_session(self, timeout: float) -> tuple[Optional[WorkerSession], Optional[str]]:
        deadline = time.monotonic() + max(timeout, 0.0)

        while True:
            should_bootstrap = False
            with self._state_changed:
                session = self._active_session
                if (
                    self._state == WorkerLifecycleState.RUNNING
                    and session is not None
                    and session.process.is_alive()
                ):
                    self._sync_public_session_refs_locked()
                    return session, None

                if self._state == WorkerLifecycleState.RUNNING and (
                    session is None or not session.process.is_alive()
                ):
                    self._active_session = None
                    self._state = WorkerLifecycleState.STOPPED
                    self._sync_public_session_refs_locked()
                    self._state_changed.notify_all()
                    continue

                if self._state == WorkerLifecycleState.STOPPED:
                    self._state = WorkerLifecycleState.STARTING
                    self._sync_public_session_refs_locked()
                    self._state_changed.notify_all()
                    should_bootstrap = True
                else:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        return None, self._state_error(self._state)
                    self._state_changed.wait(timeout=min(0.1, remaining))
                    continue

            if should_bootstrap:
                session, error = self._bootstrap_session(timeout)
                with self._state_changed:
                    if session is None:
                        self._state = WorkerLifecycleState.STOPPED
                        self._sync_public_session_refs_locked()
                        self._state_changed.notify_all()
                        return None, error

                    self._publish_session_locked(session)
                    self._state = WorkerLifecycleState.RUNNING
                    self._sync_public_session_refs_locked()
                    self._state_changed.notify_all()
                    return session, None


_worker_manager: Optional[WorkerManager] = None


def get_worker_manager() -> WorkerManager:
    global _worker_manager
    if _worker_manager is None:
        _worker_manager = WorkerManager()
    return _worker_manager
