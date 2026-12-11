"""窗口发现：用 Quartz CGWindowListCopyWindowInfo 按标题关键字找窗口。

来源：gv-poker-console@62c054b util/window_util.py fast_fetch_windows。
不走 Accessibility API，速度快，不容易卡住。需要"屏幕录制"权限，
没有权限时，系统返回的窗口标题为空。
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from engine.bus import WindowInfo

logger = logging.getLogger(__name__)

PERMISSION_HINT = (
    "没有屏幕录制权限，系统返回的窗口标题可能为空。"
    "请到 系统设置 > 隐私与安全性 > 屏幕录制，给当前终端或 App 授权，然后重启它。"
)


@dataclass(frozen=True)
class DiscoveryResult:
    windows: tuple[WindowInfo, ...]
    permission_ok: bool
    error: str | None = None


def _to_int(value: Any) -> int:
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return 0


def filter_windows(raw: Iterable[Mapping[str, Any]], keyword: str) -> list[WindowInfo]:
    """从 Quartz 返回的窗口字典里挑出标题含 keyword 的窗口，按标题排序。"""
    result: list[WindowInfo] = []
    for w in raw:
        title = w.get("kCGWindowName") or ""
        if not title or keyword not in title:
            continue
        bounds = dict(w.get("kCGWindowBounds") or {})
        result.append(
            WindowInfo(
                title=str(title),
                owner=str(w.get("kCGWindowOwnerName") or ""),
                pid=w.get("kCGWindowOwnerPID"),
                window_id=w.get("kCGWindowNumber"),
                x=_to_int(bounds.get("X")),
                y=_to_int(bounds.get("Y")),
                width=_to_int(bounds.get("Width")),
                height=_to_int(bounds.get("Height")),
            )
        )
    result.sort(key=lambda info: info.title)
    return result


def has_screen_capture_access() -> bool:
    """只检查，不弹授权框。"""
    try:
        import Quartz
    except ImportError:
        return False
    preflight = getattr(Quartz, "CGPreflightScreenCaptureAccess", None)
    return bool(preflight()) if preflight else True


def request_screen_capture_access() -> bool:
    """弹出系统授权框（每个 App 只弹一次）。授权后要重启 App 才生效。"""
    try:
        import Quartz
    except ImportError:
        return False
    request = getattr(Quartz, "CGRequestScreenCaptureAccess", None)
    return bool(request()) if request else True


def discover_windows(keyword: str) -> DiscoveryResult:
    try:
        import Quartz
    except ImportError as exc:
        return DiscoveryResult((), False, f"Quartz 不可用：{exc}")

    permission_ok = has_screen_capture_access()
    raw = Quartz.CGWindowListCopyWindowInfo(
        Quartz.kCGWindowListOptionOnScreenOnly, Quartz.kCGNullWindowID
    )
    if not raw:
        return DiscoveryResult((), permission_ok, "系统返回的窗口列表为空。" + PERMISSION_HINT)

    windows = filter_windows(raw, keyword)
    if not windows:
        visible = [
            f"{w.get('kCGWindowOwnerName', '')} - {w.get('kCGWindowName', '')}"
            for w in raw
            if w.get("kCGWindowName")
        ]
        logger.info("没有找到标题含 %r 的窗口。可见窗口（前 20 个）：%s", keyword, visible[:20])

    error = None if permission_ok else PERMISSION_HINT
    return DiscoveryResult(tuple(windows), permission_ok, error)
