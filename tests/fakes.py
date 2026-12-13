"""测试用的假 Worker 代理：不启动子进程，不调用图形 API。"""

import base64
import io

from PIL import Image

from screen.proxy import WindowData


def jpeg_bytes(width, height, color=(0, 128, 0)):
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), color).save(buffer, format="JPEG", quality=75)
    return buffer.getvalue()


class FakeScreen:
    def __init__(self, windows=(), worker_ok=True):
        self.windows = list(windows)  # WindowData
        self.worker_ok = worker_ok
        self.regions = []
        self.permission_checks = 0
        self.shutdown_calls = 0
        self.state = "STOPPED"
        self.color = (0, 128, 0)  # 改变它，下一帧就和上一帧不同

    # 和 ScreenWorkerProxy 同名的接口
    async def get_all_titles(self, timeout=50.0):
        return [w.title for w in self.windows]

    async def get_windows_with_title(self, title, condition="CONTAINS", flags="IGNORECASE", timeout=50.0):
        return [w for w in self.windows if title.lower() in w.title.lower()]

    async def check_permissions(self, activate=True):
        self.permission_checks += 1
        return True

    def screenshot_sync(self, region=None, image_format="jpeg"):
        self.regions.append(tuple(region) if region else None)
        return {
            "image_base64": base64.b64encode(jpeg_bytes(region[2], region[3], self.color)).decode(),
            "format": image_format,
            "size": {"width": region[2], "height": region[3]},
        }

    def ensure_worker_running(self):
        self.state = "RUNNING" if self.worker_ok else "STOPPED"
        return self.worker_ok

    def worker_state(self):
        return self.state, 0

    def get_last_worker_error(self):
        return None

    def shutdown(self):
        self.shutdown_calls += 1
        self.state = "STOPPED"


def window_data(title, left, top, width=520, height=933):
    return WindowData(
        title=title, left=left, top=top, right=left + width, bottom=top + height, width=width, height=height
    )
