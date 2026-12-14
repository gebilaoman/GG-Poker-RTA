import time

import cv2
import numpy as np
from recognition.util.global_var_manager import get_global_var_manager


def is_call_text(text: str) -> bool:
    """检查文本是否为跟注相关文字
    
    Args:
        text: 待检查的文本
        
    Returns:
        bool: 是否为跟注相关文字
    """
    if not text:
        return False

    text_lower = text.lower().strip()
    return (
        any(pattern in text_lower for pattern in ['call', 'check'])
        or any(pattern in text for pattern in ['跟注', '看牌'])
    )


def is_raise_text(text: str) -> bool:
    """检查文本是否为加注相关文字
    
    Args:
        text: 待检查的文本
        
    Returns:
        bool: 是否为加注相关文字
    """
    if not text:
        return False

    text_lower = text.lower().strip()
    return (
        any(pattern in text_lower for pattern in ['raise', 'bet'])
        or any(pattern in text for pattern in ['加注', '下注'])
    )


def extract_bet_amount(text: str) -> float:
    """从文本中提取下注金额
    
    Args:
        text: 包含金额的文本
        
    Returns:
        float: 提取的金额，如果提取失败返回0
    """
    try:
        # 移除所有非数字字符，保留小数点
        amount_str = ''.join(c for c in text if c.isdigit() or c == '.')
        if amount_str:
            return float(amount_str)
    except:
        pass
    return 0


def is_fold_text(text: str, confidence: float = 0) -> bool:
    """检查文本是否为弃牌相关文字
    
    Args:
        text: 待检查的文本
        confidence: OCR识别的置信度，默认为0
        
    Returns:
        bool: 是否为弃牌相关文字
    """
    if not text or confidence < 0.8:  # 排除低置信度的识别结果
        return False

    text = text.strip()
    print(f"【DEBUG】text: {text}")

    # 排除单独的"牌"字
    if text == '牌':
        return False

    text_lower = text.lower()
    return (
        any(pattern in text_lower for pattern in ['fold', 'check'])
        or any(pattern in text for pattern in ['弃牌', '放弃', '让牌', '奔牌'])
    )


def calculate_white_ratio(image) -> float:
    """计算图像中白色区域的占比
    
    Args:
        image: 输入图像
        
    Returns:
        float: 白色区域占比（0-1之间的值）
    """
    # 转换为灰度图
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image

    # 二值化，阈值设为170
    _, binary = cv2.threshold(gray, 170, 255, cv2.THRESH_BINARY)

    # 计算白色像素占比
    white_pixels = np.sum(binary == 255)
    total_pixels = binary.shape[0] * binary.shape[1]

    return white_pixels / total_pixels


def extract_region(img, regions_list, target_name):
    height, width = img.shape[:2]
    for region in regions_list:
        if target_name in region:
            x, y, w, h = region[target_name]
            x_pixel = int(x * width)
            y_pixel = int(y * height)
            w_pixel = int(w * width)
            h_pixel = int(h * height)
            return img[y_pixel:y_pixel + h_pixel, x_pixel:x_pixel + w_pixel]
    return None


def match_bet_area_img(img: np.ndarray, regions_bet_area: list, hero_has_bet: bool) -> dict:
    """识别下注按钮状态和金额
    
    Args:
        img: 完整的游戏截图
        regions_bet_area: 下注区域的配置列表
        hero_has_bet: hero 是否已经下注
        
    Returns:
        dict: 下注按钮的状态和金额信息
    """
    start_time = time.time()
    results = {
        'can_fold': False,
        'can_check_or_call': False,
        'can_raise': False,
        'raise_min_bet': 0,
        'check_or_call_bet': 0
    }
    if not hero_has_bet:
        end_time = time.time()
        print(f"\033[32m【耗时】无需识别，match_bet_area_img 耗时0：{(end_time - start_time) * 1000:.3f} 毫秒\033[0m")
        return results

    # 获取全局OCR实例
    global_var_manager = get_global_var_manager()
    ocr = global_var_manager.get_cn_ocr()

    # 检查fold按钮
    source_img = extract_region(img, regions_bet_area, 'bet-fold-name')
    if source_img is None:
        end_time = time.time()
        print(f"\033[32m【耗时】match_bet_area_img 耗时1：{(end_time - start_time) * 1000:.3f} 毫秒\033[0m")
        return results

    white_ratio = calculate_white_ratio(source_img)
    if bool(white_ratio < 0.2):  # 如果fold按钮不存在，直接返回
        end_time = time.time()
        print(f"\033[32m【耗时】match_bet_area_img 耗时1：{(end_time - start_time) * 1000:.3f} 毫秒\033[0m")
        return results
    results['can_fold'] = True

    # 检查check按钮（让牌）
    source_img = extract_region(img, regions_bet_area, 'bet-check-name')
    if source_img is not None:
        white_ratio = calculate_white_ratio(source_img)
        results['can_check'] = bool(white_ratio >= 0.25)
        results['can_check_or_call'] = bool(white_ratio >= 0.25)

    # 如果check不存在，检查call按钮和金额
    if not results['can_check_or_call']:
        source_img = extract_region(img, regions_bet_area, 'bet-call-name')
        if source_img is not None:
            white_ratio = calculate_white_ratio(source_img)
            results['can_call'] = bool(white_ratio >= 0.25)
            results['can_check_or_call'] = bool(white_ratio >= 0.25)
            if results['can_check_or_call']:
                chips_img = extract_region(img, regions_bet_area, 'bet-call-chips')
                if chips_img is not None:
                    ocr_result = ocr.ocr_for_single_line(chips_img)
                    text = ocr_result.get('text', '') if isinstance(ocr_result, dict) else (ocr_result[0] if ocr_result else "")
                    results['check_or_call_bet'] = extract_bet_amount(text)

    if not results['can_check_or_call']:  # 如果check和call都不存在，直接返回
        end_time = time.time()
        print(f"\033[32m【耗时】match_bet_area_img 耗时2：{(end_time - start_time) * 1000:.3f} 毫秒\033[0m")
        return results

    # 检查raise按钮和金额
    source_img = extract_region(img, regions_bet_area, 'bet-raise-name')
    if source_img is not None:
        white_ratio = calculate_white_ratio(source_img)
        results['can_raise'] = bool(white_ratio >= 0.2)

    # 只有当raise按钮存在时才识别金额
    if results['can_raise']:
        chips_img = extract_region(img, regions_bet_area, 'bet-raise-chips')
        if chips_img is not None:
            ocr_result = ocr.ocr_for_single_line(chips_img)
            text = ocr_result.get('text', '') if isinstance(ocr_result, dict) else (ocr_result[0] if ocr_result else "")
            results['raise_min_bet'] = extract_bet_amount(text)

    end_time = time.time()
    print(f"\033[32m【耗时】match_bet_area_img 耗时3：{(end_time - start_time) * 1000:.3f} 毫秒\033[0m")
    return results
