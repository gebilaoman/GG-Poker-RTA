import os
import time

import cv2

def check_red_channel(
    image_path: str,
    region: tuple[int, int, int, int],
    red_threshold: int = 100
) -> bool:
    """
    检查图片指定区域的红色通道值是否超过阈值。

    Args:
        image_path (str): 图片文件路径
        region (tuple[int, int, int, int]): 需要检测的区域，格式为(x, y, width, height)
        red_threshold (int, optional): 红色通道阈值，默认为200

    Returns:
        bool: 如果区域内的平均红色通道值超过阈值返回True，否则返回False

    Raises:
        FileNotFoundError: 当图片文件不存在时
        ValueError: 当region参数无效时
        Exception: 当图片处理过程中发生其他错误时
    """
    try:
        start_time = time.time()
        
        # 检查文件是否存在
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"图片文件不存在: {image_path}")

        # 验证region参数
        x, y, width, height = region
        print(region)
        if width <= 0 or height <= 0:
            raise ValueError("区域宽度和高度必须为正数")

        # 读取图片（保持BGR颜色通道）
        img = cv2.imread(image_path)
        if img is None:
            raise Exception(f"无法读取图片: {image_path}")

        # 检查图片尺寸，如果大于850x615则压缩一半
        img_height, img_width = img.shape[:2]
        if img_width > 520 or img_height > 933:
            scale_factor = 0.5
            new_width = int(img_width * scale_factor)
            new_height = int(img_height * scale_factor)
            img = cv2.resize(img, (new_width, new_height))
            print(f"\033[33m【缩放】图片已缩放 {scale_factor}倍, 新尺寸: {new_width}x{new_height}\033[0m")

        # 确保裁剪区域不超出图片边界
        img_height, img_width = img.shape[:2]
        print(img_height, img_width)
        print(x+width)
        print(y+height)
        if x < 0 or y < 0 or x + width > img_width or y + height > img_height:
            raise ValueError(f"裁剪区域超出图片边界 - 图片尺寸: {img_width}x{img_height}, "
                           f"裁剪区域: ({x}, {y}, {width}, {height})")

        # 裁剪指定区域
        cropped = img[y:y+height, x:x+width]
        
        # 分离颜色通道
        b, g, r = cv2.split(cropped)
        
        # 计算红色通道的平均值
        red_mean = cv2.mean(r)[0]
        
        # 计算其他通道的平均值
        blue_mean = cv2.mean(b)[0]
        green_mean = cv2.mean(g)[0]
        
        # 判断是否为红色（红色通道值显著高于其他通道）
        is_red = (red_mean > red_threshold and 
                 red_mean > blue_mean * 1.5 and 
                 red_mean > green_mean * 1.5)
        
        end_time = time.time()
        elapsed_time = (end_time - start_time) * 1000
        
        print(f"\033[32m【颜色分析】耗时: {elapsed_time:.3f} 毫秒\n"
              f"区域: ({x}, {y}, {width}, {height})\n"
              f"红色通道平均值: {red_mean:.1f}\n"
              f"绿色通道平均值: {green_mean:.1f}\n"
              f"蓝色通道平均值: {blue_mean:.1f}\n"
              f"是否为红色: {is_red}\033[0m")
        
        return is_red

    except Exception as e:
        print(f"\033[31m【错误】check_red_channel 发生错误: {str(e)}\033[0m")
        return False
