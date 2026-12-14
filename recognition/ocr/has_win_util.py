# Removed unused imports that might not exist in console
# from util.global_var_manager import get_global_var_manager
# from util.position_util import get_player_position_by_L


def is_similar_to_win(text: str) -> bool:
    """检查文本是否与'win'相似
    
    Args:
        text: 待检查的文本
        
    Returns:
        bool: 是否与'win'相似
    """
    # 检查空字符串
    if not text:
        return False

    # 转换为小写进行比较
    text = text.lower().strip()

    # 完全匹配
    if text == 'win':
        return True

    # 常见的OCR误识别情况
    similar_patterns = [
        'wm',
        'wmn',
        'wn',
        'min',
        'vin',
        'vvin',
        'wln',
        'wiw',
        'wim',
        'vvln',
        'vvm'
    ]

    return any(pattern == text for pattern in similar_patterns)


def identify_winner_from_image(ocr, image, threshold=0.4) -> tuple[bool, str, float]:
    """从单张图片中识别是否获胜
    
    Args:
        ocr: OCR实例
        image: cv2读取的图片数组
        threshold: 判定阈值
        
    Returns:
        tuple: (是否获胜, 识别文本, 置信度分数)
    """
    if image is None:
        return False, "", 0.0

    # 使用OCR识别图片内容
    ocr_result = ocr.ocr_for_single_line(image)

    # Extract text and score
    text = ""
    score = 0.0
    
    if isinstance(ocr_result, dict):
        text = ocr_result.get('text', '')
        score = ocr_result.get('score', 0.0)
    elif isinstance(ocr_result, (list, tuple)) and len(ocr_result) >= 2:
        text = ocr_result[0]
        score = ocr_result[1]
    
    is_win = False
    if score > threshold:
        is_win = is_similar_to_win(text)
        
    return is_win, text, score
