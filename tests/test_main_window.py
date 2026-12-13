import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from engine.bus import (  # noqa: E402
    CaptureStatus,
    ConfigsChanged,
    ConfigView,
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
    win.config_table.cellWidget(1, 6).click()
    assert sent[-1] == StartCapture("t2")

    win.handle_message(CaptureStatus("t2", "GVvmos_002", "GVvmos_002", True, False))
    assert win.config_table.item(1, 5).text() == "● 运行中"
    win.config_table.cellWidget(1, 6).click()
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
