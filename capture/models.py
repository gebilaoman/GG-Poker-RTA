"""窗口配置模型。
"""

from typing import Dict, Optional

from pydantic import BaseModel


class WindowInfo(BaseModel):
    title: str
    box: Dict[str, int]  # left, top, right, bottom
    position: Dict[str, int]  # x, y
    size: Dict[str, int]  # width, height
    alias: Optional[str] = ''

class WindowConfig(BaseModel):
    trace_id: str
    window_info: WindowInfo
    debug: bool = False
    is_auto_service: bool = True
    gv_server: str = "localhost"
