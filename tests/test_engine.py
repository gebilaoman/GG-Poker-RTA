import dataclasses
import time

import pytest

from engine.bus import (
    DiscoverWindows,
    MessageQueue,
    Mode,
    SessionState,
    SessionStatus,
    SetMode,
    StartSession,
    StopSession,
    WindowInfo,
    WindowsDiscovered,
)
from engine.engine import Engine
from infra.config import Config, VmosConfig
from screen.discovery import DiscoveryResult

WINDOW = WindowInfo("GVvmos_013", "VMOSCloud", 1, 10, 0, 0, 540, 960)


def _wait_for(messages, predicate, timeout=3.0):
    deadline = time.monotonic() + timeout
    seen = []
    while time.monotonic() < deadline:
        for message in messages.drain():
            seen.append(message)
            if predicate(message):
                return message
        time.sleep(0.01)
    pytest.fail(f"等待消息超时，收到：{seen}")


@pytest.fixture
def engine_and_messages():
    config = dataclasses.replace(Config(), vmos=VmosConfig(pad_codes={"GVvmos_013": "AC001"}))
    messages = MessageQueue()
    calls = []

    def fake_discover(keyword):
        calls.append(keyword)
        return DiscoveryResult((WINDOW,), True, None)

    engine = Engine(config, messages, discover=fake_discover, request_permission=lambda: True)
    engine.start()
    yield engine, messages, calls
    engine.shutdown()


def test_discovers_windows_on_start(engine_and_messages):
    _engine, messages, calls = engine_and_messages
    message = _wait_for(messages, lambda m: isinstance(m, WindowsDiscovered))
    assert message.windows == (WINDOW,)
    assert message.pad_codes == {"GVvmos_013": "AC001"}
    assert calls == ["GVvmos"]


def test_refresh_command(engine_and_messages):
    engine, messages, calls = engine_and_messages
    _wait_for(messages, lambda m: isinstance(m, WindowsDiscovered))
    engine.submit(DiscoverWindows())
    _wait_for(messages, lambda m: isinstance(m, WindowsDiscovered))
    assert len(calls) == 2


def test_session_lifecycle_and_mode(engine_and_messages):
    engine, messages, _calls = engine_and_messages
    engine.submit(StartSession("GVvmos_013", "AC001", Mode.SUGGEST))
    running = _wait_for(
        messages, lambda m: isinstance(m, SessionState) and m.status is SessionStatus.RUNNING
    )
    assert running.window_title == "GVvmos_013"
    assert running.pad_code == "AC001"

    engine.submit(SetMode(Mode.AUTO))
    _wait_for(messages, lambda m: isinstance(m, SessionState) and m.mode is Mode.AUTO)

    engine.submit(StopSession())
    idle = _wait_for(
        messages, lambda m: isinstance(m, SessionState) and m.status is SessionStatus.IDLE
    )
    assert idle.window_title is None


def test_second_start_is_ignored(engine_and_messages):
    engine, messages, _calls = engine_and_messages
    engine.submit(StartSession("GVvmos_013", None, Mode.SUGGEST))
    _wait_for(messages, lambda m: isinstance(m, SessionState) and m.status is SessionStatus.RUNNING)
    engine.submit(StartSession("GVvmos_999", None, Mode.SUGGEST))
    engine.submit(StopSession())
    idle = _wait_for(
        messages, lambda m: isinstance(m, SessionState) and m.status is SessionStatus.IDLE
    )
    assert idle.status is SessionStatus.IDLE


def test_shutdown_is_idempotent():
    engine = Engine(Config(), MessageQueue(), discover=lambda k: DiscoveryResult((), True))
    engine.shutdown()  # 未启动
    engine.start()
    engine.shutdown()
    engine.shutdown()
