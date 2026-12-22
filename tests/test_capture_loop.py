"""截图循环：比较、调试截图、失败计数、本地图片。"""

import asyncio
from types import SimpleNamespace

import pytest
from PIL import Image

from capture.capture_service import CaptureService
from capture.models import WindowConfig, WindowInfo
from capture.setting_service import SettingService
from fakes import FakeScreen, window_data
from recognition import PlaceholderRecognizer


class RecordingRecognizer(PlaceholderRecognizer):
    def __init__(self):
        self.processed = []

    def process(self, game, file_binary, file_base_name, user_name, file_ext, trace_alias):
        self.processed.append((file_base_name, file_ext, file_binary[:8], user_name, trace_alias))
        return {}


class FakeWorkerManager:
    def __init__(self, lifecycle_error=False):
        self.lifecycle_error = lifecycle_error
        self.restarts = []

    def enable_watchdog_monitor(self, reason=""):
        pass

    def is_lifecycle_error(self, message):
        return self.lifecycle_error

    def request_restart(self, reason):
        self.restarts.append(reason)


@pytest.fixture
def wm(monkeypatch):
    import capture.capture_service as capture_service_module

    manager = FakeWorkerManager()
    monkeypatch.setattr(capture_service_module, "get_worker_manager", lambda: manager)
    return manager


WINDOW = WindowInfo(
    title="GVvmos_001",
    box={"left": 10, "top": 110, "right": 530, "bottom": 1043},
    position={"x": 10, "y": 110},
    size={"width": 520, "height": 933},
    alias="GVvmos_001",
)


def _service(screen, recognizer, emitted, interval_ms=10, debug=False):
    return CaptureService(
        setting_service=SettingService(),
        screen=screen,
        emit=emitted.append,
        recognizer=recognizer,
        capture_interval_ms=interval_ms,
        debug=debug,
    )


async def _run_until(service, trace_id, predicate, timeout=3.0):
    loop = asyncio.get_running_loop()
    end = loop.time() + timeout
    while loop.time() < end:
        if predicate():
            return
        await asyncio.sleep(0.01)
    raise AssertionError("等待超时")


# ---------- 全局截图失败计数 ----------


def test_record_global_capture_failure_skips_lifecycle_errors(monkeypatch):
    import capture.capture_service as capture_service_module

    service = object.__new__(capture_service_module.CaptureService)
    service.global_consecutive_capture_failures = 0
    restart_calls = []

    fake_manager = SimpleNamespace(
        is_lifecycle_error=lambda message: True,
        request_restart=lambda reason: restart_calls.append(reason),
    )
    monkeypatch.setattr(capture_service_module, "get_worker_manager", lambda: fake_manager)

    service._record_global_capture_failure("trace-1", "[Capture] Worker 截图失败(error=Worker restarting)")

    assert service.global_consecutive_capture_failures == 0
    assert restart_calls == []


def test_record_global_capture_failure_requests_restart_after_threshold(monkeypatch):
    import capture.capture_service as capture_service_module

    service = object.__new__(capture_service_module.CaptureService)
    service.global_consecutive_capture_failures = 0
    restart_calls = []

    fake_manager = SimpleNamespace(
        is_lifecycle_error=lambda message: False,
        request_restart=lambda reason: restart_calls.append(reason),
    )
    monkeypatch.setattr(capture_service_module, "get_worker_manager", lambda: fake_manager)

    for _ in range(3):
        service._record_global_capture_failure("trace-2", "Request timeout")

    assert restart_calls == ["连续截图超时/失败 (全局计数)"]
    assert service.global_consecutive_capture_failures == 0


# ---------- 截图循环 ----------


def test_unchanged_frames_are_skipped_and_changed_frames_processed(data_dir, wm):
    screen = FakeScreen([window_data("GVvmos_001", 10, 110)])
    recognizer, emitted = RecordingRecognizer(), []
    service = _service(screen, recognizer, emitted)

    async def run():
        await service.start_capture("GVvmos_001", trace_id="t1", window_info=WINDOW)
        state = service.get_capture_state("t1")
        await _run_until(service, "t1", lambda: state.comparison_count >= 5)
        screen.color = (200, 0, 0)  # 画面变化
        await _run_until(service, "t1", lambda: state.send_count >= 2)
        stats = (state.send_count, state.skip_count)
        await service.stop_capture("t1")
        return stats

    send_count, skip_count = asyncio.run(run())
    assert send_count == 2  # 首帧 + 变化的那一帧
    assert skip_count >= 4
    assert len(recognizer.processed) == 2
    name, ext, head, user_name, alias = recognizer.processed[0]
    assert ext == "png" and head.startswith(b"\x89PNG")  # 交给识别的是无损 PNG
    assert name.endswith("-GVvmos_001") and user_name == "GVvmos_001" and alias == "GVvmos_001"
    assert screen.regions[0] == (10, 110, 520, 933)


def test_debug_switch_saves_every_frame_and_perf_log(data_dir, wm):
    screen = FakeScreen([window_data("GVvmos_001", 10, 110)])
    service = _service(screen, RecordingRecognizer(), [], debug=True)  # config.toml [capture] debug = true

    async def run():
        await service.start_capture("GVvmos_001", trace_id="t1", window_info=WINDOW)  # 窗口配置 debug=False
        state = service.get_capture_state("t1")
        await _run_until(service, "t1", lambda: state.comparison_count >= 3)
        await service.stop_capture("t1")

    asyncio.run(run())
    images = sorted((data_dir / "screenshots").rglob("*.png"))
    assert len(images) >= 3
    assert all(p.parent.name == "GVvmos_001" for p in images)
    assert sum(p.name.endswith("_send.png") for p in images) == 1  # 只有首帧被处理
    assert Image.open(images[0]).size == (520, 933)
    assert list((data_dir / "logs" / "perf").glob("capture_perf_*_t1.log"))
    assert list((data_dir / "logs" / "game_trace").glob("process_trace_*_t1.log"))


def test_no_debug_saves_nothing(data_dir, wm):
    screen = FakeScreen([window_data("GVvmos_001", 10, 110)])
    service = _service(screen, RecordingRecognizer(), [])

    async def run():
        await service.start_capture("GVvmos_001", trace_id="t1", window_info=WINDOW)
        state = service.get_capture_state("t1")
        await _run_until(service, "t1", lambda: state.comparison_count >= 3)
        await service.stop_capture("t1")

    asyncio.run(run())
    assert not (data_dir / "screenshots").exists()
    assert not (data_dir / "logs" / "perf").exists()


def test_capture_failures_trigger_worker_restart(data_dir, wm):
    screen = FakeScreen([window_data("GVvmos_001", 10, 110)])
    screen.screenshot_sync = lambda region=None, image_format="jpeg": None  # 截图一直失败
    service = _service(screen, RecordingRecognizer(), [])

    async def run():
        await service.start_capture("GVvmos_001", trace_id="t1", window_info=WINDOW)
        state = service.get_capture_state("t1")
        await _run_until(service, "t1", lambda: state.consecutive_capture_failures >= 3, timeout=5)
        await service.stop_capture("t1")

    asyncio.run(run())
    assert wm.restarts == ["连续截图超时/失败 (全局计数)"]


def test_local_images_are_processed_in_name_order(data_dir, wm, tmp_path):
    source = tmp_path / "frames"
    source.mkdir()
    for name, color in [("b.png", (1, 1, 1)), ("a.png", (0, 0, 0)), ("c.png", (1, 1, 1))]:
        Image.new("RGB", (52, 93), color).save(source / name)
    recognizer, emitted = RecordingRecognizer(), []
    service = _service(FakeScreen(), recognizer, emitted)

    async def run():
        await service.start_capture("local", trace_id="t1", is_local=True, local_source=str(source))
        state = service.get_capture_state("t1")
        await _run_until(service, "t1", lambda: not state.is_capturing)
        return state

    state = asyncio.run(run())
    assert state.comparison_count == 3
    assert state.send_count == 2  # a（首帧）、b（变化）；c 和 b 相同
    assert len(recognizer.processed) == 2


# ---------- 决策 ----------

class HeroTurnRecognizer(PlaceholderRecognizer):
    """每一帧都返回同一个 hero 回合；第三帧多一条行动记录（新的决策点）。"""

    def __init__(self):
        self.count = 0

    def process(self, game, file_binary, file_base_name, user_name, file_ext, trace_alias):
        from decision_samples import BLINDS, act, six_max

        self.count += 1
        history = list(BLINDS)
        if self.count >= 3:
            history.append(act("UTG", "fold", 0, 100, 1.5))
        return six_max("MP" if self.count >= 3 else "UTG", history)


class RecordingProvider:
    def __init__(self):
        self.contexts = []

    def decide(self, ctx):
        from decision.context import Decision

        self.contexts.append(ctx)
        return Decision(action="raise", amount_bb=3.0)


def test_hero_turn_requests_decision_once_per_spot(data_dir, wm, tmp_path):
    from engine.bus import DecisionMade

    source = tmp_path / "frames"
    source.mkdir()
    for i, color in enumerate([(0, 0, 0), (1, 1, 1), (2, 2, 2)]):
        Image.new("RGB", (52, 93), color).save(source / f"{i}.png")
    provider, emitted = RecordingProvider(), []
    service = CaptureService(setting_service=SettingService(), screen=FakeScreen(), emit=emitted.append,
                             recognizer=HeroTurnRecognizer(), capture_interval_ms=10,
                             decision_provider=provider)

    async def run():
        await service.start_capture("local", trace_id="t1", is_local=True, local_source=str(source))
        state = service.get_capture_state("t1")
        await _run_until(service, "t1", lambda: not state.is_capturing)
        await _run_until(service, "t1", lambda: len([m for m in emitted if isinstance(m, DecisionMade)]) == 2)

    asyncio.run(run())
    assert [(c.hero_position, len(c.actions)) for c in provider.contexts] == [("UTG", 2), ("MP", 3)]
    made = [m for m in emitted if isinstance(m, DecisionMade)]
    assert (made[0].trace_id, made[0].action, made[0].amount_bb, made[0].source) == ("t1", "raise", 3.0, "pokerai")


# ---------- AUTO 点击 ----------


class RecordingExecutor:
    def __init__(self):
        self.calls = []

    def execute(self, pad_code, plan):
        from executor.vmos_executor import ClickResult

        self.calls.append((pad_code, plan))
        return ClickResult(True, "已执行", (11,), (3,))


def _auto_case(is_auto=True, pad_code="1700000000000_abc123", key_changed=False, decision=None):
    from capture.capture_state import CaptureState
    from decision.context import Decision, context_from_result
    from decision_samples import BLINDS, six_max
    from engine.bus import ActionExecuted

    executor, emitted = RecordingExecutor(), []
    service = CaptureService(setting_service=SettingService(), screen=FakeScreen(), emit=emitted.append,
                             recognizer=HeroTurnRecognizer(), executor=executor)
    ctx = context_from_result(six_max("UTG", list(BLINDS)), trace_id="t1")
    state = CaptureState()
    state.is_auto_service, state.pad_code = is_auto, pad_code
    state.current_decision_key = None if key_changed else ctx.decision_key
    asyncio.run(service._execute_decision(state, ctx, decision or Decision("raise", 2.5), True))
    return executor.calls, [m for m in emitted if isinstance(m, ActionExecuted)]


def test_auto_clicks_current_spot():
    from executor.plan import ClickPlan

    calls, done = _auto_case()
    assert calls == [("1700000000000_abc123", ClickPlan("raise", "2.5"))]
    assert (done[0].kind, done[0].amount_text, done[0].ok) == ("raise", "2.5", True)


def test_suggest_mode_does_not_click():
    calls, done = _auto_case(is_auto=False)
    assert calls == [] and done == []


def test_changed_spot_or_missing_pad_is_not_clicked():
    for kw in ({"key_changed": True}, {"pad_code": None}):
        calls, done = _auto_case(**kw)
        assert calls == [] and len(done) == 1 and not done[0].ok and done[0].kind == ""


# ---------- 牌桌弹窗 ----------


class IBackRecognizer(RecordingRecognizer):
    def compare(self, last_image, image, trace_id):
        changed, _ = super().compare(last_image, image, trace_id)
        return changed, ({"i_back": object()} if changed else {})


class TapExecutor:
    def __init__(self):
        self.taps = []

    def tap(self, pad_code, names):
        from executor.vmos_executor import ClickResult

        self.taps.append((pad_code, tuple(names)))
        return ClickResult(True, "已执行", (11,), (3,))


def test_i_back_popup_is_clicked_and_not_processed(data_dir, wm, monkeypatch):
    import capture.capture_service as capture_service_module

    monkeypatch.setattr(capture_service_module, "TAP_SETTLE_S", 0)
    screen = FakeScreen([window_data("GVvmos_001", 10, 110)])
    recognizer, executor = IBackRecognizer(), TapExecutor()
    service = CaptureService(setting_service=SettingService(), screen=screen, emit=lambda m: None,
                             recognizer=recognizer, capture_interval_ms=10, executor=executor)
    service.set_vmos_mapping({"GVvmos_001": "1700000000000_abc123"})

    async def run():
        await service.start_capture("GVvmos_001", trace_id="t1", window_info=WINDOW)
        state = service.get_capture_state("t1")
        await _run_until(service, "t1", lambda: state.comparison_count >= 2)
        screen.color = (200, 0, 0)  # 弹出"我回来了"
        await _run_until(service, "t1", lambda: executor.taps)
        await service.stop_capture("t1")

    asyncio.run(run())
    assert executor.taps[0] == ("1700000000000_abc123", ("i_back",))
    assert len(recognizer.processed) == 1  # 只有首帧交给识别


class StraddleRecognizer(RecordingRecognizer):
    def compare(self, last_image, image, trace_id):
        changed, _ = super().compare(last_image, image, trace_id)
        return changed, ({"straddle": object()} if changed else {})


class ClientExecutor(TapExecutor):
    def __init__(self):
        super().__init__()
        self.clicks = []
        self.client = self

    def simulate_click(self, pads, x, y, w, h, retry):
        self.clicks.append((x, y))


class FakeSwitchTask:
    def __init__(self, trace_id, pad_code, client):
        self.state, self.frames, self.finish_time = "CLICK_PAUSE", 0, None

    async def process_frame(self, img):
        self.frames += 1
        if self.frames >= 3:
            self.state = "FAILED"
        return True


def test_straddle_cancels_and_starts_table_switch(data_dir, wm):
    screen = FakeScreen([window_data("GVvmos_001", 10, 110)])
    recognizer, executor, tasks = StraddleRecognizer(), ClientExecutor(), []

    def factory(*args):
        tasks.append(FakeSwitchTask(*args))
        return tasks[-1]

    service = CaptureService(setting_service=SettingService(), screen=screen, emit=lambda m: None,
                             recognizer=recognizer, capture_interval_ms=10, executor=executor,
                             table_switch_factory=factory, table_switch_enabled=True)
    service.set_vmos_mapping({"GVvmos_001": "1700000000000_abc123"})

    async def run():
        await service.start_capture("GVvmos_001", trace_id="t1", window_info=WINDOW)
        state = service.get_capture_state("t1")
        await _run_until(service, "t1", lambda: state.comparison_count >= 2)
        screen.color = (200, 0, 0)  # 弹出盲抓
        await _run_until(service, "t1", lambda: tasks and tasks[0].state == "FAILED" and state.active_frame_task is None)
        await service.stop_capture("t1")

    asyncio.run(run())
    assert executor.clicks[0] == (657, 1001)  # 先取消盲抓勾选
    assert tasks[0].frames == 3  # 任务占用的帧不比较、不识别
    assert len(recognizer.processed) == 1


def test_straddle_is_ignored_when_table_switch_disabled(data_dir, wm):
    screen = FakeScreen([window_data("GVvmos_001", 10, 110)])
    recognizer, executor = StraddleRecognizer(), ClientExecutor()
    service = CaptureService(setting_service=SettingService(), screen=screen, emit=lambda m: None,
                             recognizer=recognizer, capture_interval_ms=10, executor=executor)
    service.set_vmos_mapping({"GVvmos_001": "1700000000000_abc123"})

    async def run():
        await service.start_capture("GVvmos_001", trace_id="t1", window_info=WINDOW)
        state = service.get_capture_state("t1")
        await _run_until(service, "t1", lambda: state.comparison_count >= 2)
        screen.color = (200, 0, 0)  # 弹出盲抓
        await _run_until(service, "t1", lambda: len(recognizer.processed) >= 2)
        await service.stop_capture("t1")
        return state.active_frame_task

    assert asyncio.run(run()) is None
    assert executor.clicks == [] and executor.taps == []  # 不点取消盲抓，不换桌；这帧照常交给识别
