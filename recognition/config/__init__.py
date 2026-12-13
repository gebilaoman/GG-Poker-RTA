import os

from app import paths

# 截图目录：遮罩动画检测的截图也保存在这里（和截图循环的调试截图同一个目录）
SCREENSHOTS_DIR = str(paths.data_dir() / "screenshots")
