"""
Screen Worker - 独立进程处理 macOS 图形 API 调用

此模块运行在独立的子进程中，用于隔离可能导致 freeze 的 macOS 图形系统调用：
- pywinctl 窗口查询 (getAllTitles, getWindowsWithTitle, checkPermissions)
- mss 截图

设计目标：
1. 主进程永不 freeze - 即使 Worker freeze，主进程也能正常运行
2. Worker freeze 时自动重启 - Watchdog 检测到心跳超时后 kill 并重启
"""

import errno
import json
import sys
import time
import traceback
from multiprocessing.connection import Connection
from typing import Any, Dict, Optional

# ============================================================
# 以下 import 是有 freeze 风险的，但在 Worker 进程中执行是安全的
# ============================================================
import pywinctl as pwc
import mss
from PIL import Image


class ScreenWorker:
    """
    屏幕操作 Worker - 在独立进程中执行图形 API 调用
    
    支持的命令:
    - ping: 心跳检测
    - get_all_titles: 获取所有窗口标题
    - get_windows_with_title: 根据标题获取窗口列表
    - check_permissions: 检查并请求权限
    - screenshot: 使用 MSS 截图
    """
    
    def __init__(self, conn: Connection):
        """
        初始化 Worker
        
        Args:
            conn: 与主进程通信的管道连接
        """
        self.conn = conn
        self.running = True
        self._sct = None  # 持久化的 MSS 实例
        self._sct_shot_count = 0  # 截图计数，用于定期回收 MSS 实例
        self._SCT_SHOTS_BEFORE_RECYCLING = 1000  # 每 N 次截图后回收一次 MSS 实例
        self._log("Worker 进程初始化完成")
    
    def _log(self, message: str):
        """输出日志到标准错误（避免与 IPC 数据混淆）"""
        print(f"[ScreenWorker] {message}", file=sys.stderr, flush=True)
    
    def _send_response(self, request_id: str, success: bool, data: Any = None, error: str = None):
        """
        发送响应到主进程
        
        Args:
            request_id: 请求ID，用于匹配请求和响应
            success: 是否成功
            data: 返回数据
            error: 错误信息
        """
        response = {
            "request_id": request_id,
            "success": success,
            "data": data,
            "error": error
        }
        try:
            self.conn.send(response)
        except Exception as e:
            self._log(f"发送响应失败: {e}")

    def _get_sct(self) -> Optional[mss.mss]:
        """获取或创建持久化的 MSS 实例"""
        if self._sct is None:
            try:
                self._sct = mss.mss()
                self._log("MSS 实例已初始化")
            except Exception as e:
                self._log(f"MSS 初始化失败: {e}")
                self._sct = None
        return self._sct
    
    def run(self):
        """
        Worker 主循环 - 处理来自主进程的请求
        """
        self._log("Worker 主循环启动")
        
        while self.running:
            try:
                # 等待接收请求（阻塞）
                if not self.conn.poll(timeout=1.0):
                    continue
                
                request = self.conn.recv()
                
                if not isinstance(request, dict):
                    self._log(f"收到无效请求格式: {type(request)}")
                    continue
                
                cmd = request.get("cmd")
                args = request.get("args", {})
                request_id = request.get("request_id", "unknown")
                
                # 处理命令
                self._handle_command(cmd, args, request_id)
                
            except EOFError:
                self._log("连接已关闭，退出 Worker")
                self.running = False
                break
            except BrokenPipeError:
                self._log("Pipe 已断开，退出 Worker")
                self.running = False
                break
            except OSError as e:
                if e.errno == errno.EBADF:
                    self._log("连接句柄已失效，退出 Worker")
                    self.running = False
                    break
                self._log(f"Worker 主循环异常: {e}\n{traceback.format_exc()}")
            except Exception as e:
                self._log(f"Worker 主循环异常: {e}\n{traceback.format_exc()}")
                # 未知异常保留循环，避免单次命令失败直接退出
    
    def _handle_command(self, cmd: str, args: Dict, request_id: str):
        """
        处理命令请求
        
        Args:
            cmd: 命令名称
            args: 命令参数
            request_id: 请求ID
        """
        try:
            if cmd == "ping":
                # 心跳响应
                self._send_response(request_id, True, {"pong": time.time()})
            
            elif cmd == "shutdown":
                # 关闭 Worker
                self._log("收到关闭命令")
                self._send_response(request_id, True, {"message": "shutting down"})
                self.running = False
            
            elif cmd == "get_all_titles":
                # 获取所有窗口标题
                titles = pwc.getAllTitles()
                self._send_response(request_id, True, {"titles": titles})
            
            elif cmd == "get_windows_with_title":
                # 根据标题获取窗口列表
                title = args.get("title", "")
                condition = args.get("condition", "CONTAINS")
                flags = args.get("flags", "IGNORECASE")
                
                # 转换条件参数
                cond = getattr(pwc.Re, condition, pwc.Re.CONTAINS)
                flag = getattr(pwc.Re, flags, pwc.Re.IGNORECASE)
                windows = pwc.getWindowsWithTitle(title, condition=cond, flags=flag)
                # 序列化窗口信息
                windows_data = []
                for win in windows:
                    windows_data.append({
                        "title": win.title,
                        "left": win.left,
                        "top": win.top,
                        "right": win.right,
                        "bottom": win.bottom,
                        "width": win.width,
                        "height": win.height,
                        "isActive": win.isActive if hasattr(win, 'isActive') else False
                    })
                
                self._send_response(request_id, True, {"windows": windows_data})
            
            elif cmd == "check_permissions":
                # 检查权限
                activate = args.get("activate", True)
                result = pwc.checkPermissions(activate)
                self._send_response(request_id, True, {"result": result})
            
            elif cmd == "screenshot":
                # 使用 MSS 截图（Worker 内运行，避免主进程风险）
                import base64
                from io import BytesIO
                
                region = args.get("region")  # (left, top, width, height) 或 None
                image_format = (args.get("format") or "jpeg").lower()
                if image_format not in ("jpeg", "png"):
                    self._send_response(request_id, False, error=f"不支持的图片格式: {image_format}")
                    return
                monitor = None
                if region and len(region) == 4:
                    monitor = {
                        "left": region[0],
                        "top": region[1],
                        "width": region[2],
                        "height": region[3],
                    }
                
                sct = self._get_sct()
                if not sct:
                    self._send_response(request_id, False, error="MSS 初始化失败")
                    return
                
                sct_img = sct.grab(monitor or sct.monitors[0])
                screenshot = Image.frombytes("RGB", sct_img.size, sct_img.rgb)
                
                # 转换为 base64
                buffered = BytesIO()
                if image_format == "png":
                    screenshot.save(buffered, format="PNG")
                else:
                    screenshot.save(buffered, format="JPEG", quality=75)
                img_base64 = base64.b64encode(buffered.getvalue()).decode()
                
                self._send_response(request_id, True, {
                    "image_base64": img_base64,
                    "format": image_format,
                    "size": {"width": screenshot.width, "height": screenshot.height}
                })

                # 定期回收 MSS 实例，防止文件描述符泄漏
                self._sct_shot_count += 1
                if self._sct_shot_count >= self._SCT_SHOTS_BEFORE_RECYCLING:
                    self._log(f"MSS 实例已达到 {self._sct_shot_count} 次截图，回收并重新创建")
                    try:
                        self._sct.close()
                    except Exception:
                        pass
                    self._sct = None
                    self._sct_shot_count = 0

            else:
                self._send_response(request_id, False, error=f"未知命令: {cmd}")
        
        except Exception as e:
            error_msg = f"执行命令 {cmd} 时出错: {e}\n{traceback.format_exc()}"
            self._log(error_msg)
            self._send_response(request_id, False, error=str(e))


def worker_main(conn: Connection):
    """
    Worker 进程入口函数
    
    Args:
        conn: 与主进程通信的管道连接
    """
    try:
        worker = ScreenWorker(conn)
        worker.run()
    except Exception as e:
        print(f"[ScreenWorker] Worker 进程异常退出: {e}", file=sys.stderr, flush=True)
        traceback.print_exc()
    finally:
        conn.close()


if __name__ == "__main__":
    # 用于测试 - 不应直接运行
    print("此模块应通过 WorkerManager 启动，不应直接运行")
