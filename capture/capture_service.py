"""窗口捕获服务：按窗口配置启动、停止捕获。
"""

from __future__ import annotations

import asyncio
import base64
import logging
import os
import time
from datetime import datetime
from typing import Callable, Dict, List, Mapping, Optional, Tuple

from capture.capture_state import CaptureState
from capture.models import WindowInfo
from capture.setting_service import SettingService
from capture.window_config_filter import split_configs_by_live_window_titles
from engine.bus import CaptureStatus, FrameCaptured, Message
from screen.manager import get_worker_manager
from screen.proxy import screen_proxy

logger = logging.getLogger(__name__)

EmitFn = Callable[[Message], None]


class CaptureService:
    """窗口捕获服务"""

    def __init__(
        self,
        setting_service: Optional[SettingService] = None,
        screen=screen_proxy,
        emit: Optional[EmitFn] = None,
        worker_manager_getter=get_worker_manager,
    ):
        self.capture_states: Dict[str, CaptureState] = {}  # 使用 trace_id 作为键
        self.setting_service = setting_service or SettingService()
        self._screen = screen
        self._vmos_mapping: Dict[str, str] = {}
        self._emit = emit or (lambda message: None)
        self._get_worker_manager = worker_manager_getter

    # ---------- 查找窗口 ----------

    async def _find_matching_window_async(self, target_title: str) -> Optional[WindowInfo]:
        """
        查找匹配的窗口 (异步版本 - 使用 Worker 进程隔离)

        注意: 此方法通过 Worker 进程执行 pywinctl 调用，避免主进程 freeze
        """
        try:
            # 通过 Worker 进程获取所有窗口标题
            all_titles = await self._screen.get_all_titles()
            if not all_titles:
                logger.warning("[Capture] 未找到任何窗口")
                return None

            # 直接使用目标标题进行匹配
            for title in all_titles:
                if target_title in title:
                    # 通过 Worker 进程获取窗口信息
                    windows = await self._screen.get_windows_with_title(title)
                    if windows:
                        window_info = self._convert_window_data_to_info(windows[0])
                        logger.info(f"[Capture] 找到匹配窗口: {title}")
                        return window_info

            logger.warning(f"[Capture] 未找到包含 '{target_title}' 的窗口")
            return None

        except Exception as e:
            logger.error(f"[Capture] 查找匹配窗口时出错: {str(e)}")
            return None

    async def _find_all_matched_window_async(self, target_title: str) -> Optional[List[WindowInfo]]:
        """查找所有匹配的窗口 (异步版本)"""
        try:
            # 通过 Worker 进程获取窗口列表，避免主进程 freeze
            windows_list = await self._screen.get_windows_with_title(target_title)
            result = [self._convert_window_data_to_info(w) for w in windows_list]

            logger.info(f"[Capture] 找到 {len(result)} 个包含 '{target_title}' 的窗口")
            return result

        except Exception as e:
            logger.error(f"[Capture] 查找匹配窗口时出错: {str(e)}")
            return None

    def _convert_window_data_to_info(self, window_data) -> WindowInfo:
        """将 WindowData 转换为 WindowInfo"""
        return WindowInfo(
            title=window_data.title,
            box={
                "left": window_data.left,
                "top": window_data.top,
                "right": window_data.right,
                "bottom": window_data.bottom,
            },
            position={"x": window_data.left, "y": window_data.top},
            size={"width": window_data.width, "height": window_data.height},
        )

    def set_vmos_mapping(self, mapping: Optional[Mapping[str, str]]) -> None:
        self._vmos_mapping = dict(mapping or {})

    def _resolve_vmos_pad_identity(self, window_title: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
        """基于窗口标题解析 VMOS padName / padCode。"""
        if not window_title:
            return None, None

        normalized_title = str(window_title).strip()
        vmos_mapping = self._vmos_mapping
        pad_code = vmos_mapping.get(normalized_title)
        if pad_code:
            return normalized_title, pad_code

        return normalized_title, None

    # ---------- 启动、停止 ----------

    async def start_capture(
        self,
        window_title: str,
        debug: bool = False,
        trace_id: Optional[str] = None,
        window_info: Optional[WindowInfo] = None,
        is_local: bool = False,
        local_source: Optional[str] = None,
        is_auto_service: bool = True,
    ) -> WindowInfo:
        """开始捕获指定窗口"""
        if not trace_id:
            raise ValueError("trace_id 不能为空")

        if trace_id in self.capture_states and self.capture_states[trace_id].is_capturing:
            raise ValueError("该 trace_id 的捕获任务已在运行")

        if is_local:
            if not local_source:
                # 如果没有local_source但提供了window_info, 则使用该window_info去截图
                if window_info:
                    logger.info("[Capture] 本地模式下没有local_source，但提供了window_info，将使用window_info截图并保存")
                else:
                    raise ValueError("本地模式需要提供local_source参数或window_info参数")
            elif not os.path.exists(local_source):
                raise ValueError(f"指定的本地图片目录不存在: {local_source}")

        # 如果不是本地模式，检查窗口权限
        if not is_local:
            # 通过 Worker 进程检查权限，避免主进程 freeze
            await self._screen.check_permissions(True)

            # 如果提供了window_info，直接使用它
            if window_info:
                logger.info(f"[Capture] 使用提供的窗口信息: {window_info.title}")
            else:
                # 否则通过标题查找窗口（使用异步版本）
                all_titles = await self._screen.get_all_titles()
                logger.info(f"[Capture] 可用窗口: {all_titles}")
                logger.info(f"[Capture] 目标窗口: {window_title}")
                window_info = await self._find_matching_window_async(window_title)
                if not window_info:
                    raise ValueError(f"未找到匹配的窗口: '{window_title}'")
        else:
            # 本地模式下，如果没有提供window_info，创建一个假的
            if not window_info:
                window_info = WindowInfo(
                    title=window_title or "Local Source",
                    box={"left": 0, "top": 0, "right": 1000, "bottom": 1000},
                    position={"x": 0, "y": 0},
                    size={"width": 1000, "height": 1000},
                )

        state = CaptureState()
        state.is_capturing = True
        state.window_title = window_info.title if window_info else None
        state.debug = debug
        state.trace_id = trace_id
        state.trace_window_alias = window_info.alias if window_info else None
        state.window_info = window_info
        state.is_local = is_local
        state.local_source = local_source
        state.is_auto_service = is_auto_service
        state.pad_name, state.pad_code = self._resolve_vmos_pad_identity(state.window_title)

        if state.pad_code:
            logger.info(f"[Capture] trace_id={trace_id} 关联 VMOS pad: {state.pad_name} -> {state.pad_code}")
        else:
            logger.warning(f"[Capture] trace_id={trace_id} 未匹配到 VMOS padCode, window_title={state.window_title}")

        if window_info:
            state.last_window_position = (
                window_info.box["left"],
                window_info.box["top"],
                window_info.size["width"],
                window_info.size["height"],
            )

        logger.info(f"[Capture] 开始{'本地' if is_local else ''}捕获窗口 '{window_info.title}'，调试模式: {debug}")

        state.capture_task = asyncio.create_task(self._capture_window(window_info.title, trace_id))

        self.capture_states[trace_id] = state
        self._emit_status(state)

        # 启用 Watchdog 监控（真正开始捕获后再监控，避免启动阶段误判）
        try:
            self._get_worker_manager().enable_watchdog_monitor("start_capture")
        except Exception:
            pass

        return window_info

    async def stop_capture(self, trace_id: str, notify_leave: bool = True):
        """Stop capturing a window"""
        if trace_id not in self.capture_states or not self.capture_states[trace_id].is_capturing:
            raise ValueError("No capture is running for this trace_id")

        state = self.capture_states[trace_id]
        state.is_capturing = False

        if state.capture_task:
            state.capture_task.cancel()
            try:
                await state.capture_task
            except asyncio.CancelledError:
                pass

        logger.info(f"[Capture] Stopped capture for trace_id: {trace_id}")

        logger.info(f"[Capture] 清理 capture state for trace_id: {trace_id}")
        if state:
            state.last_image = None
            state.window_info = None
        del self.capture_states[trace_id]
        self._emit_status(state)

        # 停止捕获后，删除窗口配置
        try:
            if self.setting_service.delete_window_config(trace_id):
                logger.info(f"[Capture] 已删除窗口配置: {trace_id}")
            else:
                logger.warning(f"[Capture] 删除窗口配置失败或配置不存在: {trace_id}")
        except Exception as e:
            logger.error(f"[Capture] 删除窗口配置时出错: {str(e)}")

    def get_capture_state(self, trace_id: str) -> Optional[CaptureState]:
        """获取捕获会话的当前状态"""
        return self.capture_states.get(trace_id)

    async def start_all_captures(self) -> Dict:
        """启动所有窗口的捕获任务

        注意：此方法只负责启动捕获，不负责清理其他任务。
        如需清理现有捕获任务，请在调用前自行处理。
        """
        results = {"success": [], "error": [], "already_running": []}

        try:
            # 获取所有窗口配置
            window_configs = self.setting_service.get_all_configs()
            logger.info(f"[Capture] 开始启动所有窗口捕获，共 {len(window_configs)} 个窗口")

            actual_window_titles = set(await self._screen.get_all_titles())
            logger.info(f"[Capture] 当前系统窗口标题数量: {len(actual_window_titles)}")
            valid_configs, missing_configs = split_configs_by_live_window_titles(window_configs, actual_window_titles)

            for config in missing_configs:
                logger.warning(
                    f"[Capture] 跳过残留配置，未找到真实窗口: trace_id={config.trace_id} title={config.window_info.title}"
                )
                results["error"].append(
                    {"trace_id": config.trace_id, "title": config.window_info.title, "error": "missing_window"}
                )

            # 逐个启动窗口捕获
            for config in valid_configs:
                try:
                    is_auto_service = config.is_auto_service
                    state = self.get_capture_state(config.trace_id)

                    if state and state.is_capturing:
                        logger.info(f"[Capture] 窗口 '{config.window_info.title}' 已在运行中，跳过")
                        results["already_running"].append(
                            {"trace_id": config.trace_id, "title": config.window_info.title}
                        )
                        continue

                    # 启动捕获
                    await self.start_capture(
                        window_title=config.window_info.title,
                        debug=config.debug,
                        trace_id=config.trace_id,
                        window_info=config.window_info,
                        is_local=False,
                        local_source=None,
                        is_auto_service=is_auto_service,
                    )

                    logger.info(f"[Capture] 成功启动窗口 '{config.window_info.title}' 的捕获")
                    results["success"].append({"trace_id": config.trace_id, "title": config.window_info.title})

                except Exception as e:
                    logger.error(f"[Capture] 启动窗口 '{config.window_info.title}' 捕获失败: {str(e)}")
                    results["error"].append(
                        {"trace_id": config.trace_id, "title": config.window_info.title, "error": str(e)}
                    )

            logger.info(
                f"[Capture] 启动所有窗口捕获完成，成功: {len(results['success'])}, "
                f"已运行: {len(results['already_running'])}, 失败: {len(results['error'])}"
            )
            return results

        except Exception as e:
            logger.error(f"[Capture] 启动所有窗口捕获过程中出错: {str(e)}")
            raise

    async def stop_all_captures(self) -> Dict:
        """停止所有窗口的捕获任务"""
        results = {"success": [], "error": [], "not_running": []}

        try:
            running_trace_ids = list(self.capture_states.keys())
            logger.info(f"[Capture] 开始停止所有窗口捕获，共 {len(running_trace_ids)} 个捕获状态")

            for trace_id in running_trace_ids:
                try:
                    state = self.capture_states.get(trace_id)

                    if not state:
                        logger.info(f"[Capture] trace_id '{trace_id}' 对应的状态不存在，跳过")
                        results["not_running"].append({"trace_id": trace_id, "title": "未知窗口"})
                        continue

                    if not state.is_capturing:
                        logger.info(f"[Capture] 窗口 '{state.window_title}' 未在运行中，跳过")
                        results["not_running"].append({"trace_id": trace_id, "title": state.window_title})
                        continue

                    await self.stop_capture(trace_id, notify_leave=False)

                    logger.info(f"[Capture] 成功停止窗口 '{state.window_title}' 的捕获")
                    results["success"].append({"trace_id": trace_id, "title": state.window_title})

                except Exception as e:
                    state = self.capture_states.get(trace_id)
                    window_title = state.window_title if state else "未知窗口"
                    logger.error(f"[Capture] 停止窗口 '{window_title}' 捕获失败: {str(e)}")
                    results["error"].append({"trace_id": trace_id, "title": window_title, "error": str(e)})

            logger.info(
                f"[Capture] 停止所有窗口捕获完成，成功: {len(results['success'])}, "
                f"未运行: {len(results['not_running'])}, 失败: {len(results['error'])}"
            )
            return results

        except Exception as e:
            logger.error(f"[Capture] 停止所有窗口捕获过程中出错: {str(e)}")
            raise

    async def get_all_captures_status(self) -> List[Dict]:
        """获取所有窗口的捕获状态"""
        results = []
        for config in self.setting_service.get_all_configs():
            state = self.get_capture_state(config.trace_id)
            status = {
                "trace_id": config.trace_id,
                "title": config.window_info.title,
                "is_capturing": False,
                "last_capture_time": None,
            }
            if state:
                status["is_capturing"] = state.is_capturing
                status["last_capture_time"] = (
                    state.last_capture_time.isoformat() if state.last_capture_time else None
                )
            results.append(status)
        return results

    # ---------- 截图循环 ----------

    async def _capture_window(self, window_title: str, trace_id: str):
        """窗口捕获主循环。

        当前：截一张预览图，然后等待停止。
        """
        state = self.capture_states.get(trace_id)
        await asyncio.sleep(0)  # 等 start_capture 把 state 放进 capture_states
        state = self.capture_states.get(trace_id) or state
        if state is None or state.is_local:
            return
        info = state.window_info
        region = (info.box["left"], info.box["top"], info.size["width"], info.size["height"])
        data = await asyncio.to_thread(self._screen.screenshot_sync, region)
        if data and "image_base64" in data:
            size = data.get("size") or {}
            state.last_capture_time = datetime.now()
            frame = FrameCaptured(
                trace_id=trace_id,
                image=base64.b64decode(data["image_base64"]),
                width=int(size.get("width", 0)),
                height=int(size.get("height", 0)),
                at=time.time(),
            )
            logger.info(f"[Capture] {trace_id} 预览截图成功：{frame.width}×{frame.height}")
            self._emit(frame)
        else:
            logger.warning(f"[Capture] {trace_id} 预览截图失败：{self._screen.get_last_worker_error()}")
        while state.is_capturing:
            await asyncio.sleep(1)

    # ---------- 界面消息 ----------

    def _emit_status(self, state: CaptureState) -> None:
        self._emit(
            CaptureStatus(
                trace_id=state.trace_id,
                title=state.window_title or "",
                alias=state.trace_window_alias or "",
                is_capturing=state.is_capturing,
                is_auto_service=state.is_auto_service,
                pad_code=state.pad_code,
            )
        )
