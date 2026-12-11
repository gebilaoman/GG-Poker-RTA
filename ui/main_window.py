"""主窗口。

界面只做两件事：
1. 定时从 MessageQueue 取消息，更新显示。
2. 用户操作时，通过 submit 发送命令。
"""

from __future__ import annotations

import time
from typing import Callable

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from engine.bus import (
    Command,
    DiscoverWindows,
    LogLine,
    Message,
    MessageQueue,
    Mode,
    RequestScreenPermission,
    SessionState,
    SessionStatus,
    SetMode,
    StartSession,
    StopSession,
    WindowInfo,
    WindowsDiscovered,
)

DRAIN_INTERVAL_MS = 50
LOG_MAX_LINES = 2000


def _placeholder_box(title: str, text: str) -> QGroupBox:
    box = QGroupBox(title)
    layout = QVBoxLayout(box)
    label = QLabel(text)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setStyleSheet("color: gray;")
    label.setWordWrap(True)
    layout.addWidget(label)
    return box


class MainWindow(QMainWindow):
    def __init__(
        self,
        submit: Callable[[Command], None],
        messages: MessageQueue,
        default_mode: Mode,
    ) -> None:
        super().__init__()
        self._submit = submit
        self._messages = messages
        self._windows: list[WindowInfo] = []
        self._pad_codes: dict[str, str] = {}
        self._status = SessionStatus.IDLE

        self.setWindowTitle("GV VMOS 单桌助手")
        self.resize(1280, 860)

        central = QWidget()
        root = QVBoxLayout(central)
        root.addLayout(self._build_top_bar(default_mode))
        root.addWidget(self._build_body(), stretch=1)
        self.setCentralWidget(central)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._drain_messages)
        self._timer.start(DRAIN_INTERVAL_MS)

        self._update_controls()

    # ---------- 布局 ----------

    def _build_top_bar(self, default_mode: Mode) -> QHBoxLayout:
        bar = QHBoxLayout()

        bar.addWidget(QLabel("窗口"))
        self.window_combo = QComboBox()
        self.window_combo.setMinimumWidth(320)
        self.window_combo.currentIndexChanged.connect(self._on_window_selected)
        bar.addWidget(self.window_combo)

        self.refresh_button = QPushButton("刷新")
        self.refresh_button.clicked.connect(lambda: self._submit(DiscoverWindows()))
        bar.addWidget(self.refresh_button)

        bar.addWidget(QLabel("pad_code"))
        self.pad_code_edit = QLineEdit()
        self.pad_code_edit.setPlaceholderText("未配置")
        self.pad_code_edit.setMinimumWidth(160)
        bar.addWidget(self.pad_code_edit)

        self.start_button = QPushButton("▶ 开始")
        self.start_button.clicked.connect(self._on_start)
        bar.addWidget(self.start_button)

        self.stop_button = QPushButton("■ 停止")
        self.stop_button.clicked.connect(lambda: self._submit(StopSession()))
        bar.addWidget(self.stop_button)

        bar.addSpacing(16)
        bar.addWidget(QLabel("模式"))
        self.suggest_radio = QRadioButton("仅建议")
        self.auto_radio = QRadioButton("自动执行")
        self.mode_group = QButtonGroup(self)
        self.mode_group.addButton(self.suggest_radio)
        self.mode_group.addButton(self.auto_radio)
        (self.auto_radio if default_mode is Mode.AUTO else self.suggest_radio).setChecked(True)
        self.mode_group.buttonClicked.connect(lambda _btn: self._submit(SetMode(self._selected_mode())))
        bar.addWidget(self.suggest_radio)
        bar.addWidget(self.auto_radio)

        bar.addStretch(1)
        self.status_label = QLabel()
        bar.addWidget(self.status_label)

        self.permission_button = QPushButton("请求屏幕录制权限")
        self.permission_button.clicked.connect(lambda: self._submit(RequestScreenPermission()))
        self.permission_button.hide()
        bar.addWidget(self.permission_button)
        return bar

    def _build_body(self) -> QSplitter:
        # ① 实时画面：M2 前先显示窗口信息
        live_box = QGroupBox("① 实时画面")
        live_layout = QVBoxLayout(live_box)
        self.window_detail = QLabel("未选择窗口")
        self.window_detail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.window_detail.setWordWrap(True)
        live_layout.addWidget(self.window_detail)

        top = QSplitter(Qt.Orientation.Horizontal)
        top.addWidget(live_box)
        top.addWidget(_placeholder_box("② 当前牌局", "M3：手牌、公共牌、底池、各位置状态、行动历史"))

        middle = QSplitter(Qt.Orientation.Horizontal)
        middle.addWidget(_placeholder_box("④ 历史牌局", "M6：读取 hands/*.jsonl"))
        middle.addWidget(_placeholder_box("③ 决策", "M4：请求 / 响应 / 频率、选中动作、执行结果"))

        log_box = QGroupBox("⑤ 事件与日志")
        log_layout = QVBoxLayout(log_box)
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(LOG_MAX_LINES)
        self.log_view.setFont(QFont("Menlo", 11))
        log_layout.addWidget(self.log_view)

        body = QSplitter(Qt.Orientation.Vertical)
        body.addWidget(top)
        body.addWidget(middle)
        body.addWidget(log_box)
        body.setSizes([380, 220, 260])
        return body

    # ---------- 用户操作 ----------

    def _selected_mode(self) -> Mode:
        return Mode.AUTO if self.auto_radio.isChecked() else Mode.SUGGEST

    def _selected_window(self) -> WindowInfo | None:
        index = self.window_combo.currentIndex()
        if 0 <= index < len(self._windows):
            return self._windows[index]
        return None

    def _on_window_selected(self, _index: int) -> None:
        window = self._selected_window()
        if window is None:
            self.window_detail.setText("未选择窗口")
            self.pad_code_edit.clear()
        else:
            self.window_detail.setText(
                f"{window.title}\n"
                f"所属应用：{window.owner}（pid {window.pid}）\n"
                f"位置：({window.x}, {window.y})  尺寸：{window.width} × {window.height}\n"
                f"window_id：{window.window_id}\n\n"
                "实时画面在 M2 实现"
            )
            self.pad_code_edit.setText(self._pad_codes.get(window.title, ""))
        self._update_controls()

    def _on_start(self) -> None:
        window = self._selected_window()
        if window is None:
            return
        self._submit(
            StartSession(
                window_title=window.title,
                pad_code=self.pad_code_edit.text().strip() or None,
                mode=self._selected_mode(),
            )
        )

    # ---------- 消息处理 ----------

    def _drain_messages(self) -> None:
        for message in self._messages.drain():
            self.handle_message(message)

    def handle_message(self, message: Message) -> None:
        if isinstance(message, WindowsDiscovered):
            self._on_windows_discovered(message)
        elif isinstance(message, SessionState):
            self._on_session_state(message)
        elif isinstance(message, LogLine):
            self._append_log(message)

    def _on_windows_discovered(self, message: WindowsDiscovered) -> None:
        previous = self._selected_window()
        self._windows = list(message.windows)
        self._pad_codes = dict(message.pad_codes)

        self.window_combo.blockSignals(True)
        self.window_combo.clear()
        for w in self._windows:
            self.window_combo.addItem(f"{w.title}   ({w.width}×{w.height})")
        if previous is not None:
            titles = [w.title for w in self._windows]
            if previous.title in titles:
                self.window_combo.setCurrentIndex(titles.index(previous.title))
        self.window_combo.blockSignals(False)
        self._on_window_selected(self.window_combo.currentIndex())

        self.permission_button.setVisible(not message.permission_ok)
        if not self._windows:
            self.window_detail.setText(message.error or "没有找到窗口。请先打开 VMOS 云手机窗口，再点“刷新”。")

    def _on_session_state(self, message: SessionState) -> None:
        self._status = message.status
        button = self.auto_radio if message.mode is Mode.AUTO else self.suggest_radio
        if not button.isChecked():
            button.setChecked(True)
        text = {
            SessionStatus.IDLE: "空闲",
            SessionStatus.RUNNING: f"运行中：{message.window_title}",
            SessionStatus.STOPPING: "停止中…",
        }[message.status]
        self.status_label.setText(text)
        self._update_controls()

    def _append_log(self, line: LogLine) -> None:
        stamp = time.strftime("%H:%M:%S", time.localtime(line.at))
        self.log_view.appendPlainText(f"{stamp} [{line.level}] {line.text}")

    def _update_controls(self) -> None:
        idle = self._status is SessionStatus.IDLE
        has_window = self._selected_window() is not None
        self.start_button.setEnabled(idle and has_window)
        self.stop_button.setEnabled(self._status is SessionStatus.RUNNING)
        self.window_combo.setEnabled(idle)
        self.refresh_button.setEnabled(idle)
        self.pad_code_edit.setEnabled(idle)
