"""
GG 工具模块 - 通过 Worker 进程隔离 pywinctl 调用

此模块的所有 pywinctl 调用都在 Worker 进程执行，
避免主进程因 macOS 图形 API 阻塞而 freeze。
"""

import time
import cv2
import numpy as np
import pyautogui

from recognition.util.dateUtil import get_current_time
from recognition.util.logger import setup_logger
# 导入屏幕操作代理 - 用于隔离可能导致 freeze 的 pywinctl 调用
from capture.screen_worker_proxy import screen_proxy

logger = setup_logger(__name__)


def close_window_by_partial_title(partial_title):
    """
    关闭包含指定标题的窗口 (同步版本)
    
    通过 Worker 进程执行 pywinctl 调用，避免主进程 freeze
    """
    # 通过 Worker 进程检查权限
    screen_proxy.check_permissions_sync(True)
    try:
        # 通过 Worker 进程获取所有活动窗口
        windows = screen_proxy.get_windows_with_title_sync(partial_title)

        # 遍历窗口并查找标题中包含指定关键字的窗口
        print(f'正在查找包含 "{partial_title}" 的窗口...，找到 {len(windows)} 个窗口。')
        if windows:
            for win in windows:
                # 通过 Worker 进程提升窗口
                screen_proxy.raise_window_sync(win.title)
                # 关闭窗口（pyautogui 键盘操作是安全的）
                pyautogui.hotkey('command', 'w')
                time.sleep(0.1)
                print(f'窗口包含 "{partial_title}" 的窗口已关闭。')
        print(f'找不到包含 "{partial_title}" 的窗口。')
        return True
    except Exception as e:
        print(f'关闭窗口时出错：{e}')
        return False


async def close_window_by_partial_title_async(partial_title):
    """
    关闭包含指定标题的窗口 (异步版本)
    
    通过 Worker 进程执行 pywinctl 调用，避免主进程 freeze
    """
    import asyncio
    # 通过 Worker 进程检查权限
    await screen_proxy.check_permissions(True)
    try:
        # 通过 Worker 进程获取所有活动窗口
        windows = await screen_proxy.get_windows_with_title(partial_title)

        # 遍历窗口并查找标题中包含指定关键字的窗口
        print(f'正在查找包含 "{partial_title}" 的窗口...，找到 {len(windows)} 个窗口。')
        if windows:
            for win in windows:
                # 通过 Worker 进程提升窗口
                await screen_proxy.raise_window(win.title)
                # 关闭窗口（pyautogui 键盘操作是安全的）
                pyautogui.hotkey('command', 'w')
                await asyncio.sleep(0.1)
                print(f'窗口包含 "{partial_title}" 的窗口已关闭。')
        print(f'找不到包含 "{partial_title}" 的窗口。')
        return True
    except Exception as e:
        print(f'关闭窗口时出错：{e}')
        return False


def reactivate_gg_window():
    title = 'GVvmos'
    # 先关闭现在所有的德扑窗口
    is_win_close = close_window_by_partial_title(title)
    if not is_win_close:
        print(f"[{get_current_time()}] 窗口未关闭")
        return

    # 聚焦GG扑克窗口，进行新窗口打开
    gg_window_info = screen_proxy.get_window_info_sync('GG扑克')
    print(f"[{get_current_time()}]GG扑克 window_info: {gg_window_info}")
    if gg_window_info in ({}, None, ''):
        return
    else:
        x, y = gg_window_info.get('position')
        width, height = gg_window_info.get('size')
        pyautogui.moveTo(x + width / 2, y + 15)
        pyautogui.click()
        time.sleep(0.1)
        pyautogui.moveTo(x + width * 0.8, y + height * 0.4)
        pyautogui.click()
        time.sleep(0.1)
        pyautogui.moveTo(x + width * 0.8, y + height * 0.86)
        pyautogui.click()

    # 找到德扑窗口，进行重定位置操作
    window_info = screen_proxy.get_window_info_sync('GVvmos')
    print(f"[{get_current_time()}]德扑 window_info: {window_info}")
    if window_info in ({}, None, ''):
        return
    else:
        position = window_info.get('position')
        width, height = window_info.get('size')
        if width > 0 and height > 0:
            x, y = position
            pyautogui.moveTo(x + width / 2, y + height / 2)
            pyautogui.click()
            print("We found it at X:" + str(x + width / 2) + " Y:" + str(y + height / 2))
            pyautogui.hotkey('command', 'ctrl', '1')
    return window_info


def detect_border_obstruction(img: np.ndarray, max_score_threshold: float = 30.0, avg_score_threshold: float = 16.0, cover_color: str = "", cover_threshold: float = 0.20, ocr=None) -> bool:
    """
    使用边界检测算法判断图像是否有遮挡
    
    Args:
        img: 输入图像数组（BGR格式）
        max_score_threshold: 最大遮挡分数阈值，超过该值视为遮挡
        avg_score_threshold: 平均遮挡分数阈值，超过该值视为遮挡
        cover_color: 检测颜色类型，空=不检测，"red"=检测红色区域占比
        cover_threshold: 颜色占比阈值，超过该值视为有遮挡
        ocr: 可选的OCR实例，用于检测"全押"文字以排除误报
        
    Returns:
        bool: 如果图像干净（无遮挡）返回True，否则返回False
    """
    # 确保图像是BGR格式
    if len(img.shape) != 3:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    
    # 获取图像尺寸
    height, width = img.shape[:2]
    
    # 转换为灰度图用于强度分析
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # 步骤1: 提取边界区域
    # 定义边界宽度为图像尺寸的一个百分比（自适应）
    border_width = max(3, min(height, width) // 20)
    
    # 提取四个边界区域
    top_border = gray[:border_width, :]
    bottom_border = gray[-border_width:, :]
    left_border = gray[:, :border_width]
    right_border = gray[:, -border_width:]
    
    borders = [top_border, bottom_border, left_border, right_border]
    border_names = ["Top", "Bottom", "Left", "Right"]
    
    # 步骤2: 计算每个区域的边界指标
    metrics = {}
    border_metrics = []
    
    for i, border in enumerate(borders):
        border_name = border_names[i]
        
        # 指标1: 颜色方差（高方差表示可能有遮挡）
        intensity_std = np.std(border)
        
        # 指标2: 边缘检测以查找不规则图案
        border_edges = cv2.Canny(border, 30, 100)
        edge_density = np.sum(border_edges > 0) / border_edges.size
        
        # 指标3: 在边界中检测直线（直线表示干净的边界）
        lines = cv2.HoughLinesP(border_edges, 1, np.pi/180, 
                              threshold=max(5, border_width//2), 
                              minLineLength=max(5, border_width//2), 
                              maxLineGap=border_width//2)
        
        line_count = 0 if lines is None else len(lines)
        
        # 指标4: 检查强度急剧变化
        # 首先，计算水平和垂直方向的梯度
        if border.shape[0] > 1 and border.shape[1] > 1:  # 确保边界有足够的像素
            grad_x = cv2.Sobel(border, cv2.CV_64F, 1, 0, ksize=3)
            grad_y = cv2.Sobel(border, cv2.CV_64F, 0, 1, ksize=3)
            gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)
            gradient_mean = np.mean(gradient_magnitude)
        else:
            gradient_mean = 0
        
        # 指标5: 直方图均匀性
        hist = cv2.calcHist([border], [0], None, [32], [0, 256])
        hist_normalized = hist / np.sum(hist)
        hist_entropy = -np.sum(hist_normalized * np.log2(hist_normalized + 1e-10))
        
        # 收集该边界的指标
        border_info = {
            "intensity_std": intensity_std,
            "edge_density": edge_density,
            "line_count": line_count,
            "gradient_mean": gradient_mean,
            "hist_entropy": hist_entropy
        }
        
        metrics[border_name] = border_info
        border_metrics.append(border_info)
    
    # 步骤3: 分析指标以检测遮挡
    # 根据加权指标计算遮挡分数
    weights = {
        "intensity_std": 0.25,    # 较高的标准差表示非均匀边界
        "edge_density": 0.25,     # 更多的边缘表示更多的视觉噪声/遮挡
        "line_count": -0.1,       # 更多的直线表示干净的边界（因此为负）
        "gradient_mean": 0.2,     # 更锐利的过渡表示遮挡
        "hist_entropy": 0.2       # 更高的熵表示更混乱的边界模式
    }
    
    # 计算每个边界的分数
    obstruction_scores = []
    for border_metric in border_metrics:
        # print(border_metric)
        score = sum(border_metric[key] * weights[key] for key in weights)
        obstruction_scores.append(score)
    
    # 找出最大分数（最差边界）和平均分数
    max_score = max(obstruction_scores)
    avg_score = sum(obstruction_scores) / len(obstruction_scores)
    
    # print(max_score, max_score_threshold)
    # print(avg_score, avg_score_threshold)
    # 根据阈值确定是否有遮挡
    is_obstructed = max_score > max_score_threshold and avg_score > avg_score_threshold
    
    color_obstructed = False
    color_ratio = 0.0
    
    if cover_color == "red" and cover_threshold > 0:
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        lower_red1 = np.array([0, 70, 50])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([160, 70, 50])
        upper_red2 = np.array([180, 255, 255])
        mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        red_mask = mask1 | mask2
        color_ratio = np.sum(red_mask > 0) / red_mask.size
        color_obstructed = color_ratio > cover_threshold
        
        if color_obstructed:
            if ocr is not None:
                from recognition.gg.holem.community_cards_util import get_result_from_cnocr
                try:
                    ocr_result = get_result_from_cnocr(ocr, img)
                    if ocr_result and ocr_result.get('text'):
                        text = ocr_result['text']
                        text_compact = text.lower().replace(" ", "")
                        if (
                            any(kw in text for kw in ['全押', '全', '押'])
                            or 'allin' in text_compact
                            or 'sittingout' in text_compact
                        ):
                            is_obstructed = False
                            logger.debug(f"OCR检测到'全押'文字，颜色遮挡被排除")
                        else:
                            is_obstructed = True
                            logger.debug(f"OCR未检测到'全押'文字，红色区域判定为遮挡")
                    else:
                        is_obstructed = True
                except Exception as e:
                    logger.warning(f"OCR检测失败: {e}, 保守判定为遮挡")
                    is_obstructed = True
            else:
                is_obstructed = True
    
    log_msg = f"边界检测: 最大遮挡分数={max_score:.2f}, 平均遮挡分数={avg_score:.2f}"
    if cover_color == "red":
        log_msg += f", 红色占比={color_ratio*100:.2f}%"
    log_msg += f", 遮挡状态={'有遮挡' if is_obstructed else '无遮挡'}, 阈值=[{max_score_threshold}, {avg_score_threshold}]"
    if cover_color == "red":
        log_msg += f", 红色阈值={cover_threshold*100:.0f}%"
    logger.debug(log_msg)
    
    # 返回是否干净（无遮挡）
    return not is_obstructed
