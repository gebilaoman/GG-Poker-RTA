"""
GG 工具模块：图像区域遮挡检测。
"""

import cv2
import numpy as np

from recognition.util.logger import setup_logger

logger = setup_logger(__name__)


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
