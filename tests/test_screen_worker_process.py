"""用真实子进程测试 Screen Worker：启动、心跳、截图、停止。

需要 macOS。没有屏幕录制权限时 mss 仍能截图（只是拿不到其他应用的内容），所以这个测试不依赖权限。
"""

import asyncio
import base64
import sys
from io import BytesIO

import pytest
from PIL import Image

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="只在 macOS 上运行")


@pytest.fixture
def proxy():
    import screen.manager as manager_module
    from screen.proxy import ScreenWorkerProxy

    manager_module._worker_manager = None
    manager_module.WorkerManager._instance = None
    p = ScreenWorkerProxy()
    yield p
    p.shutdown()
    manager_module._worker_manager = None
    manager_module.WorkerManager._instance = None


def _decode(data):
    return Image.open(BytesIO(base64.b64decode(data["image_base64"])))


def test_start_ping_screenshot_stop(proxy):
    assert proxy.ensure_worker_running()
    assert proxy.worker_state() == ("RUNNING", 0)
    pid = proxy.manager.worker_process.pid

    # 同步截图（引擎里通过 asyncio.to_thread 调用）
    data = proxy.screenshot_sync((0, 0, 120, 80))
    assert data is not None, proxy.get_last_worker_error()
    image = _decode(data)
    assert image.format == "JPEG"
    # Retina 屏是 2 倍像素
    assert (image.width, image.height) in ((120, 80), (240, 160))
    assert data["size"] == {"width": image.width, "height": image.height}

    png = proxy.screenshot_sync((0, 0, 50, 50), image_format="png")
    assert _decode(png).format == "PNG"

    bad = proxy.screenshot_sync((0, 0, 50, 50), image_format="bmp")
    assert bad is None
    assert "不支持的图片格式" in proxy.get_last_worker_error()

    # 异步截图
    data = asyncio.run(proxy.screenshot((0, 0, 60, 40)))
    assert data is not None, proxy.get_last_worker_error()

    proxy.shutdown()
    assert proxy.worker_state()[0] == "STOPPED"
    assert not proxy.manager.worker_process
    import os

    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)


def test_restart_replaces_process(proxy):
    assert proxy.ensure_worker_running()
    old_pid = proxy.manager.worker_process.pid
    proxy.manager.RESTART_COOLDOWN = 0.0
    assert proxy.manager.request_restart("test") is True
    new_pid = proxy.manager.worker_process.pid
    assert new_pid != old_pid
    assert proxy.worker_state() == ("RUNNING", 1)
    assert proxy.screenshot_sync((0, 0, 40, 40)) is not None
