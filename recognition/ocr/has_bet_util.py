import os
import time

import numpy as np
import cv2
from recognition.util.global_var_manager import get_global_var_manager



def check_binary_image(img1, img2):
    """检查两个图像是否都只包含两种颜色值，并计算匹配率"""
    # 先对两个图像进行二值化处理
    _, img1_binary = cv2.threshold(img1, 127, 255, cv2.THRESH_BINARY)
    _, img2_binary = cv2.threshold(img2, 127, 255, cv2.THRESH_BINARY)

    # 获取二值化后的唯一值
    unique_values1 = np.unique(img1_binary)
    unique_values2 = np.unique(img2_binary)

    is_binary1 = len(unique_values1) <= 2  # 修改为小于等于2，因为有时可能只有一种颜色
    is_binary2 = len(unique_values2) <= 2

    if is_binary1 and is_binary2:
        if img1_binary.shape != img2_binary.shape:
            min_height = min(img1_binary.shape[0], img2_binary.shape[0])
            min_width = min(img1_binary.shape[1], img2_binary.shape[1])
            img1_binary = cv2.resize(img1_binary, (min_width, min_height))
            img2_binary = cv2.resize(img2_binary, (min_width, min_height))

        match_ratio = np.mean(img1_binary == img2_binary)
        return True, match_ratio
    return False, 0.0


def check_white_ratio(img, white_threshold=127, white_ratio_threshold=0.4):
    """检查图像是否为二值图像，且白色区域大于指定比例
    
    Args:
        img: 输入的灰度图像
        white_threshold: 二值化阈值，默认127
        white_ratio_threshold: 白色区域占比的阈值，默认0.4（即白色区域需要大于40%）
    
    Returns:
        tuple: (is_valid, white_ratio, is_255_first)
            - is_valid: 布尔值，表示是否满足条件
            - white_ratio: float，白色区域的占比
            - is_255_first: 布尔值，表示二值化图像是否以255开头
    """
    # 二值化处理
    _, img_binary = cv2.threshold(img, white_threshold, 255, cv2.THRESH_BINARY)

    # 获取唯一值
    unique_values = np.unique(img_binary)

    # 检查是否只包含两种颜色（0和255）
    # if len(unique_values) != 2:
    #     return False, 0.0

    # 计算白色区域（255）的占比
    white_ratio = np.mean(img_binary == 255)

    # 检查白色区域是否大于阈值
    is_valid = white_ratio >= white_ratio_threshold

    # 检查第一个像素是否为255
    is_255_first = bool(img_binary[0, 0] == 255)

    ## 如果is_valid = True and is_255_first = False 如果前5个为0，第6个为255，则认为是255开头
    # if is_valid and not is_255_first:
    #     is_255_first = bool(img_binary[0, 6] == 255)
        # is_255_first = bool(np.mean(img_binary[0, :5]) == 0 and img_binary[0, 5] == 255)


    return is_valid, white_ratio, is_255_first


def match_has_bet_img(has_bet_file_path_list, output_dir: str, target_dir: str, threshold: float = 0.95):
    """识别玩家是否正在下注
    
    Args:
        has_bet_file_path_list: 待识别的图片路径列表
        output_dir: 输出目录
        target_dir: 模板图片所在目录
        threshold: 相似度阈值
        
    Returns:
        dict: 各位置是否正在下注的结果，例如：
        {
            'player-top-left': True,
            'player-top-center': False,
            ...
        }
    """
    results = {}

    # 获取全局变量中的模板图像
    global_var_manager = get_global_var_manager()
    template_images = global_var_manager.get_value('has_bet_templates')

    if not template_images and os.path.exists(target_dir):
        # 如果全局变量中没有模板，尝试直接从目录加载
        template_images = []
        for template_file in os.listdir(target_dir):
            if template_file.endswith('.png'):
                template_path = os.path.join(target_dir, template_file)
                template_img = cv2.imread(template_path, cv2.IMREAD_GRAYSCALE)
                if template_img is not None:
                    template_images.append(template_img)

    if not template_images:
        print("Warning: No has_bet templates available")
        return results

    for source_file_path in has_bet_file_path_list:
        source_file_name = source_file_path.name
        if not source_file_name.endswith('.png'):
            continue

        # 从文件名解析位置信息，例如 "has-bet-bottom-left.png"
        parts = source_file_name.split('-')
        if len(parts) < 4:  # 确保至少有 has-bet-bottom-left 这4个部分
            continue

        position = f"{parts[2]}-{parts[3]}"  # 例如: 'bottom-left'
        position = position.replace('.png', '')  # 移除可能的.png后缀

        # 读取源图片
        source_img = cv2.imread(str(source_file_path), cv2.IMREAD_GRAYSCALE)
        if source_img is None:
            print(f"Warning: Failed to load source image: {source_file_path}")
            continue

        # 计算与所有模板的相似度，取最高值
        max_similarity = 0
        for template_img in template_images:
            _, similarity = check_binary_image(source_img, template_img)
            max_similarity = max(max_similarity, similarity)
            # 如果找到完全匹配，立即退出循环
            if max_similarity == 1.0:
                break

        # 根据阈值判断是否正在下注
        position_str = f'player-{position}'
        results[position_str] = bool(max_similarity > threshold)

        if results[position_str]:
            print(f"Detected betting at {position_str} with similarity {max_similarity:.4f}")
            # 如果找到一个正在下注的位置，立即返回结果
            return results

    return results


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


def match_has_bet_img_white_ratio(img: np.ndarray, regions_has_bet: list, threshold: float = 0.1):
    """识别玩家是否正在下注（使用白色区域比例算法）
    
    Args:
        has_bet_file_path_list: 待识别的图片路径列表
        output_dir: 输出目录
        target_dir: 模板图片所在目录（未使用）
        threshold: 白色区域比例阈值，默认0.1
        
    Returns:
        dict: 各位置是否正在下注的结果，例如：
        {
            'player-top-left': True,
            'player-top-center': False,
            ...
        }
    """
    ## 耗时
    start_time = time.time()
    results = {}
    has_bet_progress_ratio = 0.0
    # 获取全局变量中的模板图像
    for region in regions_has_bet:
        for name, rect in region.items():
            if not name.startswith('has-bet-'):
                continue
            
            position = name.replace('has-bet-', '')
            # 读取源图片
            source_img = extract_region(img, regions_has_bet, name)
            if source_img is None:
                continue

            if len(source_img.shape) == 3:
                source_img = cv2.cvtColor(source_img, cv2.COLOR_BGR2GRAY)

            # 使用check_white_ratio检查图像
        is_binary, white_ratio,is_255_first = check_white_ratio(source_img, 120, threshold)

        # 根据阈值判断是否正在下注
        position_str = f'player-{position}'
        results[position_str] = bool(is_binary and white_ratio >= threshold)
        # results[position_str] = bool(is_binary and white_ratio >= threshold and is_255_first)

        if results[position_str]:
            print(f"Detected betting at {position_str} with white ratio {white_ratio:.4f}")
            # 如果找到一个正在下注的位置，立即返回结果
            has_bet_progress_ratio = white_ratio
            break

    # 耗时
    end_time = time.time()
    print(f"\033[32m【耗时】match_has_bet_img_white_ratio 耗时：{(end_time-start_time)*1000:.3f} 毫秒\033[0m]")
    return results, has_bet_progress_ratio
