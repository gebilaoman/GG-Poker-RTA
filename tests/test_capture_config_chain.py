"""找窗口 → 生成窗口配置 → 按配置启动 / 停止。
"""

import asyncio
import json
import re

import pytest

from capture.capture_service import CaptureService
from capture.models import WindowConfig, WindowInfo
from capture.setting_service import SettingService
from capture.window_config_builder import build_window_configs, reset_windows, update_all_auto_service
from fakes import FakeScreen, window_data

# autoconfig.json 的真实格式
OLD_AUTOCONFIG = {
    "windows": [
        {
            "trace_id": "1700000000000_abc123",
            "window_info": {
                "title": "GVvmos_001",
                "box": {"left": 10, "top": 110, "right": 530, "bottom": 1043},
                "position": {"x": 10, "y": 110},
                "size": {"width": 520, "height": 933},
                "alias": "GVvmos_001",
            },
            "debug": False,
            "is_auto_service": True,
            "gv_server": "localhost",
        }
    ],
    "players": 6,
}


class FakeWorkerManager:
    def __init__(self):
        self.watchdog_reasons = []

    def enable_watchdog_monitor(self, reason=""):
        self.watchdog_reasons.append(reason)


@pytest.fixture
def wm(monkeypatch):
    import capture.capture_service as capture_service_module

    manager = FakeWorkerManager()
    monkeypatch.setattr(capture_service_module, "get_worker_manager", lambda: manager)
    return manager


def _service(screen, emitted=None, pad_codes=None, **kwargs):
    service = CaptureService(
        setting_service=SettingService(),
        screen=screen,
        emit=(emitted.append if emitted is not None else None),
        **kwargs,
    )
    service.set_vmos_mapping(pad_codes)
    return service


def test_old_autoconfig_file_is_readable(data_dir):
    path = data_dir / "settings" / "autoconfig.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(OLD_AUTOCONFIG, ensure_ascii=False), encoding="utf-8")
    settings = SettingService()
    (config,) = settings.get_all_configs()
    assert config.trace_id == "1700000000000_abc123"
    assert config.window_info.size == {"width": 520, "height": 933}
    assert settings.get_players_config() == 6


def test_find_all_matched_windows_uses_worker_window_data(data_dir, wm):
    screen = FakeScreen([window_data("GVvmos_001", 10, 110), window_data("Finder", 0, 0)])
    service = _service(screen)
    (info,) = asyncio.run(service._find_all_matched_window_async("gvvmos"))  # 忽略大小写
    assert info.box == {"left": 10, "top": 110, "right": 530, "bottom": 1043}
    assert info.position == {"x": 10, "y": 110}
    assert info.size == {"width": 520, "height": 933}


def test_build_window_configs():
    a = WindowInfo(title="GVvmos_001", box={}, position={"x": 10, "y": 110}, size={}, alias="")
    b = WindowInfo(title="GVvmos_002", box={}, position={"x": 553, "y": 110}, size={}, alias="other")
    ca, cb = build_window_configs([a, b], is_auto_service=False)
    assert re.fullmatch(r"\d{13}_[0-9a-z]{6}", ca.trace_id)
    assert ca.trace_id != cb.trace_id
    assert ca.window_info.alias == "GVvmos_001"  # 别名就是窗口标题
    assert cb.window_info.alias == "GVvmos_002"
    assert (ca.debug, ca.is_auto_service, ca.gv_server) == (False, False, "localhost")
    assert a.alias == ""  # 不修改输入


def test_reset_windows_backs_up_and_replaces(data_dir):
    settings = SettingService()
    first = build_window_configs(
        [WindowInfo(title="A", box={}, position={"x": 1, "y": 2}, size={})], True
    )
    reset_windows(settings, first, players=6)
    second = build_window_configs(
        [WindowInfo(title="B", box={}, position={"x": 3, "y": 4}, size={})], True
    )
    result = reset_windows(settings, second, players=5)
    assert [c.window_info.title for c in result.windows] == ["B"]
    assert settings.get_players_config() == 5
    backups = list((data_dir / "settings").glob("autoconfig_bak_*.json"))
    assert backups
    with pytest.raises(ValueError):
        reset_windows(settings, [], players=6)


def test_update_all_auto_service(data_dir):
    settings = SettingService()
    configs = build_window_configs(
        [WindowInfo(title=t, box={}, position={"x": 0, "y": 0}, size={}) for t in "AB"], True
    )
    reset_windows(settings, configs, 6)
    updated = update_all_auto_service(settings, False)
    assert [c.is_auto_service for c in updated] == [False, False]


def test_start_all_captures_uses_config_region_and_skips_missing(data_dir, wm):
    screen = FakeScreen([window_data("GVvmos_001", 10, 110)])
    emitted = []
    service = _service(screen, emitted, pad_codes={"GVvmos_001": "AC001"})
    live = WindowConfig(**OLD_AUTOCONFIG["windows"][0])
    gone = live.model_copy(deep=True)
    gone.trace_id = "t-gone"
    gone.window_info.title = "GVvmos_099"
    service.setting_service.add_window_config(live)
    service.setting_service.add_window_config(gone)

    async def run():
        results = await service.start_all_captures()
        await asyncio.sleep(0.05)  # 让截图任务跑一次
        again = await service.start_all_captures()
        return results, again

    results, again = asyncio.run(run())
    assert [r["trace_id"] for r in results["success"]] == [live.trace_id]
    assert results["error"] == [{"trace_id": "t-gone", "title": "GVvmos_099", "error": "missing_window"}]
    assert [r["trace_id"] for r in again["already_running"]] == [live.trace_id]
    # 截图区域直接用配置里的 box / size，不重新查找窗口
    assert screen.regions[0] == (10, 110, 520, 933)
    assert wm.watchdog_reasons == ["start_capture"]
    state = service.get_capture_state(live.trace_id)
    assert state.pad_code == "AC001"
    assert state.trace_window_alias == "GVvmos_001"


def test_start_capture_without_window_info_finds_by_title(data_dir, wm):
    screen = FakeScreen([window_data("xx GVvmos_002 yy", 553, 110)])
    service = _service(screen)

    async def run():
        info = await service.start_capture("GVvmos_002", trace_id="t1")
        await service.stop_capture("t1")
        return info

    info = asyncio.run(run())
    assert info.title == "xx GVvmos_002 yy"  # 子串匹配，取第一个
    assert screen.permission_checks == 1
    with pytest.raises(ValueError):
        asyncio.run(service.start_capture("nope", trace_id="t2"))


def test_stop_capture_deletes_window_config(data_dir, wm):
    screen = FakeScreen([window_data("GVvmos_001", 10, 110)])
    service = _service(screen)
    config = WindowConfig(**OLD_AUTOCONFIG["windows"][0])
    service.setting_service.add_window_config(config)

    async def run():
        await service.start_all_captures()
        await service.stop_all_captures()

    asyncio.run(run())
    assert service.capture_states == {}
    assert service.setting_service.get_all_configs() == []  # 停止后删除配置
