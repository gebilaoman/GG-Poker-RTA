import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from engine.bus import (  # noqa: E402
    CaptureStatus,
    ConfigsChanged,
    ConfigView,
    DecisionMade,
    FindWindows,
    LogLine,
    MessageQueue,
    ResetWindows,
    StartAllCaptures,
    StartCapture,
    StopCapture,
    UpdateAllAutoService,
    WindowsFound,
    WindowView,
    WorkerStatus,
)
from ui.main_window import MainWindow  # noqa: E402

W1 = WindowView("GVvmos_001", 10, 110, 520, 933, "GVvmos_001")
W2 = WindowView("GVvmos_002", 553, 110, 520, 933, "GVvmos_002")
C1 = ConfigView("t1", W1, is_auto_service=False)
C2 = ConfigView("t2", W2, is_auto_service=False)


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(qapp):
    sent = []
    win = MainWindow(sent.append, MessageQueue())
    yield win, sent
    win.close()


def test_find_saves_configs_automatically(window):
    win, sent = window
    win.players_spin.setValue(5)
    win.find_button.click()
    assert sent[-1] == FindWindows("GVvmos")
    assert not win.find_button.isEnabled()  # 查找期间不能再点
    win.handle_message(WindowsFound("GVvmos", (W1, W2), "Found 2"))
    assert sent[-1] == ResetWindows(players=5, is_auto_service=False)
    assert "找到 2 个" in win.found_label.text()
    assert win.find_button.isEnabled()


def test_find_nothing_keeps_configs(window):
    win, sent = window
    win.find_button.click()
    win.handle_message(WindowsFound("GVvmos", (), "No windows"))
    assert sent[-1] == FindWindows("GVvmos")  # 没找到时不替换配置
    win.find_button.click()
    win.handle_message(WindowsFound("GVvmos", (), "有 1 个捕获任务正在运行", ok=False))
    assert sent[-1] == FindWindows("GVvmos")


def test_configs_table_and_row_buttons(window):
    win, sent = window
    win.handle_message(ConfigsChanged((C1, C2), players=6))
    assert win.config_table.rowCount() == 2
    assert win.config_table.item(0, 0).text() == "GVvmos_001"
    win.config_table.cellWidget(1, 7).click()
    assert sent[-1] == StartCapture("t2")

    win.handle_message(CaptureStatus("t2", "GVvmos_002", "GVvmos_002", True, False))
    assert win.config_table.item(1, 5).text() == "● 运行中"
    win.config_table.cellWidget(1, 7).click()
    assert sent[-1] == StopCapture("t2")
    assert not win.find_button.isEnabled()  # 有窗口在捕获时不能查找

    win.start_all_button.click()
    assert sent[-1] == StartAllCaptures()


def test_mode_writes_all_configs(window):
    win, sent = window
    win.handle_message(ConfigsChanged((C1,), players=6))
    win.auto_radio.click()
    assert sent[-1] == UpdateAllAutoService(True)


def test_worker_label_only_shows_problems(window):
    win, _sent = window
    assert win.worker_label.isHidden()
    win.handle_message(WorkerStatus("RUNNING"))
    assert win.worker_label.isHidden()
    win.handle_message(WorkerStatus("RESTARTING", restart_count=2, last_error="Request timeout"))
    assert not win.worker_label.isHidden()
    assert "重启中（第 2 次）" in win.worker_label.text()
    assert win.worker_label.toolTip() == "Request timeout"
    win.handle_message(WorkerStatus("RUNNING", restart_count=2))
    assert win.worker_label.isHidden()
    win.handle_message(WorkerStatus("STOPPED"))
    assert "已停止" in win.worker_label.text()


def test_log_panel_hidden_by_default(window):
    win, _sent = window
    assert win.log_view is None
    win.handle_message(LogLine("INFO", "x", "hello", 0.0))  # 不报错


def test_log_panel_when_enabled(qapp):
    win = MainWindow(lambda c: None, MessageQueue(), show_log=True)
    win.handle_message(LogLine("INFO", "x", "hello", 0.0))
    assert "hello" in win.log_view.toPlainText()
    win.close()


def _decision(**kw):
    base = dict(trace_id="t1", game_id="1", street="preflop", hero_position="MP", hole_cards="AhKh",
                board="", action="raise", amount_bb=9.0, allin=False, source="pokerai",
                fallback_reason=None, detail="Raise 6max", at=0.0)
    base.update(kw)
    return DecisionMade(**base)


def test_latest_decision_is_shown_in_row(window):
    win, _ = window
    win.handle_message(ConfigsChanged((C1, C2), players=6))
    win.handle_message(_decision())
    assert win.config_table.item(0, 6).text() == "preflop MP AhKh → 加注到 9BB"
    win.handle_message(_decision(street="flop", board="3h3cQc", action="check", amount_bb=None,
                                 source="fallback", fallback_reason="UNSUPPORTED_STREET"))
    assert win.config_table.item(0, 6).text() == "flop MP AhKh | 3h3cQc → 过牌（兜底：UNSUPPORTED_STREET）"
    assert win.config_table.item(1, 6).text() == ""


def test_action_text():
    from engine.bus import ActionExecuted
    from ui.main_window import action_text

    def m(kind, amount, ok, detail=""):
        return ActionExecuted("t1", "1", "flop", kind, amount, ok, detail, 0.0)

    assert action_text(m("raise", "6", True)) == "已点击 加注 6BB"
    assert action_text(m("fold", "", False, "任务失败 (-1,)")) == "点击失败 弃牌：任务失败 (-1,)"
    assert action_text(m("", "", False, "没有 padCode，不点击")) == "未点击：没有 padCode，不点击"
