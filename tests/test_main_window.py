import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from engine.bus import (  # noqa: E402
    LogLine,
    MessageQueue,
    Mode,
    SessionState,
    SessionStatus,
    StartSession,
    WindowInfo,
    WindowsDiscovered,
)
from ui.main_window import MainWindow  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(qapp):
    sent = []
    win = MainWindow(sent.append, MessageQueue(), Mode.SUGGEST)
    yield win, sent
    win.close()


def test_discovered_windows_fill_combo_and_pad_code(window):
    win, _sent = window
    w1 = WindowInfo("GVvmos_000", "VMOSCloud", 1, 1, 0, 0, 540, 960)
    w2 = WindowInfo("GVvmos_013", "VMOSCloud", 1, 2, 0, 0, 540, 960)
    win.handle_message(WindowsDiscovered((w1, w2), {"GVvmos_013": "AC001"}))
    assert win.window_combo.count() == 2
    win.window_combo.setCurrentIndex(1)
    assert win.pad_code_edit.text() == "AC001"
    assert win.start_button.isEnabled()


def test_start_sends_command(window):
    win, sent = window
    w = WindowInfo("GVvmos_013", "VMOSCloud", 1, 2, 0, 0, 540, 960)
    win.handle_message(WindowsDiscovered((w,), {}))
    win.pad_code_edit.setText(" AC009 ")
    win.start_button.click()
    assert sent[-1] == StartSession("GVvmos_013", "AC009", Mode.SUGGEST)


def test_running_state_locks_controls(window):
    win, _sent = window
    w = WindowInfo("GVvmos_013", "VMOSCloud", 1, 2, 0, 0, 540, 960)
    win.handle_message(WindowsDiscovered((w,), {}))
    win.handle_message(SessionState(SessionStatus.RUNNING, Mode.AUTO, "GVvmos_013", None))
    assert not win.start_button.isEnabled()
    assert win.stop_button.isEnabled()
    assert win.auto_radio.isChecked()


def test_log_line_is_shown(window):
    win, _sent = window
    win.handle_message(LogLine("INFO", "x", "hello", 0.0))
    assert "hello" in win.log_view.toPlainText()


def test_permission_button_visibility(window):
    win, _sent = window
    win.handle_message(WindowsDiscovered((), {}, permission_ok=False, error="no permission"))
    assert not win.permission_button.isHidden()
    assert "no permission" in win.window_detail.text()
