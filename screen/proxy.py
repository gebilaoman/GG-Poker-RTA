"""
Screen Worker Proxy - 主进程代理接口

提供与 pywinctl 相似的 API 接口，内部通过 IPC 调用 Worker 进程。
mss、pywinctl 只能在 Worker 进程里调用，主进程一律通过 screen_proxy。

设计目标：
1. 提供同步和异步两套接口
2. 自动处理 Worker 启动和错误恢复

使用示例:
    # 异步调用
    titles = await screen_proxy.get_all_titles()
    windows = await screen_proxy.get_windows_with_title("GVvmos")

    # 同步调用（用于非异步上下文）
    titles = screen_proxy.get_all_titles_sync()

多窗口：所有会话共用一个 Worker。请求带 request_id，并发调用安全。
"""

from typing import Any, Dict, List, Optional, Tuple, NamedTuple
from dataclasses import dataclass

import logging

from screen.manager import get_worker_manager

logger = logging.getLogger(__name__)


class Box(NamedTuple):
    """与 pywinctl Rect 接口兼容的边界框"""
    left: int
    top: int
    right: int
    bottom: int

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top


@dataclass
class WindowData:
    """
    窗口数据类 - 模拟 pywinctl 的 Window 对象
    
    此类包装从 Worker 返回的窗口数据，提供与原 pywinctl Window 对象类似的接口
    """
    title: str
    left: int
    top: int
    right: int
    bottom: int
    width: int
    height: int
    isActive: bool = False
    
    @property
    def size(self) -> Tuple[int, int]:
        """返回窗口尺寸 (width, height)"""
        return (self.width, self.height)
    
    @property
    def position(self) -> Tuple[int, int]:
        """返回窗口位置 (left, top)"""
        return (self.left, self.top)
    
    @property
    def box(self) -> Box:
        """返回窗口边界框 (left, top, right, bottom)"""
        return Box(self.left, self.top, self.right, self.bottom)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "title": self.title,
            "left": self.left,
            "top": self.top,
            "right": self.right,
            "bottom": self.bottom,
            "width": self.width,
            "height": self.height,
            "size": self.size,
            "position": self.position,
            "box": self.box,
            "isActive": self.isActive
        }


class ScreenWorkerProxy:
    """
    Screen Worker 代理类 - 提供与 pywinctl 兼容的接口
    
    所有图形 API 调用都通过此代理转发到 Worker 进程执行，
    避免在主进程中直接调用可能导致 freeze 的 API。
    """
    
    def __init__(self):
        """初始化代理"""
        self._manager = None
        self._last_worker_error: Optional[str] = None
    
    @property
    def manager(self):
        """懒加载 WorkerManager"""
        if self._manager is None:
            self._manager = get_worker_manager()
        return self._manager
    
    # ========================================
    # 异步接口 - 推荐在 async 上下文中使用
    # ========================================
    
    async def get_all_titles(self, timeout=50.0) -> List[str]:
        """
        获取所有窗口标题 (异步)
        
        Returns:
            List[str]: 窗口标题列表，如果出错返回空列表
        """
        try:
            result = await self.manager.call_async("get_all_titles", timeout=timeout)
            if result.get("success"):
                return result.get("data", {}).get("titles", [])
            else:
                logger.warning(f"[ScreenProxy] get_all_titles 失败: {result.get('error')}")
                return []
        except Exception as e:
            logger.error(f"[ScreenProxy] get_all_titles 异常: {e}")
            return []
    
    async def get_windows_with_title(
        self, 
        title: str, 
        condition: str = "CONTAINS", 
        flags: str = "IGNORECASE",
        timeout: float = 50.0           # 获取窗口列表的超时时间设置长一些
    ) -> List[WindowData]:
        """
        根据标题获取窗口列表 (异步)
        
        Args:
            title: 窗口标题（或部分标题）
            condition: 匹配条件，可选 "CONTAINS", "STARTSWITH", "ENDSWITH", "MATCH"
            flags: 匹配标志，可选 "IGNORECASE"
            
        Returns:
            List[WindowData]: 窗口数据列表，如果出错返回空列表
        """
        try:
            result = await self.manager.call_async("get_windows_with_title", {
                "title": title,
                "condition": condition,
                "flags": flags,
                "timeout": timeout
            })
            
            if result.get("success"):
                windows_data = result.get("data", {}).get("windows", [])
                return [WindowData(**w) for w in windows_data]
            else:
                logger.warning(f"[ScreenProxy] get_windows_with_title 失败: {result.get('error')}")
                return []
        except Exception as e:
            logger.error(f"[ScreenProxy] get_windows_with_title 异常: {e}")
            return []
    
    async def check_permissions(self, activate: bool = True) -> bool:
        """
        检查并请求权限 (异步)
        
        Args:
            activate: 是否激活权限请求对话框
            
        Returns:
            bool: 是否有权限
        """
        try:
            result = await self.manager.call_async("check_permissions", {"activate": activate})
            if result.get("success"):
                return result.get("data", {}).get("result", False)
            else:
                logger.warning(f"[ScreenProxy] check_permissions 失败: {result.get('error')}")
                return False
        except Exception as e:
            logger.error(f"[ScreenProxy] check_permissions 异常: {e}")
            return False
    
    async def screenshot(
        self, region: Tuple[int, int, int, int] = None, image_format: str = "jpeg"
    ) -> Optional[Dict[str, Any]]:
        """
        截图 (异步)，在 Worker 进程里用 MSS 执行

        Args:
            region: 截图区域 (left, top, width, height)，None 表示全屏
            image_format: "jpeg"（默认，q75）或 "png"

        Returns:
            Optional[Dict]: 包含 image_base64、format 和 size 的字典
        """
        try:
            args = {"region": list(region)} if region else {}
            args["format"] = image_format
            result = await self.manager.call_async("screenshot", args, timeout=3.0)
            if result.get("success"):
                self._last_worker_error = None
                return result.get("data")
            else:
                self._last_worker_error = result.get("error")
                logger.warning(f"[ScreenProxy] screenshot 失败: {result.get('error')}")
                return None
        except Exception as e:
            self._last_worker_error = str(e)
            logger.error(f"[ScreenProxy] screenshot 异常: {e}")
            return None

    def screenshot_sync(
        self, region: Tuple[int, int, int, int] = None, image_format: str = "jpeg"
    ) -> Optional[Dict[str, Any]]:
        """
        截图 (同步)，在 Worker 进程里用 MSS 执行。在事件循环里要用 asyncio.to_thread 调用。

        Args:
            region: 截图区域 (left, top, width, height)，None 表示全屏
            image_format: "jpeg"（默认，q75）或 "png"

        Returns:
            Optional[Dict]: 包含 image_base64、format 和 size 的字典
        """
        try:
            args = {"region": list(region)} if region else {}
            args["format"] = image_format
            result = self.manager.call_sync("screenshot", args, timeout=1.0)
            if result.get("success"):
                self._last_worker_error = None
                return result.get("data")
            self._last_worker_error = result.get("error")
            logger.warning(f"[ScreenProxy] screenshot_sync 失败: {result.get('error')}")
            return None
        except Exception as e:
            self._last_worker_error = str(e)
            logger.error(f"[ScreenProxy] screenshot_sync 异常: {e}")
            return None
    
    # ========================================
    # 同步接口 - 用于非异步上下文
    # ========================================
    
    def get_all_titles_sync(self, timeout: float = 50.0) -> List[str]:
        """获取所有窗口标题 (同步)"""
        try:
            result = self.manager.call_sync("get_all_titles", timeout=timeout)
            if result.get("success"):
                return result.get("data", {}).get("titles", [])
            return []
        except Exception as e:
            logger.error(f"[ScreenProxy] get_all_titles_sync 异常: {e}")
            return []
    
    def get_windows_with_title_sync(
        self, 
        title: str, 
        condition: str = "CONTAINS", 
        flags: str = "IGNORECASE",
        timeout: float = 50.0           # 获取窗口列表的超时时间设置长一些
    ) -> List[WindowData]:
        """根据标题获取窗口列表 (同步)"""
        try:
            result = self.manager.call_sync("get_windows_with_title", {
                "title": title,
                "condition": condition,
                "flags": flags,
                "timeout": timeout
            })
            if result.get("success"):
                windows_data = result.get("data", {}).get("windows", [])
                return [WindowData(**w) for w in windows_data]
            return []
        except Exception as e:
            logger.error(f"[ScreenProxy] get_windows_with_title_sync 异常: {e}")
            return []
    
    def check_permissions_sync(self, activate: bool = True, timeout: float = 20.0) -> bool:
        """检查并请求权限 (同步)"""
        try:
            result = self.manager.call_sync("check_permissions", {"activate": activate}, timeout=timeout)
            if result.get("success"):
                return result.get("data", {}).get("result", False)
            return False
        except Exception as e:
            logger.error(f"[ScreenProxy] check_permissions_sync 异常: {e}")
            return False
    
    # ========================================
    # 辅助方法
    # ========================================
    
    def ensure_worker_running(self) -> bool:
        """确保 Worker 正在运行"""
        return self.manager.ensure_running()

    def worker_state(self) -> Tuple[str, int]:
        """返回 (生命周期状态, 已重启次数)。不会启动 Worker。"""
        manager = self.manager
        return manager.get_lifecycle_state(), manager.restart_count

    def get_last_worker_error(self) -> Optional[str]:
        """返回最近一次 Worker 调用错误，仅用于诊断"""
        return self._last_worker_error
    
    def shutdown(self):
        """关闭 Worker"""
        self.manager.stop()


# 全局单例实例 - 方便直接导入使用
screen_proxy = ScreenWorkerProxy()
