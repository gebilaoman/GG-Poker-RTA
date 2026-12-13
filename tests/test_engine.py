import time

import pytest

from engine.bus import (
    CaptureStatus,
    ConfigsChanged,
    FindWindows,
    MessageQueue,
    ResetWindows,
    StartAllCaptures,
    StopAllCaptures,
    UpdateAllAutoService,
    WindowsFound,
    WorkerStatus,
)
from engine.engine import Engine
from infra.config import Config
from fakes import FakeScreen, window_data

_pending: dict[int, list] = {}


def _wait_for(messages, predicate, timeout=3.0):
    """按顺序等待第一条满足条件的消息。它之前的消息被跳过，之后的保留给下一次调用。"""
    buffer = _pending.setdefault(id(messages), [])
    seen = []
    deadline = time.monotonic() + timeout
    while True:
        buffer.extend(messages.drain())
        while buffer:
            message = buffer.pop(0)
            seen.append(message)
            if predicate(message):
                return message
        if time.monotonic() >= deadline:
            pytest.fail(f"等待消息超时，收到：{seen}")
        time.sleep(0.01)


@pytest.fixture
def setup(data_dir):
    screen = FakeScreen([window_data("GVvmos_001", 10, 110), window_data("GVvmos_002", 553, 110)])
    messages = MessageQueue()
    engine = Engine(Config(), messages, screen=screen)
    engine.start()
    yield engine, messages, screen
    engine.shutdown()
    _pending.pop(id(messages), None)


def test_start_warms_up_worker_and_loads_configs(setup):
    _engine, messages, screen = setup
    _wait_for(messages, lambda m: isinstance(m, ConfigsChanged) and m.configs == ())
    _wait_for(messages, lambda m: isinstance(m, WorkerStatus) and m.state == "RUNNING")


def test_find_reset_start_stop_flow(setup, data_dir):
    engine, messages, screen = setup
    engine.submit(FindWindows("GVvmos"))
    found = _wait_for(messages, lambda m: isinstance(m, WindowsFound))
    assert [w.title for w in found.windows] == ["GVvmos_001", "GVvmos_002"]

    engine.submit(ResetWindows(players=6, is_auto_service=False))
    changed = _wait_for(messages, lambda m: isinstance(m, ConfigsChanged) and m.configs)
    assert [c.window.alias for c in changed.configs] == ["GVvmos_001", "GVvmos_002"]
    assert all(not c.is_auto_service for c in changed.configs)
    assert (data_dir / "settings" / "autoconfig.json").exists()

    engine.submit(UpdateAllAutoService(True))
    _wait_for(messages, lambda m: isinstance(m, ConfigsChanged) and all(c.is_auto_service for c in m.configs))

    engine.submit(StartAllCaptures())
    started = {
        _wait_for(messages, lambda m: isinstance(m, CaptureStatus) and m.is_capturing).trace_id for _ in range(2)
    }
    assert started == {c.trace_id for c in changed.configs}
    deadline = time.monotonic() + 3
    while not screen.regions and time.monotonic() < deadline:
        time.sleep(0.01)
    assert screen.regions[0] == (10, 110, 520, 933)  # 按配置里的窗口区域截图

    # 有窗口在捕获时，不能查找
    engine.submit(FindWindows("GVvmos"))
    refused = _wait_for(messages, lambda m: isinstance(m, WindowsFound))
    assert not refused.ok and refused.windows == ()

    engine.submit(StopAllCaptures())
    _wait_for(messages, lambda m: isinstance(m, ConfigsChanged) and m.configs == ())  # 停止后删除配置


def test_shutdown_keeps_configs(data_dir):
    screen = FakeScreen([window_data("GVvmos_001", 10, 110)])
    messages = MessageQueue()
    engine = Engine(Config(), messages, screen=screen)
    engine.start()
    engine.submit(FindWindows("GVvmos"))
    engine.submit(ResetWindows(players=6, is_auto_service=False))
    engine.submit(StartAllCaptures())
    _wait_for(messages, lambda m: isinstance(m, CaptureStatus) and m.is_capturing)
    engine.shutdown()
    assert screen.shutdown_calls == 1
    import capture.setting_service as setting_module

    setting_module.SettingService._instance = None
    assert len(setting_module.SettingService().get_all_configs()) == 1  # 退出不删配置
    _pending.pop(id(messages), None)


def test_find_fixes_window_size_then_finds_again(data_dir):
    screen = FakeScreen([window_data("GVvmos_001", 10, 110, 520, 949), window_data("GVvmos_002", 553, 110)])
    resized = []

    async def fake_resize(title, width, height):
        resized.append((title, width, height))
        screen.windows = [
            window_data(w.title, w.left, w.top, width, height) if w.title == title else w for w in screen.windows
        ]

    messages = MessageQueue()
    engine = Engine(Config(), messages, screen=screen, resize_window=fake_resize)
    engine.start()
    try:
        engine.submit(FindWindows("GVvmos"))
        found = _wait_for(messages, lambda m: isinstance(m, WindowsFound))
        assert resized == [("GVvmos_001", 520, 933)]  # 只改尺寸不对的窗口
        assert [(w.title, w.left, w.top, w.width, w.height) for w in found.windows] == [
            ("GVvmos_001", 10, 110, 520, 933),  # 位置不变，尺寸以重新查找的结果为准
            ("GVvmos_002", 553, 110, 520, 933),
        ]
    finally:
        engine.shutdown()
        _pending.pop(id(messages), None)
