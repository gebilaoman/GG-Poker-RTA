"""主窗口。

界面只做两件事：
1. 定时从 MessageQueue 取消息，更新显示。
2. 用户操作时，通过 submit 发送命令。

操作流程：查找窗口（找到后自动保存为窗口配置 autoconfig.json）→ 全部开始 / 单个开始。
窗口怎么摆放（手动、自动排版）不影响这个流程。
"""

from __future__ import annotations

import time
from typing import Callable

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from engine.bus import (
    ActionExecuted,
    CaptureStatus,
    DecisionMade,
    CheckPermissions,
    Command,
    ConfigsChanged,
    ConfigView,
    FindWindows,
    LogLine,
    Message,
    MessageQueue,
    ResetWindows,
    StartAllCaptures,
    StartCapture,
    StopAllCaptures,
    StopCapture,
    UpdateAllAutoService,
    WindowsFound,
    WorkerStatus,
)

DRAIN_INTERVAL_MS = 50
LOG_MAX_LINES = 2000

COLUMNS = ["别名", "窗口标题", "位置", "尺寸", "模式", "状态", "建议", ""]

ACTION_NAMES = {"fold": "弃牌", "check": "过牌", "call": "跟注", "bet": "下注", "raise": "加注"}


def decision_text(m: DecisionMade) -> str:
    """例如：preflop MP AhKh → 加注到 9BB；兜底时写出原因。"""
    action = ACTION_NAMES.get(m.action, m.action)
    if m.amount_bb is not None:
        action += f"到 {m.amount_bb:g}BB"
    if m.allin:
        action += "（全下）"
    cards = m.hole_cards + (f" | {m.board}" if m.board else "")
    text = f"{m.street} {m.hero_position} {cards} → {action}"
    if m.source == "fallback":
        text += f"（兜底：{m.fallback_reason}）"
    return text


CLICK_NAMES = {"fold": "弃牌", "check_fold": "让牌/弃牌", "check_call": "过牌/跟注", "raise": "加注", "all_in": "全下"}


def action_text(m: ActionExecuted) -> str:
    """例如：已点击 加注 6BB；没点击或失败时写出原因。"""
    name = CLICK_NAMES.get(m.kind, m.kind)
    if m.amount_text:
        name += f" {m.amount_text}BB"
    if not m.kind:
        return f"未点击：{m.detail}"
    return f"已点击 {name}" if m.ok else f"点击失败 {name}：{m.detail}"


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
        default_auto_service: bool = False,
        default_keyword: str = "GVvmos",
        show_log: bool = False,
    ) -> None:
        super().__init__()
        self._submit = submit
        self._messages = messages
        self._configs: list[ConfigView] = []
        self._running: dict[str, CaptureStatus] = {}  # trace_id → 正在捕获的状态
        self._decisions: dict[str, DecisionMade] = {}  # trace_id → 最近一次决策
        self._actions: dict[str, ActionExecuted] = {}  # trace_id → 最近一次点击
        self._searching = False  # 查找期间禁用"查找窗口"

        self.setWindowTitle("GV VMOS 助手")
        self.resize(1100, 760)

        central = QWidget()
        root = QVBoxLayout(central)
        root.addLayout(self._build_find_bar(default_keyword))
        root.addLayout(self._build_control_bar(default_auto_service))
        root.addWidget(self._build_body(show_log), stretch=1)
        self.setCentralWidget(central)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._drain_messages)
        self._timer.start(DRAIN_INTERVAL_MS)
        self._update_controls()

    # ---------- 布局 ----------

    def _build_find_bar(self, default_keyword: str) -> QHBoxLayout:
        bar = QHBoxLayout()
        bar.addWidget(QLabel("窗口标题包含"))
        self.keyword_edit = QLineEdit(default_keyword)
        self.keyword_edit.setMaximumWidth(200)
        bar.addWidget(self.keyword_edit)
        self.find_button = QPushButton("查找窗口")
        self.find_button.setToolTip("找到窗口后，自动用它们替换窗口配置（旧配置会先备份）")
        self.find_button.clicked.connect(self._on_find)
        bar.addWidget(self.find_button)

        bar.addSpacing(12)
        bar.addWidget(QLabel("牌桌人数"))
        self.players_spin = QSpinBox()
        self.players_spin.setRange(2, 9)
        self.players_spin.setValue(6)
        bar.addWidget(self.players_spin)

        self.found_label = QLabel()
        self.found_label.setStyleSheet("color: gray;")
        bar.addWidget(self.found_label, stretch=1)
        return bar

    def _build_control_bar(self, default_auto_service: bool) -> QHBoxLayout:
        bar = QHBoxLayout()
        self.start_all_button = QPushButton("▶ 全部开始")
        self.start_all_button.clicked.connect(lambda: self._submit(StartAllCaptures()))
        bar.addWidget(self.start_all_button)
        self.stop_all_button = QPushButton("■ 全部停止")
        self.stop_all_button.setToolTip("停止后会删除这些窗口的配置")
        self.stop_all_button.clicked.connect(lambda: self._submit(StopAllCaptures()))
        bar.addWidget(self.stop_all_button)

        bar.addSpacing(16)
        bar.addWidget(QLabel("操作模式"))
        self.suggest_radio = QRadioButton("仅建议")
        self.auto_radio = QRadioButton("自动执行")
        self.mode_group = QButtonGroup(self)
        self.mode_group.addButton(self.suggest_radio)
        self.mode_group.addButton(self.auto_radio)
        (self.auto_radio if default_auto_service else self.suggest_radio).setChecked(True)
        self.mode_group.buttonClicked.connect(self._on_mode_clicked)
        bar.addWidget(self.suggest_radio)
        bar.addWidget(self.auto_radio)
        hint = QLabel("（写入全部窗口配置，下次开始时生效）")
        hint.setStyleSheet("color: gray;")
        bar.addWidget(hint)

        bar.addStretch(1)
        # 截图进程出问题时才显示
        self.worker_label = QLabel()
        self.worker_label.setStyleSheet("color: #e5534b; font-weight: bold;")
        self.worker_label.hide()
        bar.addWidget(self.worker_label)
        self.permission_button = QPushButton("检查屏幕权限")
        self.permission_button.clicked.connect(lambda: self._submit(CheckPermissions()))
        bar.addWidget(self.permission_button)
        return bar

    def _build_body(self, show_log: bool) -> QSplitter:
        config_box = QGroupBox("窗口配置")
        config_layout = QVBoxLayout(config_box)
        self.config_table = QTableWidget(0, len(COLUMNS))
        self.config_table.setHorizontalHeaderLabels(COLUMNS)
        self.config_table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.config_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.config_table.verticalHeader().setVisible(False)
        self.config_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.config_table.horizontalHeader().setStretchLastSection(True)
        config_layout.addWidget(self.config_table)

        body = QSplitter(Qt.Orientation.Vertical)
        body.addWidget(config_box)
        body.addWidget(_placeholder_box("当前牌局", "待接入：手牌、公共牌、底池、各位置状态、行动历史"))
        body.addWidget(_placeholder_box("决策", "待接入：请求 / 响应 / 频率、选中动作、执行结果"))
        body.setSizes([360, 200, 160])

        # 日志区：config.toml [app] show_log = true 时显示
        self.log_view: QPlainTextEdit | None = None
        if show_log:
            log_box = QGroupBox("日志")
            log_layout = QVBoxLayout(log_box)
            self.log_view = QPlainTextEdit()
            self.log_view.setReadOnly(True)
            self.log_view.setMaximumBlockCount(LOG_MAX_LINES)
            self.log_view.setFont(QFont("Menlo", 11))
            log_layout.addWidget(self.log_view)
            body.addWidget(log_box)
            body.setSizes([300, 160, 120, 240])
        return body

    # ---------- 用户操作 ----------

    def _is_auto(self) -> bool:
        return self.auto_radio.isChecked()

    def _on_find(self) -> None:
        keyword = self.keyword_edit.text().strip()
        if not keyword:
            self.found_label.setText("请输入目标窗口标题")
            return
        self.found_label.setText("查找中…")
        self._searching = True
        self._update_controls()
        self._submit(FindWindows(keyword))

    def _on_mode_clicked(self, _button) -> None:
        if self._configs:
            self._submit(UpdateAllAutoService(self._is_auto()))

    def _toggle_capture(self, trace_id: str) -> None:
        if trace_id in self._running:
            self._submit(StopCapture(trace_id))
        else:
            self._submit(StartCapture(trace_id))

    # ---------- 消息处理 ----------

    def _drain_messages(self) -> None:
        for message in self._messages.drain():
            self.handle_message(message)

    def handle_message(self, message: Message) -> None:
        if isinstance(message, WindowsFound):
            self._on_windows_found(message)
        elif isinstance(message, ConfigsChanged):
            self._on_configs(message)
        elif isinstance(message, CaptureStatus):
            self._on_capture_status(message)
        elif isinstance(message, WorkerStatus):
            self._on_worker_status(message)
        elif isinstance(message, LogLine):
            self._append_log(message)
        elif isinstance(message, DecisionMade):
            self._decisions[message.trace_id] = message
            self._actions.pop(message.trace_id, None)
            self._fill_table()
        elif isinstance(message, ActionExecuted):
            self._actions[message.trace_id] = message
            self._fill_table()

    def _on_windows_found(self, message: WindowsFound) -> None:
        self._searching = False
        if not message.ok:
            self.found_label.setText(message.message)
        elif not message.windows:
            self.found_label.setText(f"未找到标题包含“{message.target_title}”的窗口")
        else:
            names = "、".join(f"{w.title}({w.width}×{w.height})" for w in message.windows)
            self.found_label.setText(f"找到 {len(message.windows)} 个，已保存为窗口配置：{names}")
            self._submit(ResetWindows(players=self.players_spin.value(), is_auto_service=self._is_auto()))
        self._update_controls()

    def _on_configs(self, message: ConfigsChanged) -> None:
        self._configs = list(message.configs)
        self.players_spin.setValue(message.players)
        if self._configs:
            auto = all(c.is_auto_service for c in self._configs)
            (self.auto_radio if auto else self.suggest_radio).setChecked(True)
        self._fill_table()
        self._update_controls()

    def _suggestion_text(self, trace_id: str) -> str:
        if trace_id not in self._decisions:
            return ""
        text = decision_text(self._decisions[trace_id])
        if trace_id in self._actions:
            text += f"｜{action_text(self._actions[trace_id])}"
        return text

    def _fill_table(self) -> None:
        table = self.config_table
        table.setRowCount(len(self._configs))
        for row, config in enumerate(self._configs):
            w = config.window
            running = config.trace_id in self._running
            values = [
                w.alias,
                w.title,
                f"({w.left}, {w.top})",
                f"{w.width}×{w.height}",
                "自动执行" if config.is_auto_service else "仅建议",
                "● 运行中" if running else "未运行",
                self._suggestion_text(config.trace_id),
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setToolTip(config.trace_id)
                table.setItem(row, col, item)
            button = QPushButton("停止" if running else "开始")
            button.clicked.connect(lambda _=False, t=config.trace_id: self._toggle_capture(t))
            table.setCellWidget(row, len(COLUMNS) - 1, button)

    def _on_capture_status(self, status: CaptureStatus) -> None:
        if status.is_capturing:
            self._running[status.trace_id] = status
        else:
            self._running.pop(status.trace_id, None)
        self._fill_table()
        self._update_controls()

    def _on_worker_status(self, status: WorkerStatus) -> None:
        if status.state in ("RUNNING", "STARTING"):
            self.worker_label.hide()
            return
        if status.state == "RESTARTING":
            text = f"⚠ 截图进程重启中（第 {status.restart_count} 次）"
        else:
            text = "⚠ 截图进程已停止"
        self.worker_label.setText(text)
        self.worker_label.setToolTip(status.last_error or "")
        self.worker_label.show()

    def _append_log(self, line: LogLine) -> None:
        if self.log_view is None:
            return
        stamp = time.strftime("%H:%M:%S", time.localtime(line.at))
        self.log_view.appendPlainText(f"{stamp} [{line.level}] {line.text}")

    def _update_controls(self) -> None:
        any_running = bool(self._running)
        # 有窗口在捕获时不能查找
        self.find_button.setEnabled(not any_running and not self._searching)
        self.find_button.setText("查找中…" if self._searching else "查找窗口")
        self.start_all_button.setEnabled(bool(self._configs))
        self.stop_all_button.setEnabled(any_running)
