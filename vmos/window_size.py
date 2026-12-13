"""把 VMOS 云手机窗口设成标准尺寸。

识别区域按 520×933 像素标定，所以 VMOS 窗口必须是 520×933（4K 屏 1 倍缩放）。
用 AppleScript 通过 System Events 设置窗口尺寸，只改尺寸，不改位置。
"""

from __future__ import annotations

import asyncio
import logging

logger = logging.getLogger(__name__)

# VMOSCloud 桌面客户端的进程名
VMOSCLOUD_PROCESS = "VMOSCloud"
# VMOS 窗口标准尺寸（宽, 高）
STANDARD_WINDOW_SIZE = (520, 933)


def _resize_script(window_title: str, width: int, height: int) -> str:
    return f'''
        tell application "System Events"
            tell process "{VMOSCLOUD_PROCESS}"
                try
                    set win to window "{window_title}"
                    set size of win to {{{width}, {height}}}
                end try
            end tell
        end tell
        '''


async def set_window_size(window_title: str, width: int, height: int) -> None:
    """设置窗口尺寸。失败只记日志（调用方重新查找窗口，以实际尺寸为准）。"""
    try:
        proc = await asyncio.create_subprocess_exec(
            'osascript', '-e', _resize_script(window_title, width, height),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        await proc.communicate()
    except Exception as e:
        logger.error(f"[VmosWindow] AppleScript 设置窗口尺寸失败: {window_title} - {str(e)}")
