"""窗口捕获服务：按窗口配置启动、停止捕获。
"""

from __future__ import annotations

import asyncio
import base64
import glob
import io
import logging
import os
import re
import time
from datetime import datetime
from io import BytesIO
from typing import Callable, Dict, List, Mapping, Optional, Tuple

from PIL import Image

from app import paths
from capture.capture_state import CaptureState
from capture.models import WindowInfo
from capture.setting_service import SettingService
from capture.table_events import handle_region_events
from capture.table_switch import TableSwitchTask
from capture.window_config_filter import split_configs_by_live_window_titles
from decision.context import Decision, DecisionContext, context_from_result
from decision.provider import DecisionProvider
from engine.bus import ActionExecuted, CaptureStatus, DecisionMade, Message
from infra.live_log import click_line, decision_line, frame_summary, live_logger
from executor.plan import plan_click
from executor.vmos_executor import VmosExecutor
from screen.manager import get_worker_manager
from infra.trace_logger import TraceLogger
from recognition import Recognizer, create_recognizer
from screen.proxy import screen_proxy

logger = logging.getLogger(__name__)

EmitFn = Callable[[Message], None]

CAPTURE_INTERVAL_MS = 100  # 默认截图间隔（毫秒）
TAP_SETTLE_S = 3.0  # 点击弹窗按钮成功后，等画面刷新再继续截图


def screenshots_dir() -> str:
    """调试截图根目录：<数据目录>/screenshots"""
    return str(paths.data_dir() / "screenshots")


class CaptureService:
    """窗口捕获服务"""

    def __init__(
        self,
        setting_service: Optional[SettingService] = None,
        screen=screen_proxy,
        emit: Optional[EmitFn] = None,
        recognizer: Optional[Recognizer] = None,
        capture_interval_ms: int = CAPTURE_INTERVAL_MS,
        debug: bool = False,
        decision_provider: Optional[DecisionProvider] = None,
        executor: Optional[VmosExecutor] = None,
        table_switch_factory: Optional[Callable[..., TableSwitchTask]] = None,
        table_switch_enabled: bool = False,
    ):
        self.capture_states: Dict[str, CaptureState] = {}  # 使用 trace_id 作为键
        self.setting_service = setting_service or SettingService()
        self._screen = screen
        self._vmos_mapping: Dict[str, str] = {}
        self._emit = emit or (lambda message: None)
        self._recognizer: Recognizer = recognizer or create_recognizer()
        # 为 None 时不做决策
        self._decision_provider = decision_provider
        # 为 None 时不点击（config.toml [executor] click_enabled = false）
        self._executor = executor
        self._table_switch_factory = table_switch_factory or TableSwitchTask
        # 盲抓弹窗触发换桌。默认关闭：换桌坐标和当前 GG 界面不符，还没验证
        self.table_switch_enabled = table_switch_enabled
        self.capture_interval_ms = capture_interval_ms
        # config.toml [capture] debug：打开后所有窗口都按调试模式捕获
        self.debug = debug
        # 全局连续截图失败计数（跨窗口聚合），达到阈值时重启 Worker
        self.global_consecutive_capture_failures = 0
        # 交给识别处理的整图用无损 PNG
        self.use_lossless_for_process = True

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

        debug = debug or self.debug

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

        # 创建识别用的 game 对象
        game_config = {
            'game_type': 'gg',
            'game_name': 'GG-Poker',
            'table_name': window_info.title if window_info else window_title,
            'pad_name': state.pad_name,
            'pad_code': state.pad_code,
            'trace_id': trace_id,
            'trace_alias': window_info.alias if window_info else None,
            'is_auto_service': is_auto_service,
            'players': self.setting_service.get_players_config(),
            'session_id': trace_id,
            'create_by': window_info.title,
        }
        state.game = self._recognizer.create_game(game_config, debug)
        logger.info(f"[Capture] 创建 game 实例: trace_id={trace_id}")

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

        # 设置性能日志（如果调试模式开启）
        if debug:
            state.setup_perf_logging()

        # 设置处理追踪日志（始终开启，不受debug控制）
        state.setup_trace_logging()

        state.capture_task = asyncio.create_task(self._capture_window(window_info.title, trace_id))

        self.capture_states[trace_id] = state
        self._emit_status(state)

        # 启用 Watchdog 监控（真正开始捕获后再监控，避免启动阶段误判）
        try:
            get_worker_manager().enable_watchdog_monitor("start_capture")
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

    def _clean_filename(self, filename: str) -> str:
        """清理文件名，移除或替换不安全的字符"""
        # 替换不安全的字符为下划线
        cleaned = re.sub(r'[<>:"/\\|?*]', '_', filename)
        # 将多个连续的下划线替换为单个下划线
        cleaned = re.sub(r'_+', '_', cleaned)
        # 移除首尾的下划线
        cleaned = cleaned.strip('_')
        return cleaned

    def _get_screenshots_dir(self, trace_alias='') -> str:
        """获取存储截图的目录"""
        # 使用日期和小时来组织目录结构
        now = datetime.now()
        date_str = now.strftime("%Y_%m_%d")
        hour_str = now.strftime("%H")
        screenshots_path = os.path.join(screenshots_dir(), f"{date_str}", f"{hour_str}", trace_alias)

        # 确保目录存在
        os.makedirs(screenshots_path, exist_ok=True)

        return screenshots_path

    def _reset_global_capture_failures(self):
        """任意窗口截图成功后，清零全局连续失败计数"""
        if self.global_consecutive_capture_failures > 0:
            self.global_consecutive_capture_failures = 0

    def _record_global_capture_failure(self, trace_id: str, err_msg: str):
        """
        记录一次全局连续截图失败，达到阈值则触发重启
        （跨 trace 聚合，提前发现重启时机）
        """
        try:
            if get_worker_manager().is_lifecycle_error(err_msg):
                logger.info(
                    f"[Capture] Worker 处于生命周期切换中，跳过全局失败计数 (trace {trace_id}) - {err_msg}"
                )
                return
        except Exception:
            pass

        self.global_consecutive_capture_failures += 1
        logger.warning(
            f"[Capture] 全局连续截图失败次数: {self.global_consecutive_capture_failures} (trace {trace_id}) - {err_msg}"
        )
        if self.global_consecutive_capture_failures >= 3:
            logger.warning("[Capture] 全局连续截图失败达到阈值，尝试重启 Worker")
            try:
                get_worker_manager().request_restart("连续截图超时/失败 (全局计数)")
            except Exception as restart_err:
                logger.error(f"[Capture] 请求重启 Worker 失败: {restart_err}")
            self.global_consecutive_capture_failures = 0

    def _capture_with_worker(self, region, trace_id: str) -> Image.Image:
        """使用 Worker 进程截图（避免主进程 mss 冻结风险），带快速重试"""
        start_time = time.time()
        result = None
        attempts = 1
        for _ in range(attempts):
            result = self._screen.screenshot_sync(region=region)
            if result and "image_base64" in result:
                break
            time.sleep(0.1)
        if not result or "image_base64" not in result:
            proxy_error = self._screen.get_last_worker_error()
            error_suffix = f", error={proxy_error}" if proxy_error else ""
            raise ValueError(f"[Capture] {trace_id} Worker 截图失败(总计尝试{attempts}次{error_suffix})")

        img_bytes = base64.b64decode(result["image_base64"])
        screenshot = Image.open(BytesIO(img_bytes))

        end_time = time.time()
        state = self.capture_states.get(trace_id)
        if state and state.debug and state.perf_logger:
            source_size = result.get("size") or screenshot.size
            state.perf_logger.info(f"TraceId: {trace_id}, 分辨率: {source_size}, Worker 截图耗时: {(end_time - start_time) * 1000:.2f}ms")
        return screenshot

    async def _save_debug_image(self, screenshot, window_title: str, is_should_send: bool = False,
                                original_filename: Optional[str] = None, trace_window_alias: Optional[str] = None) -> str:
        """将调试图片保存到按日期和小时组织的目录，使用文件名区分是否发送

        Args:
            screenshot: 要保存的图片
            window_title: 窗口标题
            is_should_send: 图片是否标记为发送（影响文件名）
            original_filename: 从本地读取时的原始文件名

        Returns:
            str: 保存的文件名
        """
        # 临时开关：设置为 True 以使用无损 PNG 格式保存调试图进行精确分析
        USE_PNG_FOR_DEBUG = True

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        # 清理文件名
        safe_title = self._clean_filename(window_title)

        # 获取按日期和小时组织的目录
        screenshots_path = self._get_screenshots_dir(trace_window_alias)

        extension = "png" if USE_PNG_FOR_DEBUG else "jpg"
        save_format = "PNG" if USE_PNG_FOR_DEBUG else "JPEG"

        # 如果有原始文件名，在新文件名中包含它，并去掉可能的文件扩展名
        if original_filename:
            # 移除文件扩展名
            base_name = os.path.splitext(original_filename)[0]
            # 根据是否应该发送添加标记
            if is_should_send:
                filename = f"{safe_title}_{base_name}_{timestamp}_send.{extension}"
            else:
                filename = f"{safe_title}_{base_name}_{timestamp}.{extension}"
        else:
            # 根据是否应该发送添加标记
            if is_should_send:
                filename = f"{safe_title}_{timestamp}_send.{extension}"
            else:
                filename = f"{safe_title}_{timestamp}.{extension}"

        filepath = os.path.join(screenshots_path, filename)

        # Convert RGBA to RGB before saving (JPEG requires RGB, PNG can keep RGBA but usually RGB is enough)
        if screenshot.mode == 'RGBA':
            screenshot = screenshot.convert('RGB')
        with open(filepath, 'wb') as f:
            screenshot.save(f, format=save_format)

        return filename

    async def _capture_window(self, window_title: str, trace_id: str):
        """窗口捕获主循环 - 支持实时捕获和本地图片处理"""
        state = self.capture_states[trace_id]
        last_capture_time = datetime.now()

        try:
            # 如果是本地模式，预先加载所有图片
            local_image_files = []
            current_image_index = 0
            current_filename = None

            if state.is_local and state.local_source:
                # 获取本地目录中的所有图片文件
                image_extensions = ['*.jpg', '*.jpeg', '*.png']

                for ext in image_extensions:
                    local_image_files.extend(glob.glob(os.path.join(state.local_source, ext)))

                # 按文件名排序
                local_image_files.sort()

                if not local_image_files:
                    logger.warning(f"[Capture] 本地目录 {state.local_source} 中没有找到图片文件")
                    state.is_capturing = False
                    return

                logger.info(f"[Capture] 在本地目录 {state.local_source} 中找到 {len(local_image_files)} 个图片文件")
                if state.debug and state.perf_logger:
                    state.perf_logger.info(f"发现本地图片 {len(local_image_files)} 个")

            while state.is_capturing:
                # 如果是本地模式且有local_source，且已处理完所有图片，则结束捕获
                if state.is_local and state.local_source and current_image_index >= len(local_image_files):
                    logger.info(f"[Capture] 完成处理所有本地图片")
                    state.is_capturing = False
                    break

                capture_start_time = time.time()
                # 获取截图 - 根据模式选择来源
                if state.is_local and state.local_source:
                    # 本地图片模式 - 从文件读取
                    img_path = local_image_files[current_image_index]
                    current_filename = os.path.basename(img_path)
                    logger.info(
                        f"[Capture] 正在处理本地图片 ({current_image_index + 1}/{len(local_image_files)}): {img_path}")

                    try:
                        screenshot = Image.open(img_path)
                        current_image_index += 1
                    except Exception as e:
                        logger.error(f"[Capture] 读取本地图片时出错: {str(e)}")
                        current_image_index += 1
                        continue
                else:
                    # 实时捕获模式 - 截取窗口
                    try:
                        logger.debug(f"[Capture] 开始捕获窗口 {trace_id} '{window_title}' ")
                        screenshot_start_time = time.time()

                        # 定义截图区域
                        if state.window_info:
                            region = (
                                state.window_info.box["left"],
                                state.window_info.box["top"],
                                state.window_info.size["width"],
                                state.window_info.size["height"]
                            )
                        else:
                            raise ValueError("窗口信息未设置")

                        # 使用 Worker 进程截图并记录时间（通过线程池执行，避免阻塞事件循环）
                        screenshot = await asyncio.to_thread(self._capture_with_worker, region, trace_id)

                        screenshot_end_time = time.time()
                        if state.debug and state.perf_logger:
                            state.perf_logger.info(
                                f"总截图耗时: {(screenshot_end_time - screenshot_start_time) * 1000:.2f}ms")

                        logger.debug(f"[Capture] 截图完成 '{window_title}'，尺寸: {screenshot.size}")
                        current_filename = None  # 实时捕获没有原始文件名
                        state.consecutive_capture_failures = 0
                        self._reset_global_capture_failures()
                    except Exception as capture_err:
                        err_msg = str(capture_err)
                        is_timeout_error = "timeout" in err_msg.lower()
                        is_capture_error = "截图失败" in err_msg or "screenshot" in err_msg.lower()
                        if is_timeout_error or is_capture_error:
                            state.consecutive_capture_failures += 1
                            logger.warning(f"[Capture] {trace_id} 连续截图失败次数: {state.consecutive_capture_failures} - {err_msg}")
                            self._record_global_capture_failure(trace_id, err_msg)
                            await asyncio.sleep(0.5)
                            continue
                        else:
                            # 非截图类错误，直接抛出由外层处理
                            raise

                # 转换为 RGB 模式
                if screenshot.mode == 'RGBA':
                    logger.debug(f"[Capture] 将图片从 RGBA 转换为 RGB 模式")
                    screenshot = screenshot.convert('RGB')

                # ====== 帧驱动任务（换桌）======
                suppress_gto = False
                if state.active_frame_task:
                    try:
                        suppress_gto = await state.active_frame_task.process_frame(screenshot)
                        if state.active_frame_task.state == "FAILED":
                            logger.info(f"[{trace_id}] 帧驱动任务({state.active_frame_task.__class__.__name__})失败，立即清除任务状态以允许重试")
                            state.active_frame_task = None
                        elif state.active_frame_task.state == "FINISHED":
                            # 只有成功完成后，才增加1分钟冷却
                            finish_time = getattr(state.active_frame_task, "finish_time", None)
                            if finish_time:
                                elapsed = time.time() - finish_time
                                if elapsed > 60:
                                    logger.info(f"[{trace_id}] 帧驱动任务({state.active_frame_task.__class__.__name__})成功后冷却结束，清除任务状态")
                                    state.active_frame_task = None
                            else:
                                state.active_frame_task = None
                    except Exception as e:
                        logger.error(f"[{trace_id}] 执行帧驱动任务出错: {e}")
                        state.active_frame_task = None

                if suppress_gto:
                    # 任务占用这帧（正在点菜单等），跳过比较和识别
                    if state.debug:
                        await self._save_debug_image(screenshot, window_title, is_should_send=False,
                                                     original_filename=current_filename or "", trace_window_alias=state.trace_window_alias or "")
                    await asyncio.sleep(self.capture_interval_ms / 1000)
                    continue
                # ============================

                # 检查变化
                should_send = False
                comparison_start_time = time.time()

                # 使用直接比较方法检查图片变化
                if state.last_image is not None and not state.game.image_need_resend:
                    logger.debug(f"[Capture] 开始比较图片内容")
                    compare_start_time = time.time()

                    try:
                        # 图像比较是同步耗时操作，通过线程池执行，避免阻塞事件循环
                        comparison_result = await asyncio.to_thread(
                            self._recognizer.compare, state.last_image, screenshot, trace_id
                        )
                        compare_end_time = time.time()

                        # 处理比较结果
                        if isinstance(comparison_result, tuple):
                            is_different, comparison_details = comparison_result
                            should_send = is_different
                            # 弹窗和按钮：点击对应按钮，这帧不交给识别处理
                            if comparison_details and await handle_region_events(
                                    comparison_details, state,
                                    lambda names, label: self._tap(state, names, label),
                                    lambda: self._recognizer.negotiation_buttons(screenshot),
                                    (lambda: self._start_table_switch(state)) if self.table_switch_enabled else None):
                                should_send = False
                        else:
                            should_send = comparison_result
                            if state.debug and state.perf_logger:
                                state.perf_logger.info(f"图像比较耗时: {(compare_end_time - compare_start_time) * 1000:.2f}ms")

                    except Exception as e:
                        logger.error(f"[Capture] 图像比较过程中出错: {str(e)}")
                        should_send = False  # 比较出错时不发送，但继续保存调试图片
                        comparison_result = None  # 设置comparison_result为None
                        if state.debug and state.perf_logger:
                            state.perf_logger.error(f"图像比较出错: {str(e)}")

                else:
                    logger.info(f"[Capture] 首次捕获，跳过内容比较")
                    should_send = True  # 首次捕获总是发送
                    comparison_result = None  # 设置comparison_result为None
                    if state.game.image_need_resend:
                        logger.warning(f"[Capture] 发现game需要新的截图内容")
                        state.game.image_need_resend = False

                comparison_end_time = time.time()
                if state.debug and state.perf_logger:
                    state.perf_logger.info(
                        f"总图像比较流程耗时: {(comparison_end_time - comparison_start_time) * 1000:.2f}ms")

                # 无论是否发送，都保存调试图片和更新last_image
                # 保存所有调试图片到单一目录，使用文件名区分是否发送
                if state.debug:
                    save_start_time = time.time()
                    filename = await self._save_debug_image(screenshot, window_title, is_should_send=should_send,
                                                            original_filename=current_filename or "", trace_window_alias=state.trace_window_alias or "")
                    save_end_time = time.time()
                    if state.perf_logger:
                        state.perf_logger.info(f"保存图片耗时: {(save_end_time - save_start_time) * 1000:.2f}ms")
                        state.perf_logger.info(f"保存图片: {filename}")
                    logger.info(f"[Capture] 保存调试图片: {filename}")

                # 优化last_image更新策略，确保多窗口情况下的正确比较
                if should_send:
                    # 只有在真正发送时才更新last_image
                    state.last_image = screenshot
                    logger.debug(f"[Capture] 检测到差异并将发送，更新比较基准图片")
                elif state.last_image is None:
                    # 如果是首次捕获但没有差异，也要设置基准图片
                    state.last_image = screenshot
                    logger.debug(f"[Capture] 首次捕获，设置比较基准图片")
                else:
                    logger.debug(f"[Capture] 未检测到差异，保持原有比较基准")

                # 更新统计信息
                state.update_comparison_stats(should_send, comparison_result)

                last_capture_time = datetime.now()
                state.last_capture_time = last_capture_time

                # 处理图片（如果需要发送）
                if should_send:
                    logger.debug(f"[{trace_id}] 准备处理窗口 '{window_title}' 的截图")
                    encoding_start_time = time.time()

                    # 在检测到变化时立即生成时序信息
                    detection_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]  # 精确到毫秒

                    try:
                        # 整图模式: 对整个图片进行编码
                        # 根据 use_lossless_for_process 开关决定编码格式
                        use_lossless = self.use_lossless_for_process
                        encode_format = "PNG" if use_lossless else "JPEG"
                        logger.debug(f"[{trace_id}] 使用整图模式处理窗口 '{window_title}' 的截图, 编码格式: {encode_format}")
                        buffered = io.BytesIO()
                        screenshot.save(buffered, format=encode_format)
                        file_binary = buffered.getvalue()

                        encoding_end_time = time.time()
                        if state.debug and state.perf_logger:
                            state.perf_logger.info(
                                f"图像编码耗时: {(encoding_end_time - encoding_start_time) * 1000:.2f}ms")

                        # 生成文件名
                        file_base_name = f"{detection_timestamp}-{state.trace_window_alias or trace_id[-6:]}"

                        # 直接调用本地处理
                        try:
                            await self._process_image_locally(
                                state=state,
                                file_binary=file_binary,
                                file_base_name=file_base_name,
                                detection_timestamp=detection_timestamp
                            )

                            if state.debug and state.perf_logger:
                                state.perf_logger.info(f"本地图片处理完成，检测时间:{detection_timestamp}")

                        except Exception as e:
                            logger.error(f"[Capture] 本地图片处理失败: {str(e)}")
                    except Exception as e:
                        logger.error(f"[Capture] 处理图片发送时出错: {str(e)}")
                        if state.debug and state.perf_logger:
                            state.perf_logger.error(f"图片发送处理出错: {str(e)}")
                else:
                    logger.debug(f"[Capture] 窗口 '{window_title}' 无变化，跳过发送")

                capture_end_time = time.time()
                if state.debug and state.perf_logger:
                    state.perf_logger.info(f"总捕获流程耗时: {(capture_end_time - capture_start_time) * 1000:.2f}ms")
                    state.perf_logger.info("-" * 80)

                # 固定捕获间隔
                await asyncio.sleep(self.capture_interval_ms / 1000)

        except Exception as e:
            logger.error(f"[Capture] 窗口捕获过程中出错: {str(e)}")
            if state.debug and state.perf_logger:
                state.perf_logger.error(f"捕获过程出错: {str(e)}")
            state.is_capturing = False
        finally:
            # 清理性能日志处理器
            if state.debug:
                state.cleanup_perf_logging()

            # 清理追踪日志处理器（无条件）
            state.cleanup_trace_logging()

    async def _process_image_locally(self, state: CaptureState, file_binary: bytes,
                                     file_base_name: str, detection_timestamp: str):
        """
        本地处理图片 - 交给识别处理（识别、牌局状态、决策）。
        """
        trace_id = state.trace_id
        process_start_time = time.time()

        # 使用特定于该 trace_id 的追踪日志记录器
        trace_logger = state.trace_logger if state and state.trace_logger else logger

        ctx_token = TraceLogger.current_trace_id.set(trace_id)

        try:
            file_ext = 'png' if self.use_lossless_for_process else 'jpeg'
            result_json = self._recognizer.process(
                game=state.game,
                file_binary=file_binary,
                file_base_name=file_base_name,
                user_name=state.game.state.create_by or 'console',
                file_ext=file_ext,
                trace_alias=state.trace_window_alias,
            )

            process_duration = (time.time() - process_start_time) * 1000
            trace_logger.info(f"[{trace_id}] 本地图片处理完成: {process_duration:.1f}ms")

            if result_json.get('game_id'):
                trace_logger.debug(
                    f"[{trace_id}] game_id={result_json.get('game_id')} "
                    f"street={result_json.get('current_round_flag')} "
                    f"(duplicate={result_json.get('duplicate', False)})"
                )

            self._request_decision(state, result_json)

        except Exception as e:
            trace_logger.error(f"[{trace_id}] 本地图片处理出错: {str(e)}")
            import traceback
            trace_logger.error(f"[{trace_id}] 错误详情:\n{traceback.format_exc()}")
        finally:
            TraceLogger.current_trace_id.reset(ctx_token)

    # ---------- 决策 ----------

    def _request_decision(self, state: CaptureState, result_json: Dict) -> None:
        """hero 回合时在后台线程请求决策，不阻塞截图循环。同一个决策点只请求一次。"""
        if self._decision_provider is None or result_json.get('duplicate'):
            return
        ctx = context_from_result(result_json, trace_id=state.trace_id)
        state.current_decision_key = ctx.decision_key if ctx else None
        summary = frame_summary(result_json, ctx.to_call_bb if ctx else None)
        if summary and summary != state.last_live_summary:
            state.last_live_summary = summary
            live_logger.info(f"[{state.trace_window_alias or state.trace_id}] {summary}")
        if ctx is None or ctx.decision_key == state.last_decision_key:
            return
        state.last_decision_key = ctx.decision_key
        raise_available = bool((result_json.get('result') or {}).get('is_raise_button_available', True))

        async def run() -> None:
            started = time.monotonic()
            decision = await asyncio.to_thread(self._decision_provider.decide, ctx)
            live_logger.info(f"[{state.trace_window_alias or ctx.trace_id}] " + decision_line(
                ctx.street, decision.action, decision.amount_bb, decision.allin, decision.source,
                decision.fallback_reason, decision.detail, time.monotonic() - started))
            self._emit(DecisionMade(
                trace_id=ctx.trace_id, game_id=ctx.game_id, street=ctx.street,
                hero_position=ctx.hero_position, hole_cards=ctx.hole_cards, board=ctx.board,
                action=decision.action, amount_bb=decision.amount_bb, allin=decision.allin,
                source=decision.source, fallback_reason=decision.fallback_reason,
                detail=decision.detail, at=time.time(),
            ))
            await self._execute_decision(state, ctx, decision, raise_available)

        state.decision_task = asyncio.create_task(run())

    async def _execute_decision(self, state: CaptureState, ctx: DecisionContext, decision: Decision,
                                raise_available: bool) -> None:
        """AUTO 模式：按决策点击云手机。牌局已经变化时不点击。"""
        if self._executor is None or not state.is_auto_service:
            return

        started = time.monotonic()

        def report(kind: str, amount_text: str, ok: bool, detail: str) -> None:
            log = logger.info if ok else logger.warning
            log(f"[{ctx.trace_id}] 点击 {ctx.game_id} {ctx.street} {kind} {amount_text} → {detail}")
            live_logger.info(f"[{state.trace_window_alias or ctx.trace_id}] "
                             + click_line(kind, amount_text, ok, detail, time.monotonic() - started))
            self._emit(ActionExecuted(trace_id=ctx.trace_id, game_id=ctx.game_id, street=ctx.street, kind=kind,
                                      amount_text=amount_text, ok=ok, detail=detail, at=time.time()))

        if not state.pad_code:
            report("", "", False, "没有 padCode，不点击")
            return
        if state.current_decision_key != ctx.decision_key:
            report("", "", False, f"牌局已变化（{state.current_decision_key}），不点击")
            return
        try:
            plan = plan_click(decision, ctx, raise_available)
        except ValueError as e:
            report("", "", False, str(e))
            return
        result = await asyncio.to_thread(self._executor.execute, state.pad_code, plan)
        report(plan.kind, plan.amount_text, result.ok, result.detail)

    async def _tap(self, state: CaptureState, names: List[str], label: str) -> bool:
        """点击牌桌弹窗和按钮（不看 AUTO / SUGGEST 模式）。成功后等 3 秒，让画面刷新。"""
        alias = state.trace_window_alias or state.trace_id
        if self._executor is None:
            logger.info(f"[{state.trace_id}] {label}：点击未开启，不点击")
            return False
        if not state.pad_code:
            logger.error(f"[{state.trace_id}] {label}：没有 padCode，不点击")
            return False
        started = time.monotonic()
        result = await asyncio.to_thread(self._executor.tap, state.pad_code, names)
        log = logger.info if result.ok else logger.warning
        log(f"[{state.trace_id}] 点击 {label} → {result.detail}")
        live_logger.info(f"[{alias}] 点击 {label} → {'成功' if result.ok else '失败'} "
                         f"{time.monotonic() - started:.1f}s：{result.detail}")
        if result.ok:
            await asyncio.sleep(TAP_SETTLE_S)
        return result.ok

    async def _start_table_switch(self, state: CaptureState) -> None:
        """盲抓弹窗：先取消盲抓勾选，再挂上换桌任务。已经在换桌时不重复挂。"""
        if isinstance(state.active_frame_task, TableSwitchTask):
            logger.debug(f"[{state.trace_id}] 已经在换桌流程中，忽略停留屏幕的盲抓弹窗。")
            return
        if self._executor is None or not state.pad_code:
            logger.info(f"[{state.trace_id}] 盲抓弹窗：点击未开启或没有 padCode，不换桌")
            return
        client = self._executor.client
        try:
            await asyncio.to_thread(client.simulate_click, [state.pad_code], 657, 1001, 720, 1280, True)
            logger.info(f"[{state.trace_id}] 已点击取消盲抓选择 (657, 1001)")
        except Exception as e:
            logger.error(f"[{state.trace_id}] 取消盲抓选择点击失败: {e}")
        state.active_frame_task = self._table_switch_factory(state.trace_id, state.pad_code, client)
        live_logger.info(f"[{state.trace_window_alias or state.trace_id}] 盲抓弹窗：开始换桌")
        logger.info(f"[{state.trace_id}] 切换牌桌任务已挂载到当前帧")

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
