"""WorkerManager 生命周期测试。
"""

import asyncio
import errno
import threading
import time

import pytest


class _FakeProcess:
    def __init__(self, pid: int):
        self.pid = pid
        self._alive = True

    def is_alive(self):
        return self._alive

    def join(self, timeout=None):
        return None


class _FakeConnection:
    def __init__(self):
        self.closed = False

    def send(self, payload):
        return None

    def close(self):
        self.closed = True

    def poll(self, timeout=0.0):
        return False

    def recv(self):
        raise EOFError()


def _make_session(worker_manager_module, pid: int, generation: int):
    return worker_manager_module.WorkerSession(
        generation=generation,
        process=_FakeProcess(pid),
        parent_conn=_FakeConnection(),
        child_conn=None,
    )


@pytest.fixture
def fresh_manager(monkeypatch):
    import screen.manager as worker_manager_module

    worker_manager_module._worker_manager = None
    worker_manager_module.WorkerManager._instance = None

    manager = worker_manager_module.WorkerManager()
    manager.REQUEST_TIMEOUT = 0.2
    manager.RESTART_COOLDOWN = 0.0
    alerts = []
    manager.set_alert(alerts.append, "test-host")

    yield manager, worker_manager_module

    try:
        with manager._state_changed:
            manager._active_session = None
            manager._state = worker_manager_module.WorkerLifecycleState.STOPPED
            manager._sync_public_session_refs_locked()
            manager._state_changed.notify_all()
        manager._release_pending_requests("Worker stopped")
    finally:
        worker_manager_module._worker_manager = None
        worker_manager_module.WorkerManager._instance = None


def test_concurrent_start_bootstraps_only_once(monkeypatch, fresh_manager):
    manager, worker_manager_module = fresh_manager
    bootstrap_calls = []

    def fake_bootstrap(timeout):
        bootstrap_calls.append(timeout)
        time.sleep(0.05)
        return _make_session(worker_manager_module, 1001, 1), None

    monkeypatch.setattr(manager, "_bootstrap_session", fake_bootstrap)
    monkeypatch.setattr(manager, "_start_response_listener_locked", lambda session: None)
    monkeypatch.setattr(manager, "_start_watchdog_locked", lambda session: None)

    results = []
    threads = [threading.Thread(target=lambda: results.append(manager.start())) for _ in range(5)]

    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert results == [True, True, True, True, True]
    assert len(bootstrap_calls) == 1
    assert manager.is_running is True
    assert manager.worker_process.pid == 1001


def test_request_restart_does_not_kill_replacement_session(monkeypatch, fresh_manager):
    manager, worker_manager_module = fresh_manager
    old_session = _make_session(worker_manager_module, 2001, 1)

    with manager._state_changed:
        manager._active_session = old_session
        manager._state = worker_manager_module.WorkerLifecycleState.RUNNING
        manager._sync_public_session_refs_locked()

    stopped_pids = []
    bootstrap_calls = []

    def fake_shutdown(session):
        stopped_pids.append(session.process.pid)
        time.sleep(0.05)
        session.process._alive = False

    def fake_bootstrap(timeout):
        bootstrap_calls.append(timeout)
        return _make_session(worker_manager_module, 3001, 2), None

    monkeypatch.setattr(manager, "_shutdown_session", fake_shutdown)
    monkeypatch.setattr(manager, "_bootstrap_session", fake_bootstrap)
    monkeypatch.setattr(manager, "_start_response_listener_locked", lambda session: None)
    monkeypatch.setattr(manager, "_start_watchdog_locked", lambda session: None)

    restart_results = []
    start_results = []

    restart_thread = threading.Thread(target=lambda: restart_results.append(manager.request_restart("test")))
    start_thread = threading.Thread(target=lambda: start_results.append(manager.start()))

    restart_thread.start()
    time.sleep(0.01)
    start_thread.start()

    restart_thread.join()
    start_thread.join()

    assert restart_results == [True]
    assert start_results == [True]
    assert stopped_pids == [2001]
    assert len(bootstrap_calls) == 1
    assert manager.worker_process.pid == 3001
    assert 3001 not in stopped_pids


def test_stop_releases_async_and_sync_waiters(monkeypatch, fresh_manager):
    manager, worker_manager_module = fresh_manager
    session = _make_session(worker_manager_module, 4001, 1)

    with manager._state_changed:
        manager._active_session = session
        manager._state = worker_manager_module.WorkerLifecycleState.RUNNING
        manager._sync_public_session_refs_locked()

    monkeypatch.setattr(manager, "_shutdown_session", lambda session: None)

    loop = asyncio.new_event_loop()
    future = loop.create_future()
    sync_waiter = {"event": threading.Event(), "response": None}

    manager.pending_requests["async-1"] = {"future": future, "loop": loop}
    manager.pending_sync_requests["sync-1"] = sync_waiter

    manager.stop()

    assert future.done() is True
    assert future.result()["error"] == "Worker stopped"
    assert sync_waiter["event"].is_set() is True
    assert sync_waiter["response"]["error"] == "Worker stopped"
    loop.close()


def test_call_sync_returns_lifecycle_error_during_restart(monkeypatch, fresh_manager):
    manager, worker_manager_module = fresh_manager

    with manager._state_changed:
        manager._state = worker_manager_module.WorkerLifecycleState.RESTARTING
        manager._active_session = None
        manager._sync_public_session_refs_locked()

    result = manager.call_sync("ping", timeout=0.05)
    assert result["success"] is False
    assert result["error"] == "Worker restarting"


def test_screen_worker_exits_on_bad_file_descriptor(monkeypatch):
    import screen.worker as screen_worker_module

    logs = []

    class _BadFileDescriptorConn:
        def poll(self, timeout=1.0):
            return True

        def recv(self):
            raise OSError(errno.EBADF, "Bad file descriptor")

    worker = screen_worker_module.ScreenWorker(_BadFileDescriptorConn())
    monkeypatch.setattr(worker, "_log", lambda message: logs.append(message))

    worker.run()

    assert worker.running is False
    assert any("连接句柄已失效" in message for message in logs)
