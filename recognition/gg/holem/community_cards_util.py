import time
import hashlib
import os
import sys
import time

import cv2
import numpy as np

from recognition.gg.constants.positions import POSITION
from recognition.context.context import context
from recognition.loader.config_loader import load_config
from recognition.ocr.has_win_util import identify_winner_from_image
from recognition.util.logger import setup_logger
import re
from easyocr import easyocr

from PIL import Image
# import time
from pathlib import Path
# import numpy as np
# from cnocr import CnOcr
# import cv2
# import re
# from easyocr import easyocr
#
# # 导入位置配置
# from gg.constants.positions import POSITION


logger = setup_logger(__name__)

BB_DECIMAL_SUFFIX_TOKENS = {'BB', '88', '8B', 'B8'}


# 移除数字前的字符
def remove_chars_before_first_digit(s):
    for i, char in enumerate(s):
        if char.isdigit():
            return s[i:]
    return s


# 移除中文以外的字符
def remove_non_chinese(text):
    pattern = re.compile(r'[^\u4e00-\u9fff]')
    return pattern.sub('', text)


# 修复OCR识别文本
def fix_ocr_text(text):
    """
    修复OCR识别文本中的常见错误
    :param text: OCR识别出的原始文本
    :return: 修复后的文本
    """
    text = re.sub(r'\s+', ' ', text).strip()
    if not text:
        return text

    # 无空格时保留旧逻辑，把紧贴在数字后的 BB 常见误识别统一掉。
    if ' ' not in text and (text.endswith('8B') or text.endswith('88') or text.endswith('B8')):
        text = text[:-2] + 'BB'

    return text


def extract_numbers_from_fixed_ocr_text(text):
    tokens = text.split()

    if (
        len(tokens) == 2
        and tokens[0].endswith('.')
        and tokens[0][:-1].isdigit()
        and tokens[1].isdigit()
        and len(tokens[1]) == 1
    ):
        # 例如 "48. 5"：OCR 把小数点后的 1 位拆成了独立 token。
        return f"{tokens[0][:-1]}.{tokens[1]}"

    if (
        len(tokens) == 3
        and tokens[0].isdigit()
        and tokens[1].isdigit()
        and len(tokens[1]) == 1
        and tokens[2].upper() in BB_DECIMAL_SUFFIX_TOKENS
    ):
        # 例如 "167 5 B8" / "22 5 88"：OCR 把小数点识别成了一个空档，
        # 末尾 token 仍是 BB 区域的误识别。
        return f"{tokens[0]}.{tokens[1]}"

    if len(tokens) >= 2:
        # 兼容原有稳定行为：带空格的尾部 token 基本来自右侧 BB 区域或其噪声，
        # 例如 "99 68" / "108 B6" / "100 88" / "19.5 8"。
        text = ' '.join(tokens[:-1])

    # 默认路径只提取数字和小数点，不把普通空格直接解释成小数点。
    return ''.join(filter(lambda x: x.isdigit() or x == '.', text))


def _is_all_in_text(text):
    chinese_text = remove_non_chinese(text)
    text_compact = str(text).lower().replace(" ", "")
    return (
        chinese_text in {'全押', '全', '押'}
        or 'allin' in text_compact
        or 'sittingout' in text_compact
    )


# 将cnocr的结果解析成数字
def get_number_from_cnocr(result):
    # 移除 text 前面的非数字字符
    text = remove_chars_before_first_digit(result['text'])
    # 修复OCR识别文本
    text = fix_ocr_text(text)  # "BBBB"
    # 提取 text 中的数字字符，处理 BB 尾缀和空格误分隔
    numbers = extract_numbers_from_fixed_ocr_text(text)
    if numbers.count('.') > 1:
        # 如果有多个小数点，只保留第一个小数点
        first_dot_index = numbers.find('.')
        numbers = numbers[:first_dot_index + 1] + numbers[first_dot_index + 1:].replace('.', '')
    score = result['score']
    threshold = 0.1

    try:
        # 如果提取字符串为空，则返回None
        if numbers == '':
            if text == '':
                return None
            elif _is_all_in_text(text):
                return 0
            else:
                return None

        # 将提取的数字字符转换为浮点数
        num = float(numbers)

        # 直接截取一位小数，不做四舍五入（如 144.68 -> 144.6）
        # 先转字符串，取小数点后第一位
        num_str = str(num)
        if '.' in num_str:
            integer_part, decimal_part = num_str.split('.')
            # 直接截取小数点后第一位，不四舍五入
            if len(decimal_part) > 0:
                formatted_num = float(integer_part + '.' + decimal_part[0])
            else:
                formatted_num = float(integer_part)
        else:
            formatted_num = num

        if formatted_num == int(formatted_num) and score > threshold:
            # 如果小数部分为 0，转换为整数
            return int(formatted_num)
        elif score > threshold:
            return formatted_num
    except ValueError:
        if _is_all_in_text(text):
            return 0
        else:
            return None


project_root = os.getcwd()
if project_root not in sys.path:
    sys.path.insert(0, project_root)




# 裁剪图片
def crop_image(image_path, x, y, width, height):
    try:
        with Image.open(image_path) as img:
            return img.crop((x, y, x + width, y + height))
    except Exception as e:
        print(f"发生错误: {e}")
        return None


# 返回逐一比较两个二值化图片的相同像素点的个数
def count_same_pixels(img1, img2):
    if img1.size != img2.size:
        print('图片尺寸不一致，无法比较！')
        return 0
    arr1 = np.where(np.array(img1) > 10, 255, 0)
    arr2 = np.where(np.array(img2) > 10, 255, 0)
    return np.sum(arr1 == arr2)


# 检查目标文件夹是否存在
def check_folder_exists(base_dir, folder_name):
    folder = Path(base_dir) / folder_name
    # print(folder.absolute())
    if not folder.exists():
        print(f'目标文件夹不存在！{folder}')
        return None
    return folder


# 获取最多相同像素点数量和文件名
def get_most_similar_image(source_image, folder):
    # 只处理图片文件，排除 .DS_Store 等系统文件
    valid_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.gif'}
    best_score = 0
    best_path = None
    for path in folder.iterdir():
        if path.is_file() and path.suffix.lower() in valid_extensions:
            with Image.open(path) as img:
                score = count_same_pixels(source_image, img)
            if score > best_score:
                best_score = score
                best_path = path
    return best_score, best_path


# 通过比较源图片和目标文件夹中的图片，找出匹配图片，并输出花色或牌面
def compare_images(source_image, folder_name, threshold, base_resources_dir='.'):
    folder = check_folder_exists(base_resources_dir, folder_name)
    if not folder:
        return None
    suit_or_rank_mapping = {
        'spade': 's', 'heart': 'h', 'club': 'c', 'diamond': 'd', 'button': 'btn',
        'vhh': 'vhh', 'hhh': 'hhh', 'ha': 'ha',
        'green': 'g', 'white': 'w', 'R2': '2', 'R3': '3',
        'R4': '4', 'R5': '5', 'R6': '6', 'R7': '7',
        'R8': '8', 'R9': '9', 'RT': 'T', 'RJ': 'J',
        'RQ': 'Q', 'RK': 'K', 'RA': 'A', 'RG': 'g', 'RW': 'w'
    }
    max_same_count, most_similar_image_path = get_most_similar_image(source_image, folder)
    if most_similar_image_path:
        for keyword, suit_or_rank in suit_or_rank_mapping.items():
            if keyword in most_similar_image_path.name:
                return suit_or_rank if max_same_count > threshold else 'e' + suit_or_rank
    print('没有找到可比较的相似图片！')
    return None


# 获取按钮的位置
def get_button_position(source_image_path, base_resources_dir='.'):
    folder_name = 'buttons'
    button_threshold = 340

    # 从配置文件获取按钮位置
    button_positions = POSITION.SIX_MAX_TABLE.button_positions

    for (x, y, width, height), button_position in button_positions:
        button_tag = process_card_part(source_image_path, x, y, width, height, folder_name, button_threshold,
                                       base_resources_dir)
        if button_tag == 'btn':
            return button_position

    return None


# 大图片切片并二值化
def crop_and_binarize_image(source_image_path, x, y, width, height, threshold=128):
    cropped = crop_image(source_image_path, x, y, width, height)
    return cropped.convert('L').point(lambda p: 255 if p > threshold else 0) if cropped else None


# 中间函数，处理花色或牌面
def process_card_part(source_image_path, x, y, width, height, folder_name, threshold, base_resources_dir='.'):
    source_image = crop_and_binarize_image(source_image_path, x, y, width, height)
    # save_crop_image(source_image)
    return compare_images(source_image, folder_name, threshold, base_resources_dir) if source_image else None


# 检测更换牌桌勾选框是否勾选
def is_table_change_checked(source_image_path):
    """
    检测更换牌桌勾选框是否被选中
    :param source_image_path: 源图片路径
    :return: True表示已勾选，False表示未勾选
    """
    # 定义更换牌桌勾选框区域位置及大小
    crop_params = (18, 496, 14, 14)  # (x, y, width, height)

    # 裁剪勾选框区域
    cropped = crop_image(source_image_path, *crop_params)
    if not cropped:
        return False

    # 转换为灰度图并计算平均亮度
    gray_array = np.array(cropped.convert('L'))
    mean_brightness = np.mean(gray_array)

    # 根据平均亮度判断是否勾选
    # 根据测试结果：勾选状态亮度较高(~67)，未勾选状态亮度较低(~21-24)
    if mean_brightness > 50:  # 调整阈值
        return True
    else:
        return False


# 检测更换牌桌勾选框是否勾选
def is_leave_all_cash_tables_checked(source_image_path):
    """
    检测更换牌桌勾选框是否被选中
    :param source_image_path: 源图片路径
    :return: True表示已勾选，False表示未勾选
    """
    # 定义更换牌桌勾选框区域位置及大小
    crop_params = POSITION.SIX_MAX_TABLE.leave_all_cash_tables_checkpoint  # (x, y, width, height)

    # 裁剪勾选框区域
    cropped = crop_image(source_image_path, *crop_params)
    if not cropped:
        return False

    # 转换为灰度图并计算平均亮度
    gray_array = np.array(cropped.convert('L'))
    mean_brightness = np.mean(gray_array)

    # 根据平均亮度判断是否勾选
    # 根据测试结果：勾选状态亮度较高(~67)，未勾选状态亮度较低(~21-24)
    if mean_brightness > 50:  # 调整阈值
        return True
    else:
        return False


# 检测更换牌桌勾选框是否勾选（从图片对象）
def is_leave_all_cash_tables_checked_by_image(image_object):
    """
    检测更换牌桌勾选框是否被选中（从图片对象）

    Args:
        image_object: PIL Image对象或numpy数组

    Returns:
        bool: True表示已勾选，False表示未勾选
    """
    # 定义更换牌桌勾选框区域位置及大小
    crop_params = POSITION.SIX_MAX_TABLE.leave_all_cash_tables_checkpoint  # (x, y, width, height)

    # 裁剪勾选框区域
    cropped = crop_image_from_object(image_object, *crop_params)
    if not cropped:
        return False

    # 转换为灰度图并计算平均亮度
    gray_array = np.array(cropped.convert('L'))
    mean_brightness = np.mean(gray_array)

    # 根据平均亮度判断是否勾选
    # 根据测试结果：勾选状态亮度较高(~67)，未勾选状态亮度较低(~21-24)
    if mean_brightness > 50:  # 调整阈值
        return True
    else:
        return False


# 裁剪图片对象
def crop_image_from_object(image_object, x, y, width, height):
    """
    从图片对象中裁剪指定区域

    Args:
        image_object: PIL Image对象或numpy数组
        x, y, width, height: 裁剪区域坐标和尺寸

    Returns:
        PIL Image对象或None
    """
    try:
        if hasattr(image_object, 'crop'):
            # 如果是PIL Image对象
            return image_object.crop((x, y, x + width, y + height))
        else:
            # 如果是numpy数组，转换为PIL Image
            # OpenCV使用BGR格式，需要转换为RGB
            if len(image_object.shape) == 3 and image_object.shape[2] == 3:
                # BGR转RGB
                image_object = cv2.cvtColor(image_object, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(image_object)
            return pil_image.crop((x, y, x + width, y + height))
    except Exception as e:
        print(f"裁剪图片对象时发生错误: {e}")
        return None


# 保存裁剪后的图片
def save_crop_image(image_object, prefix="crop"):
    """
    保存裁剪后的图片到 screenshot 文件夹，用于调试和验证区域是否正确

    Args:
        image_object: PIL Image对象或numpy数组
        prefix: 文件名前缀
    """
    try:
        if image_object is None:
            return

        screenshot_dir = "screenshots/crops"
        if not os.path.exists(screenshot_dir):
            os.makedirs(screenshot_dir)

        timestamp = time.strftime("%Y%m%d_%H%M%S")
        # 增加毫秒级时间戳避免同秒覆盖
        ms = int(time.time() * 1000) % 1000
        filename = f"{prefix}_{timestamp}_{ms:03d}.png"
        save_path = os.path.join(screenshot_dir, filename)

        if hasattr(image_object, 'save'):
            # PIL Image
            with open(save_path, 'wb') as f:
                image_object.save(f)
        elif isinstance(image_object, np.ndarray):
            # numpy array (OpenCV)
            cv2.imwrite(save_path, image_object)

        print(f"裁剪图片已保存到: {save_path}")
    except Exception as e:
        print(f"保存裁剪图片时发生错误: {e}")


# 大图片切片并二值化（从图片对象）
def crop_and_binarize_image_from_object(image_object, x, y, width, height, threshold=128):
    """
    从图片对象中裁剪指定区域并二值化

    Args:
        image_object: PIL Image对象或numpy数组
        x, y, width, height: 裁剪区域坐标和尺寸
        threshold: 二值化阈值

    Returns:
        二值化的PIL Image对象或None
    """
    cropped = crop_image_from_object(image_object, x, y, width, height)
    return cropped.convert('L').point(lambda p: 255 if p > threshold else 0) if cropped else None


# 中间函数，处理花色或牌面（从图片对象）
def process_card_part_from_object(image_object, x, y, width, height, folder_name, threshold, base_resources_dir='.'):
    """
    从图片对象中处理指定区域的花色或牌面

    Args:
        image_object: PIL Image对象或numpy数组
        x, y, width, height: 裁剪区域坐标和尺寸
        folder_name: 目标文件夹名称
        threshold: 匹配阈值
        base_resources_dir: 基础资源目录

    Returns:
        匹配结果字符串或None
    """
    source_image = crop_and_binarize_image_from_object(image_object, x, y, width, height)
    return compare_images(source_image, folder_name, threshold, base_resources_dir) if source_image else None


# 获取按钮的位置（从图片对象）
def get_button_position_by_image(image_object, base_resources_dir=None):
    """
    从图片对象中获取按钮位置

    Args:
        image_object: PIL Image对象或numpy数组
        base_resources_dir: 基础资源目录，如果为None则从context获取

    Returns:
        按钮位置字符串或None
    """
    folder_name = 'buttons'
    button_threshold = 340
    # 如果没有提供base_resources_dir，从context获取
    if base_resources_dir is None:
        try:
            base_resources_dir = context.ggconf.base_resources_dir
            # print(f"从context获取的base_resources_dir: {base_resources_dir}")
        except Exception as e:
            # print(f"获取context.ggconf.base_resources_dir时出错: {e}")
            base_resources_dir = None

        # 如果context中没有配置，使用默认值
        if base_resources_dir is None:
            base_resources_dir = "resources"
            # print(f"使用默认base_resources_dir: {base_resources_dir}")

        # 使用当前工作目录作为项目根目录
        project_root = os.getcwd()
        # print(f"project_root: {project_root}")
        base_resources_dir = os.path.join(project_root, base_resources_dir, 'suits_and_ranks')
        # print(f"最终base_resources_dir: {base_resources_dir}")

    # 从配置文件获取按钮位置
    button_positions = POSITION.SIX_MAX_TABLE.button_positions

    for (x, y, width, height), button_position in button_positions:
        button_tag = process_card_part_from_object(image_object, x, y, width, height, folder_name, button_threshold,
                                                   base_resources_dir)
        if button_tag == 'btn':
            return button_position

    return None


# 获取cnocr的结果
def get_result_from_cnocr(ocr, image):
    # 进行 OCR 识别
    return ocr.ocr_for_single_line(image)


# 检测是否完成离桌
def is_deal_card_button_shown(ocr, source_image_path):
    """
    检测是否存在"等待更换牌桌"按钮
    :param ocr: OCR实例
    :param source_image_path: 源图片路径
    :return: True表示存在等待更换牌桌按钮，False表示不存在
    """
    try:
        # 从配置文件获取发牌按钮位置
        crop_params = POSITION.SIX_MAX_TABLE.deal_card_button_position
        
        # 裁剪按钮区域
        cropped = crop_image(source_image_path, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        import numpy as np
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到发牌文字
        if ocr_result and ocr_result.get('text'):
            text = ocr_result['text']
            text_compact = text.lower().replace(" ", "")
            # 检查是否包含相关关键词
            if (
                any(kw in text for kw in ['发', '牌', '等', '待', '盲', '注'])
                or 'dealmein' in text_compact
                or 'waitforblinds' in text_compact
            ):
                return True

        return False

    except Exception as e:
        import traceback
        print(f"检测发牌按钮时发生错误: {e}")
        traceback.print_exc()
        return False


def is_vmos_start_button_shown_by_image(ocr, image_object):
    """
    检测云手机内是否显示“开始”按钮（向上滑动后的开始按钮）
    包含红色特征点检测和 OCR 文字识别
    """
    try:
        # 1. 红色区域校验: {"x": 190, "y": 809, "w": 23, "h": 23}
        red_rect = (190, 809, 23, 23)
        red_crop = crop_image_from_object(image_object, *red_rect)
        if not red_crop:
            return False
            
        # 使用 RGB 判断红色
        np_red = np.array(red_crop)
        avg_color = np_red.mean(axis=(0, 1))
        # R > 150, R > G + 50, R > B + 50 (针对 RGB 图像)
        if not (avg_color[0] > 150 and avg_color[0] > avg_color[1] + 50 and avg_color[0] > avg_color[2] + 50):
            return False
            
        # 2. 检查 OCR: {"x": 211, "y": 805, "w": 65, "h": 30}
        ocr_rect = (211, 805, 65, 30)
        ocr_crop = crop_image_from_object(image_object, *ocr_rect)
        if not ocr_crop:
            return False
            
        ocr_result = get_result_from_cnocr(ocr, np.array(ocr_crop))
        if ocr_result and ocr_result.get('text'):
            text = str(ocr_result['text']).lower().replace(" ", "")
            print(f"[VMOS开始按钮检测] OCR结果: {text}")
            if '开始' in text or 'start' in text:
                return True
                
        return False

    except Exception as e:
        print(f"检测VMOS开始按钮时发生错误: {e}")
        return False


# 检测是否展示发牌按钮
def is_deal_card_button_shown_by_image(ocr, image_object):
    try:
        # 从配置文件获取发牌按钮位置
        crop_params = POSITION.SIX_MAX_TABLE.deal_card_button_position
        
        # 裁剪区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        import numpy as np
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到发牌文字
        if ocr_result and ocr_result.get('text'):
            text = ocr_result['text']
            text_compact = text.lower().replace(" ", "")
            print(f"检测是否展示发牌按钮【DEBUG】text: {text}")
            # 检查是否包含相关关键词
            # if any(kw in text for kw in ['发', '牌', '等', '待', '盲', '注']):
            if (
                all(kw in text for kw in ['发', '牌'])
                or 'dealmein' in text_compact
                or 'waitforblinds' in text_compact
            ):
                return True

        return False

    except Exception as e:
        import traceback
        print(f"检测发牌按钮时发生错误: {e}")
        traceback.print_exc()
        return False


# 检测是否展示新的手牌按钮
def is_new_hand_button_shown_by_image(ocr, image_object):
    try:
        # 从配置文件获取新的手牌按钮位置
        crop_params = POSITION.SIX_MAX_TABLE.new_hand_button_position

        # 裁剪区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        import numpy as np
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到新的手牌文字
        if ocr_result and ocr_result.get('text'):
            text = ocr_result['text']
            text_compact = text.lower().replace(" ", "")
            print(f"检测是否展示新的手牌按钮【DEBUG】text: {text}")
            if all(kw in text for kw in ['新', '的', '手', '牌']) or 'newhand' in text_compact:
                return True

        return False

    except Exception as e:
        import traceback
        print(f"检测新的手牌按钮时发生错误: {e}")
        traceback.print_exc()
        return False


# 检测是否存在弃牌按钮（提前弃牌/弃牌至任意下注）
def is_fold_button_exist_by_image(ocr, image_object):
    """
    检测是否存在弃牌按钮（如"Fold to any bet"提前弃牌选项）
    使用OCR识别弃牌相关文字

    :param ocr: OCR实例
    :param image_object: 图片对象（PIL Image或numpy数组）
    :return: True表示弃牌按钮存在，False表示不存在
    """
    try:
        # 基础坐标为 fold_button 指示点，扩大裁剪区域以捕获按钮标签文字
        crop_params = POSITION.SIX_MAX_TABLE.fold_button

        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        if ocr_result and ocr_result.get('text'):
            text = ocr_result['text']
            text_lower = text.lower()
            print(f"[弃牌按钮检测]【DEBUG】text: {text}")
            if all(kw in text for kw in ['弃','牌']) or 'fold' in text_lower:
                return True

        return False

    except Exception as e:
        import traceback
        print(f"检测弃牌按钮时发生错误: {e}")
        traceback.print_exc()
        return False


# 检测是否出现离桌超时确认弹窗
def is_leave_timeout_confirm_button_shown_by_image(ocr, image_object):
    """
    检测是否出现离桌超时确认弹窗（"确定"按钮）
    :param ocr: OCR实例
    :param image_object: 图片对象
    :return: True表示出现确认弹窗，False表示未出现
    """
    try:
        # 离桌超时确认按钮位置 (x, y, w, h) - 绝对坐标
        crop_params = (399, 371, 55, 21)

        # 裁剪按钮区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到"确定"相关文字
        if ocr_result and ocr_result['text']:
            text = ocr_result['text']
            text_lower = text.lower()
            print(f"[离桌超时确认检测]【DEBUG】text: {text}")
            # 检查是否包含相关关键词
            keywords = ['确定']
            if any(keyword in text for keyword in keywords) or 'confirm' in text_lower or text_lower.strip() == 'ok':
                return True

        return False

    except Exception as e:
        print(f"检测离桌超时确认按钮时发生错误: {e}")
        return False


# 检测是否需要网络重试
def is_network_retry_button_shown_by_image(ocr, image_object):
    """
    检测是否需要网络重试
    :param ocr: OCR实例
    :param image_object: 图片对象
    :return: True表示需要重试，False表示不需要
    """
    try:
        # 网络重试按钮识别区域 (x, y, w, h)
        crop_params = POSITION.SIX_MAX_TABLE.network_retry_button_position

        # 裁剪按钮区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到"重试"相关文字
        if ocr_result and ocr_result['text']:
            text = ocr_result['text']
            text_lower = text.lower()
            print(f"[网络重试检测]【DEBUG】text: {text}")
            # 检查是否包含相关关键词
            keywords = ['重试', '确定']
            if any(keyword in text for keyword in keywords) or 'confirm' in text_lower or text_lower.strip() == 'ok':
                return True

        return False

    except Exception as e:
        print(f"检测网络重试按钮时发生错误: {e}")
        return False


# 检测是否需要重连
def is_reconnect_button_shown_by_image(ocr, image_object):
    """
    检测是否需要重连
    :param ocr: OCR实例
    :param image_object: 图片对象
    :return: True表示需要重连，False表示不需要
    """
    try:
        # 从配置文件获取重连按钮位置
        crop_params = POSITION.SIX_MAX_TABLE.reconnect_button_position

        # 裁剪按钮区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到"重连"相关文字
        if ocr_result and ocr_result['text']:
            text = ocr_result['text']
            text_lower = text.lower()
            print(f"[重连检测]【DEBUG】text: {text}")
            # 检查是否包含相关关键词
            keywords = ['重连', '确定']
            if any(keyword in text for keyword in keywords) or 'confirm' in text_lower or text_lower.strip() == 'ok':
                return True

        return False

    except Exception as e:
        print(f"检测重连按钮时发生错误: {e}")
        return False


# GG头像登录检测点位配置
GG_AVATAR_POSITION = {
    'x': 1120,
    'y': 56,
    'w': 40,
    'h': 40
}
GG_AVATAR_BINARY_THRESHOLD = 40  # 二值化阈值
GG_AVATAR_WHITE_RATIO_THRESHOLD = 0.05  # 白色占比阈值，低于此值代表未登录


def is_logged_in_by_gg_avatar(image_object):
    """
    通过GG头像检测是否已登录
    原理：登录后头像区域有内容（白色占比较高），未登录时该区域较暗（白色占比低）

    Args:
        image_object: PIL Image对象或numpy数组

    Returns:
        bool: True表示已登录，False表示未登录
    """
    try:
        # 裁剪头像区域
        x, y, w, h = GG_AVATAR_POSITION['x'], GG_AVATAR_POSITION['y'], GG_AVATAR_POSITION['w'], GG_AVATAR_POSITION['h']
        cropped = crop_image_from_object(image_object, x, y, w, h)
        if not cropped:
            print("裁剪GG头像区域失败")
            return False

        # 转换为灰度图
        gray = cropped.convert('L')
        gray_array = np.array(gray)

        # 二值化处理
        binary = np.where(gray_array > GG_AVATAR_BINARY_THRESHOLD, 255, 0)

        # 计算白色像素比例
        total_pixels = binary.size
        white_pixels = np.sum(binary == 255)
        white_ratio = white_pixels / total_pixels

        print(
            f"[GG头像登录检测] 白色占比: {white_ratio:.4f} ({white_ratio * 100:.2f}%), 阈值: {GG_AVATAR_WHITE_RATIO_THRESHOLD * 100:.2f}%")

        # 白色占比低于阈值代表没有登录
        if white_ratio < GG_AVATAR_WHITE_RATIO_THRESHOLD:
            print("  -> 判定为：【未登录】")
            return False
        else:
            print("  -> 判定为：【已登录】")
            return True

    except Exception as e:
        print(f"检测GG头像登录状态时发生错误: {e}")
        return False


# 检测是否需要登录（主窗口）
def is_login_button_in_main_window_shown_by_image(ocr, image_object):
    """
    检测主窗口是否需要登录
    :param ocr: OCR实例
    :param image_object: 图片对象
    :return: True表示需要登录，False表示不需要
    """
    try:
        # 从配置文件获取主窗口登录按钮位置
        crop_params = POSITION.SIX_MAX_TABLE.login_button_in_main_window_position

        # 裁剪按钮区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到"登录"相关文字
        if ocr_result and ocr_result['text']:
            text = ocr_result['text']
            text_lower = text.lower()
            print(f"[检测主窗口是否需要登录]【DEBUG】text: {text}")
            # 检查是否包含相关关键词
            keywords = ['登', '录', '登录']
            if (
                any(keyword in text for keyword in keywords)
                or 'login' in text_lower
                or 'logon' in text_lower
                or 'log' in text_lower
            ):
                return True
        else:
            print("还可以通过判断红色区域点位来确定是否需要进行登录")

        return False

    except Exception as e:
        print(f"检测主窗口登录按钮时发生错误: {e}")
        return False


# 检测主窗口登录按钮是否被遮罩（变暗/不可点击）
def is_login_button_masked(image_object):
    """
    检测主窗口登录按钮是否被遮罩覆盖（亮度/饱和度降低）
    用于判断重连/加载状态是否结束
    :param image_object: 图片对象
    :return: True表示被遮罩，False表示未被遮罩（清晰）
    """
    try:
        # 从配置文件获取主窗口登录按钮位置
        crop_params = POSITION.SIX_MAX_TABLE.login_button_in_main_window_position

        # 裁剪按钮区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组
        img_np = np.array(cropped)

        # 转换为HSV计算饱和度和亮度
        # 注意: 如果输入是RGB (PIL默认), OpenCV需要转换 RGB->HSV
        # 如果输入是BGR (OpenCV默认), 需要 BGR->HSV
        # crop_image_from_object 返回的是 PIL Image (RGB) 或者 转换后的 PIL Image
        # 所以 cropped 是 RGB 格式的 PIL Image

        # 将 PIL Image 转换为 numpy array (RGB)
        # img_np shape is (h, w, 3)

        # 转换为 HSV (使用 opencv)
        # 需要先确保是 uint8
        img_np = img_np.astype(np.uint8)

        # PIL RGB -> BGR for OpenCV
        img_bgr = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
        hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)

        # 提取饱和度(S) 和 亮度(V)
        s = hsv[:, :, 1]
        v = hsv[:, :, 2]

        mean_s = np.mean(s)
        mean_v = np.mean(v)

        print(f"[遮罩检测] 登录按钮区域 - 饱和度: {mean_s:.2f}, 亮度: {mean_v:.2f}")

        # 判定逻辑 (基于红色登录按钮被黑色遮罩覆盖的假设)
        # 正常登录按钮（红色）：饱和度高，亮度中等
        # 遮罩后：饱和度大幅降低，亮度降低

        # 阈值需要根据实际测试调整，这里先给一个经验值
        # 假设遮罩会导致饱和度 < 40 (0-255) 或 亮度 < 50

        if mean_s < 40 or mean_v < 60:
            print("  ->以此判定为：【有遮罩】")
            return True

        print("  ->以此判定为：【无遮罩】")
        return False

    except Exception as e:
        print(f"检测登录按钮遮罩时发生错误: {e}")
        return False


# 检测登录弹窗是否弹出
def is_login_popup_shown_by_image(ocr, image_object):
    """
    检测登录弹窗是否弹出
    :param ocr: OCR实例
    :param image_object: 图片对象
    :return: True表示登录弹窗已弹出，False表示未弹出
    """
    try:
        # 从配置文件获取登录弹窗登录按钮位置
        crop_params = POSITION.SIX_MAX_TABLE.login_button_in_login_popup_position

        # 裁剪按钮区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到"登录"相关文字
        if ocr_result and ocr_result['text']:
            text = ocr_result['text']
            text_lower = text.lower()
            print(f"[检测登录弹窗是否弹出]【DEBUG】text: {text}")
            # 检查是否包含相关关键词
            keywords = ['登录']
            if (
                any(keyword in text for keyword in keywords)
                or 'login' in text_lower
                or 'logon' in text_lower
                or 'log' in text_lower
            ):
                return True

        return False

    except Exception as e:
        print(f"检测登录弹窗时发生错误: {e}")
        return False


# 获取账户余额
def get_account_balance(ocr, image_object):
    """
    获取账户余额
    :param ocr: OCR实例
    :param image_object: 图片对象
    :return: 账户余额字符串，如果获取失败返回None
    """
    try:
        # 从配置文件获取账户余额位置
        crop_params = POSITION.SIX_MAX_TABLE.account_balance_position

        # 裁剪区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return None

        # 保存裁剪后的图片用于追踪
        # save_crop_image(cropped, "account_balance_crop")

        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 返回识别的文本
        return get_text_from_cnocr(ocr_result)

    except Exception as e:
        print(f"获取账户余额时发生错误: {e}")
        return None


# 获取基金账户余额
def get_dollar_balance(ocr, image_object):
    """
    获取账户余额
    :param ocr: OCR实例
    :param image_object: 图片对象
    :return: 账户余额字符串，如果获取失败返回None
    """
    try:
        # 从配置文件获取账户余额位置
        crop_params = POSITION.SIX_MAX_TABLE.account_balance_position_3

        # 裁剪区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return None

        # 保存裁剪后的图片用于追踪
        save_crop_image(cropped, "dollar_balance_crop")

        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 返回识别的文本
        return get_text_from_cnocr(ocr_result)

    except Exception as e:
        print(f"获取账户余额时发生错误: {e}")
        return None


# 检测德州扑克Tab是否被选中
def is_texas_holdem_tab_selected(image_object):
    """
    检测德州扑克Tab是否被选中（通过红色特征判断）
    :param image_object: 图片对象
    :return: True表示已选中，False表示未选中
    """
    try:
        # 德州扑克Tab按钮位置 (x, y, w, h)
        crop_params = (325, 101, 66, 36)

        # 裁剪按钮区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组
        img_np = np.array(cropped)

        # 转换为HSV计算饱和度和亮度
        # 确保是 uint8
        img_np = img_np.astype(np.uint8)

        # PIL RGB -> BGR for OpenCV
        img_bgr = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
        hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)

        # 提取饱和度(S) 和 亮度(V)
        # 选中状态通常更亮，且饱和度更高(红色)
        s = hsv[:, :, 1]
        v = hsv[:, :, 2]

        mean_s = np.mean(s)
        mean_v = np.mean(v)

        # 提取RGB分量计算红色主导程度
        # BGR格式
        b, g, r = cv2.split(img_bgr)
        mean_r = np.mean(r)
        mean_g = np.mean(g)
        mean_b = np.mean(b)

        # 红色主导程度: R - (G+B)/2
        r_dominance = mean_r - (mean_g + mean_b) / 2

        print(f"[Tab状态检测] 饱和度: {mean_s:.2f}, 亮度: {mean_v:.2f}, 红色主导: {r_dominance:.2f}")

        # 判定逻辑 (基于实际分析)
        # 选中状态：红色主导程度明显 > 0，且通常较高(>30)
        # 未选中状态：灰色为主，红色主导程度接近0或负值

        if r_dominance > 30:
            # print("  ->以此判定为：【已选中】")
            return True

        # print("  ->以此判定为：【未选中】")
        return False

    except Exception as e:
        print(f"检测Tab状态时发生错误: {e}")
        return False


# 检测是否在指定位置识别到"德州扑克"文字
def is_texas_holdem_tab_visible(ocr, image_object):
    """
    检测是否在指定位置识别到"德州扑克"文字
    用于确认按钮位置是否正确
    :param ocr: OCR实例
    :param image_object: 图片对象
    :return: True表示识别到文字，False表示未识别到
    """
    try:
        # 德州扑克Tab按钮位置 (x, y, w, h)
        crop_params = (325, 101, 66, 36)

        # 裁剪按钮区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到相关文字
        if ocr_result and ocr_result['text']:
            text = ocr_result['text']
            text_normalized = text.lower().replace("’", "'").replace(" ", "")
            print(f"[Tab文字检测] text: {text}")
            keywords = ['德', '德州', '扑克', '德州扑克']
            if (
                any(keyword in text for keyword in keywords)
                or "hold'em" in text_normalized
                or 'holdem' in text_normalized
            ):
                return True

        return False

    except Exception as e:
        print(f"检测Tab文字时发生错误: {e}")
        return False


# 检测是否需要取消每日提醒
def is_dismiss_today_notification_shown_by_image(ocr, image_object):
    """
    检测是否需要取消每日提醒
    :param ocr: OCR实例
    :param image_object: 图片对象
    :return: True表示需要取消每日提醒，False表示不需要
    """
    try:
        # 从配置文件获取忽略今日通知位置
        crop_params = POSITION.SIX_MAX_TABLE.dismiss_today_notification_position

        # 裁剪按钮区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到"今日不再提示"相关文字
        if ocr_result and ocr_result['text']:
            text = ocr_result['text']
            text_normalized = text.lower().replace("’", "'").replace("'", "").replace(" ", "")
            print(f"[检测是否需要取消每日提醒]【DEBUG】text: {text}")
            # 检查是否包含相关关键词
            keywords = ['今日不再提示', '今日',  '今天', '不再提示']
            if any(keyword in text for keyword in keywords) or 'dontshowtoday' in text_normalized:
                return True

        return False

    except Exception as e:
        print(f"检测每日提醒取消按钮时发生错误: {e}")
        return False

# 检测云手机内GG扑克APP是否启动完成
def is_gg_app_startup_shown_by_image(ocr, image_object):
    """
    检查云手机内GG应用是否启动成功
    :param ocr: OCR实例
    :param image_object: 图片对象
    :return: True/False
    """
    try:
        # 从配置文件获取App启动文字区域位置
        crop_params = POSITION.SIX_MAX_TABLE.app_startup_check_position

        # 裁剪图像
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        import numpy as np
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到相关文字
        if ocr_result and ocr_result.get('text'):
            text = ocr_result['text']
            text_upper = text.upper()
            print(f"[APP启动检测]【DEBUG】text: {text}")
            if 'GG' in text_upper or '扑克' in text \
                or 'G' in text_upper or '福' in text \
                or 'N8' in text_upper or 'X' in text_upper:
                return True

        return False

    except Exception as e:
        import traceback
        print(f"检测APP启动状态时发生错误: {e}")
        traceback.print_exc()
        return False





# 检测是否登录成功
def is_login_successful_by_image(ocr, image_object):
    """
    检测是否登录成功（通过收银台按钮判断）
    :param ocr: OCR实例
    :param image_object: 图片对象
    :return: True表示登录成功，False表示未登录成功
    """
    try:
        # 从配置文件获取收银台按钮位置
        crop_params = POSITION.SIX_MAX_TABLE.cashier_button_position

        # 裁剪按钮区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到"收银台"相关文字
        if ocr_result and ocr_result['text']:
            text = ocr_result['text']
            text_lower = text.lower()
            print(f"通过收银台按钮判断【DEBUG】text: {text}")
            # 检查是否包含相关关键词
            keywords = ['收银台']
            if any(keyword in text for keyword in keywords) or 'cashier' in text_lower:
                return True

        return False

    except Exception as e:
        print(f"检测登录成功状态时发生错误: {e}")
        return False


# 检测是否需要保持连接
def is_keep_connection_button_shown_by_image(ocr, image_object):
    """
    检测是否需要保持连接
    :param ocr: OCR实例
    :param image_object: 图片对象
    :return: True表示需要保持连接，False表示不需要
    """
    try:
        # 从配置文件获取保持连接按钮位置
        crop_params = POSITION.SIX_MAX_TABLE.keep_connection_button_position

        # 裁剪按钮区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到"确定"相关文字
        if ocr_result and ocr_result['text']:
            text = ocr_result['text']
            text_lower = text.lower()
            print(f"[检测是否需要保持连接]【DEBUG】text: {text}")
            # 检查是否包含相关关键词
            keywords = ['重试', '确定']
            if any(keyword in text for keyword in keywords) or 'confirm' in text_lower or text_lower.strip() == 'ok':
                return True

        return False

    except Exception as e:
        print(f"检测保持连接按钮时发生错误: {e}")
        return False


# 检测无空座位确认按钮
def is_no_empty_seat_confirm_button_shown_by_image(ocr, image_object):
    """
    检测是否显示无空座位确认按钮
    :param ocr: OCR实例
    :param image_object: 图片对象
    :return: True表示显示确认按钮，False表示不显示
    """
    try:
        # 无空座位确认按钮位置
        no_empty_seat_confirm_button_position = (570, 430, 60, 30)  # 识别文字："确定"

        # 裁剪按钮区域
        cropped = crop_image_from_object(image_object, *no_empty_seat_confirm_button_position)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到"确定"相关文字
        if ocr_result and ocr_result['text']:
            text = ocr_result['text']
            text_lower = text.lower()
            print(f"[检测无空座位确认按钮]【DEBUG】text: {text}")
            # 检查是否包含相关关键词
            keywords = ['确', '定', '确定']
            if any(keyword in text for keyword in keywords) or 'confirm' in text_lower or text_lower.strip() == 'ok':
                return True

        return False

    except Exception as e:
        print(f"检测无空座位确认按钮时发生错误: {e}")
        return False


# 检测是否显示买入次数超限确认按钮
def is_buy_in_limit_exceeded_confirm_shown_by_image(ocr, image_object):
    """
    检测是否显示买入次数超限确认按钮
    :param ocr: OCR实例
    :param image_object: 图片对象
    :return: True表示显示确认按钮，False表示不显示
    """
    try:
        # 买入次数超限确认按钮位置
        crop_params = POSITION.SIX_MAX_TABLE.buy_in_limit_exceeded_confirm_position

        # 裁剪按钮区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到"确定"相关文字
        if ocr_result and ocr_result['text']:
            text = ocr_result['text']
            text_lower = text.lower()
            print(f"[检测买入次数超限确认按钮]【DEBUG】text: {text}")
            # 检查是否包含相关关键词
            keywords = ['确', '定', '确定']
            if any(keyword in text for keyword in keywords) or 'confirm' in text_lower or text_lower.strip() == 'ok':
                return True

        return False

    except Exception as e:
        print(f"检测买入次数超限确认按钮时发生错误: {e}")
        return False


# 获取窗口标题
def get_window_title(ocr, source_image_path):
    """
    获取窗口标题文本
    :param ocr: OCR实例
    :param source_image_path: 源图片路径
    :return: 窗口标题文本
    """
    # 从配置文件获取窗口标题区域位置及大小
    crop_params = POSITION.SIX_MAX_TABLE.window_title_position

    # 裁剪图像
    cropped = crop_image(source_image_path, *crop_params)
    if not cropped:
        return None

    # 转换为 NumPy 数组
    np_image = np.array(cropped)
    # 进行 OCR 识别
    ocr_result = get_result_from_cnocr(ocr, np_image)

    # 返回识别的文本
    return get_text_from_cnocr(ocr_result)


# 获取有效玩家的玩家名 (CnOCR版本)
def get_active_player_names_ocr(ocr, source_image_path, active_players):
    """
    使用CnOCR获取有效玩家的玩家名
    :param ocr: CnOCR实例
    :param source_image_path: 源图片路径
    :param active_players: 有效玩家位置列表，如 ['L1', 'L2', 'L3']
    :return: 玩家名列表，与active_players顺序对应
    """
    active_player_names = []

    # 从配置文件获取玩家名位置
    player_positions = POSITION.SIX_MAX_TABLE.player_names

    for active_player_position in active_players:
        for crop_params, player_position in player_positions:
            if active_player_position == player_position:
                # 裁剪图像
                cropped = crop_image(source_image_path, *crop_params)
                # 转换为 NumPy 数组
                np_image = np.array(cropped)
                # 进行 OCR 识别
                ocr_result = get_result_from_cnocr(ocr, np_image)
                # 提取玩家名文本
                player_name = ocr_result['text'] if ocr_result and ocr_result['text'] else None
                # 去除前后空格（保留中间空格）
                if player_name:
                    player_name = player_name.strip()
                active_player_names.append(player_name)

    return active_player_names


# 获取玩家行为标志 (CnOCR版本)
def get_player_action_labels_ocr(ocr, source_image_path, active_players):
    """
    使用CnOCR获取玩家行为标志（下注、弃牌、跟注等）
    :param ocr: CnOCR实例
    :param source_image_path: 源图片路径
    :param active_players: 有效玩家位置列表，如 ['L1', 'L2', 'L3', 'L4', 'L5']
    :return: 字典，键为玩家位置，值为行为标志文本（如"下注"、"弃牌"、"跟注"等）
    """
    action_labels = {}

    # 从配置文件获取玩家行为标志位置
    action_positions = POSITION.SIX_MAX_TABLE.player_action_labels

    for crop_params, player_position in action_positions:
        if player_position in active_players:
            # 裁剪图像
            cropped = crop_image(source_image_path, *crop_params)
            if not cropped:
                continue
            # 转换为 NumPy 数组
            np_image = np.array(cropped)
            # 进行 OCR 识别
            ocr_result = get_result_from_cnocr(ocr, np_image)
            # 提取行为标志文本
            action_text = ocr_result['text'] if ocr_result and ocr_result['text'] else None
            # 去除前后空格
            if action_text:
                action_text = action_text.strip()
            action_labels[player_position] = action_text

    return action_labels


# 获取玩家行为标志 (CnOCR版本 - 从图片对象)
def get_player_action_labels_ocr_by_image(ocr, image_object, active_players):
    """
    使用CnOCR从图片对象获取玩家行为标志（下注、弃牌、跟注等）
    :param ocr: CnOCR实例
    :param image_object: 图片对象（PIL Image或numpy数组）
    :param active_players: 有效玩家位置列表，如 ['L1', 'L2', 'L3', 'L4', 'L5']
    :return: 字典，键为玩家位置，值为行为标志文本（如"下注"、"弃牌"、"跟注"等）
    """
    action_labels = {}

    # 从配置文件获取玩家行为标志位置
    action_positions = POSITION.SIX_MAX_TABLE.player_action_labels

    for crop_params, player_position in action_positions:
        if player_position in active_players:
            # 裁剪图像
            cropped = crop_image_from_object(image_object, *crop_params)
            if not cropped:
                continue
            # 转换为 NumPy 数组
            np_image = np.array(cropped)
            # 进行 OCR 识别
            ocr_result = get_result_from_cnocr(ocr, np_image)
            # 提取行为标志文本
            action_text = ocr_result['text'] if ocr_result and ocr_result['text'] else None
            # 去除前后空格
            if action_text:
                action_text = action_text.strip()
            action_labels[player_position] = action_text

    return action_labels


# 获取底池大小
def get_pot_size(ocr, source_image_path):
    # 从配置文件获取底池区域位置及大小
    crop_params = POSITION.SIX_MAX_TABLE.pot_size_position
    # 裁剪图像
    cropped = crop_image(source_image_path, *crop_params)
    # 转换为 NumPy 数组
    np_image = np.array(cropped)
    # 进行 OCR 识别
    processed = preprocess_for_ocr(np_image, 
                                    brightness_boost=20, 
                                    dark_threshold=70, 
                                    bigger=True, fx=2, fy=2)
    ocr_result = get_result_from_cnocr(ocr, processed)
    text = ocr_result['text']
    # save_crop_image(processed)
    # print("-------pot: ",text)
    if text.startswith('$') or text.startswith(':$'):
        return text
    # 提取数字
    return get_number_from_cnocr(ocr_result)


# 检测是否存在"我回来了"按钮 - 二级检测：二值化预筛选+OCR确认
def is_i_back_button_visible(source_image_path, ocr):
    """
    使用二级检测策略检测是否存在"我回来了"按钮
    第一级：二值化预筛选（快速排除明显不符合的情况）
    第二级：OCR文字确认（避免遮挡等干扰导致的误判）
    能有效应对窗口遮挡、弹窗覆盖等生产环境复杂情况
    :param source_image_path: 源图片路径
    :param ocr: OCR实例
    :return: True表示按钮存在，False表示按钮不存在
    """
    try:
        # 从配置文件获取"我回来了"按钮位置
        crop_params = POSITION.SIX_MAX_TABLE.has_i_back_position

        # 裁剪按钮区域
        cropped = crop_image(source_image_path, *crop_params)
        if not cropped:
            return False

        # === 第一级检测：超快二值化黑白占比分析 ===
        # 转换为灰度图
        gray = cropped.convert('L')
        gray_array = np.array(gray)

        # 二值化处理（根据实际分析调整阈值）
        # 从分析结果看，阈值100比较合适，按钮文字白色占比约13.6%
        threshold = 100  # 基于实际测试数据调整
        binary = np.where(gray_array > threshold, 255, 0)

        # 计算黑白像素比例
        total_pixels = binary.size
        white_pixels = np.sum(binary == 255)
        black_pixels = np.sum(binary == 0)

        white_ratio = white_pixels / total_pixels
        black_ratio = black_pixels / total_pixels

        # 检查边缘特征：按钮应该有明确的边界
        edges = cv2.Canny(gray_array.astype(np.uint8), 50, 150)
        edge_pixels = np.sum(edges > 0)
        edge_ratio = edge_pixels / total_pixels

        # 基于实际分析的特征判断：
        # 有按钮：白色13.6%，黑色86.4%，边缘10.6%
        # 无按钮：白色0%，黑色100%，边缘0%

        # 快速排除明显不是按钮的情况
        if white_ratio < 0.05:  # 白色占比太少，完全没有文字
            return False

        if edge_ratio < 0.03:  # 边缘太少，可能是纯色区域
            return False

        # === 可疑度评估 ===
        # 为了应对遮挡情况，第一级检测使用更宽松的条件
        # 主要目的是筛选出可能的候选，让OCR做最终确认
        suspicious = (
                0.05 <= white_ratio <= 0.40 and  # 更宽松的白色占比范围（应对遮挡）
                0.60 <= black_ratio <= 0.98 and  # 更宽松的黑色占比范围
                0.03 <= edge_ratio <= 0.30  # 更宽松的边缘密度范围
        )

        if not suspicious:
            return False

        # === 第二级检测：OCR文字确认 ===
        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到"我回来了"相关文字
        if ocr_result and ocr_result['text']:
            text = ocr_result['text']
            text_lower = text.lower()
            if (
                any(keyword in text for keyword in ['我回来了', '我回来', '回来了', '回来'])
                or 'i back' in text_lower
                or 'iback' in text_lower.replace(" ", "")
                or 'back' in text_lower
            ):
                return True

        return False

    except Exception as e:
        print(f"检测'我回来了'按钮时发生错误: {e}")
        return False


def is_straddle_button_visible_by_image(image_object, ocr):
    """
    使用OCR检测是否存在"盲抓"文字（从图片对象）

    :param image_object: 图片对象(PIL Image或numpy数组)
    :param ocr: OCR实例
    :return: True表示存在盲抓按钮，False表示不存在
    """
    try:
        # 用户提供的绝对坐标
        crop_params = (169, 693, 37, 23)  # (x, y, width, height)

        # 裁剪按钮区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到"盲抓"相关文字
        if ocr_result and ocr_result['text']:
            text = ocr_result['text']
            text_lower = text.lower()
            if any(keyword in text for keyword in ['盲抓', '盲', '抓']) or 'straddle' in text_lower:
                return True

        return False

    except Exception as e:
        print(f"检测盲抓按钮时发生错误: {e}")
        return False


def is_i_back_button_visible_by_image(image_object, ocr):
    """
    使用二级检测策略检测是否存在"我回来了"按钮（从图片对象）
    第一级：二值化预筛选（快速排除明显不符合的情况）
    第二级：OCR文字确认（避免遮挡等干扰导致的误判）
    能有效应对窗口遮挡、弹窗覆盖等生产环境复杂情况
    :param image_object: 图片对象(PIL Image或numpy数组)
    :param ocr: OCR实例
    :return: True表示按钮存在，False表示按钮不存在
    """
    try:
        # 从配置文件获取"我回来了"按钮位置
        crop_params = POSITION.SIX_MAX_TABLE.has_i_back_position

        # 裁剪按钮区域
        cropped = crop_image_from_object(image_object, *crop_params)
        if not cropped:
            return False

        # === 第一级检测：超快二值化黑白占比分析 ===
        # 转换为灰度图
        gray = cropped.convert('L')
        gray_array = np.array(gray)

        # 二值化处理（根据实际分析调整阈值）
        # 从分析结果看，阈值100比较合适，按钮文字白色占比约13.6%
        threshold = 100  # 基于实际测试数据调整
        binary = np.where(gray_array > threshold, 255, 0)

        # 计算黑白像素比例
        total_pixels = binary.size
        white_pixels = np.sum(binary == 255)
        black_pixels = np.sum(binary == 0)

        white_ratio = white_pixels / total_pixels
        black_ratio = black_pixels / total_pixels

        # 检查边缘特征：按钮应该有明确的边界
        edges = cv2.Canny(gray_array.astype(np.uint8), 50, 150)
        edge_pixels = np.sum(edges > 0)
        edge_ratio = edge_pixels / total_pixels

        # 基于实际分析的特征判断：
        # 有按钮：白色13.6%，黑色86.4%，边缘10.6%
        # 无按钮：白色0%，黑色100%，边缘0%

        # 快速排除明显不是按钮的情况
        if white_ratio < 0.05:  # 白色占比太少，完全没有文字
            return False

        if edge_ratio < 0.03:  # 边缘太少，可能是纯色区域
            return False

        # === 可疑度评估 ===
        # 为了应对遮挡情况，第一级检测使用更宽松的条件
        # 主要目的是筛选出可能的候选，让OCR做最终确认
        suspicious = (
                0.05 <= white_ratio <= 0.40 and  # 更宽松的白色占比范围（应对遮挡）
                0.60 <= black_ratio <= 0.98 and  # 更宽松的黑色占比范围
                0.03 <= edge_ratio <= 0.30  # 更宽松的边缘密度范围
        )

        if not suspicious:
            return False

        # === 第二级检测：OCR文字确认 ===
        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到"我回来了"相关文字
        if ocr_result and ocr_result['text']:
            text = ocr_result['text']
            text_lower = text.lower()
            if (
                any(keyword in text for keyword in ['我回来了', '我回来', '回来了', '回来'])
                or 'i back' in text_lower
                or 'iback' in text_lower.replace(" ", "")
                or 'back' in text_lower
            ):
                return True

        return False

    except Exception as e:
        print(f"检测'我回来了'按钮时发生错误: {e}")
        return False


# 检查游戏级别Hash匹配
def check_game_level_hash_match(image_object, table_type, base_resources_dir=None):
    """
    检查指定游戏级别是否匹配 resources/suits_and_ranks/game_level/ 下的相关图片
    采用Hash匹配方式 (OpenCV处理流程)

    Args:
        image_object: PIL Image对象或numpy数组
        game_level: 游戏级别名称(str, table_type key, 如 '6max_001_002') 或 坐标元组 (x, y, w, h)
        base_resources_dir: 资源根目录,如果为None则自动获取

    Returns:
        bool: True表示匹配成功，False表示不匹配
    """
    try:
        from recognition.common.table_type import TableType
        # 1. 自动推断区域和文件前缀
        crop_region = TableType.get_by_key(table_type).level_region
        file_prefix = table_type.replace('6max', 'six_max')

        if not crop_region or not file_prefix:
            return False

        # 2. 确定资源目录
        if base_resources_dir is None:
            try:
                base_resources_dir = context.ggconf.base_resources_dir
            except Exception:
                base_resources_dir = None

            if base_resources_dir is None:
                base_resources_dir = "resources"

            project_root = os.getcwd()
            base_resources_dir = os.path.join(project_root, base_resources_dir, 'suits_and_ranks')

        # 游戏级别模板目录
        game_level_dir = Path(base_resources_dir) / "game_level"
        if not game_level_dir.exists():
            # Try looking in suits_and_ranks (common structure)
            alt_dir = Path(base_resources_dir) / "suits_and_ranks" / "game_level"
            if alt_dir.exists():
                game_level_dir = alt_dir

        if not game_level_dir.exists():
            return False

        # 3. 裁剪并计算源图片的Hash (参考 check_all_position_checkpoints_match_from_object)
        x, y, w, h = crop_region
        # 确保从对象中裁剪出 PIL Image
        cropped = crop_image_from_object(image_object, x, y, w, h)
        if not cropped:
            return False

        try:
            # 转为 numpy array
            crop_np = np.array(cropped)

            # 转换为灰度图
            # 注意：PIL Image 默认可能是 RGB
            if len(crop_np.shape) == 3:
                # 假设是 RGB (PIL 默认) -> 转 BGR (OpenCV 标准) -> 转 Gray
                # check_all_position_checkpoints_match_from_object 也是这样做的
                crop_cv = cv2.cvtColor(crop_np, cv2.COLOR_RGB2BGR)
                gray = cv2.cvtColor(crop_cv, cv2.COLOR_BGR2GRAY)
            else:
                # 已经是单通道
                gray = crop_np

            # 二值化
            _, binary_source = cv2.threshold(gray, 128, 255, cv2.THRESH_BINARY)
            # 计算 Hash (取前8位)
            source_hash = hashlib.md5(binary_source.tobytes()).hexdigest()[:8]

        except Exception as e:
            print(f"Error processing source image hash: {e}")
            return False

        # 4. 匹配目录下符合前缀的文件
        for file_path in game_level_dir.iterdir():
            if file_path.name.startswith(file_prefix) and file_path.suffix.lower() in ('.png', '.jpg', '.jpeg'):
                try:
                    with Image.open(file_path) as template_img:
                        # 对模板图片做相同的处理
                        temp_np = np.array(template_img)

                    if len(temp_np.shape) == 3:
                        temp_cv = cv2.cvtColor(temp_np, cv2.COLOR_RGB2BGR)
                        temp_gray = cv2.cvtColor(temp_cv, cv2.COLOR_BGR2GRAY)
                    else:
                        temp_gray = temp_np

                    # 尺寸匹配检查
                    if temp_gray.shape != gray.shape:
                        continue

                    _, template_binary = cv2.threshold(temp_gray, 128, 255, cv2.THRESH_BINARY)
                    template_hash = hashlib.md5(template_binary.tobytes()).hexdigest()[:8]

                    if source_hash == template_hash:
                        return True
                except Exception:
                    continue

        return False

    except Exception as e:
        print(f"Error in check_game_level_hash_match: {e}")
        return False


# 检查图片中所有6个位置的4个检测点是否都匹配到模板（从图片对象）
def check_all_position_checkpoints_match_from_object(image_object, base_resources_dir=None):
    """
    检查图片中所有6个位置的4个检测点是否都匹配到模板

    Args:
        image_object: PIL Image对象或numpy数组
        base_resources_dir: 资源根目录,如果为None则自动获取

    Returns:
        tuple: (bool, str) True表示匹配成功，False表示不匹配，str为不匹配原因
    """
    try:
        # 确定资源目录
        if base_resources_dir is None:
            try:
                base_resources_dir = context.ggconf.base_resources_dir
            except Exception:
                base_resources_dir = None

            if base_resources_dir is None:
                base_resources_dir = "resources"

            project_root = os.getcwd()
            base_resources_dir = os.path.join(project_root, base_resources_dir, 'suits_and_ranks')

        # 模板目录
        templates_dir = Path(base_resources_dir) / "position_checkpoints"
        if not templates_dir.exists():
            # Try looking in suits_and_ranks (common structure)
            alt_dir = Path(base_resources_dir) / "suits_and_ranks" / "position_checkpoints"
            if alt_dir.exists():
                templates_dir = alt_dir

        if not templates_dir.exists():
            return False, f"模板目录不存在: {templates_dir}"

        # 检测点配置
        position_checkpoints = POSITION.SIX_MAX_TABLE.position_checkpoints
        checkpoint_types = ['hand_left', 'hand_right', 'stack_left', 'stack_right']
        positions = ['L1', 'L2', 'L3', 'L4', 'L5', 'L6']

        # 像素匹配阈值
        PIXEL_MATCH_THRESHOLD = 220

        # 确保是PIL Image对象
        if not hasattr(image_object, 'crop'):
            if isinstance(image_object, np.ndarray):
                if len(image_object.shape) == 3 and image_object.shape[2] == 3:
                    image_object = cv2.cvtColor(image_object, cv2.COLOR_BGR2RGB)
                image_object = Image.fromarray(image_object)
            else:
                return False, "无效的图片对象"

        # 遍历所有点位
        for pos in positions:
            for cp_type in checkpoint_types:
                # 获取检测点配置
                coords = position_checkpoints.get(pos, {}).get(cp_type)
                if not coords:
                    return False, f"位置 {pos} 的 {cp_type} 未配置"

                x, y, w, h = coords

                # 裁剪并二值化
                crop = image_object.crop((x, y, x + w, y + h))
                crop_cv = cv2.cvtColor(np.array(crop), cv2.COLOR_RGB2BGR)
                gray = cv2.cvtColor(crop_cv, cv2.COLOR_BGR2GRAY)
                _, binary = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)

                # 筹码区域使用hash匹配
                if cp_type in ['stack_left', 'stack_right']:
                    # if cp_type in ['hand_left', 'hand_right', 'stack_left', 'stack_right']:
                    current_hash = hashlib.md5(binary.tobytes()).hexdigest()[:8]

                    # 加载该位置该类型的所有模板hash
                    template_hashes = set()
                    pos_dir = templates_dir / pos
                    if pos_dir.exists():
                        # 确定前缀
                        prefix_map = {
                            'hand_left': 'HL', 'hand_right': 'HR',
                            'stack_left': 'SL', 'stack_right': 'SR'
                        }
                        prefix = prefix_map[cp_type]

                        for file_path in pos_dir.glob(f'{prefix}_*.png'):
                            filename = file_path.stem
                            parts = filename.split('_', 1)
                            if len(parts) == 2:
                                template_hashes.add(parts[1])

                    if current_hash not in template_hashes:
                        return False, f"位置 {pos} 的 {cp_type} hash不匹配 ({current_hash})"

                # 手牌区域使用像素匹配
                else:
                    # 加载该位置该类型的所有模板
                    max_same_pixels = 0
                    pos_dir = templates_dir / pos
                    if pos_dir.exists():
                        prefix_map = {
                            'hand_left': 'HL', 'hand_right': 'HR',
                            'stack_left': 'SL', 'stack_right': 'SR'
                        }
                        prefix = prefix_map[cp_type]

                        for file_path in pos_dir.glob(f'{prefix}_*.png'):
                            template_img = cv2.imread(str(file_path), cv2.IMREAD_GRAYSCALE)
                            if template_img is not None:
                                same_pixels = np.sum(binary == template_img)
                                max_same_pixels = max(max_same_pixels, same_pixels)

                    if max_same_pixels < PIXEL_MATCH_THRESHOLD:
                        return False, f"位置 {pos} 的 {cp_type} 像素不匹配 ({max_same_pixels}px)"

        return True, "匹配成功"

    except Exception as e:
        import traceback
        traceback.print_exc()
        return False, f"检查点位匹配时发生错误: {e}"


def check_all_position_checkpoints_match(source_image_path, base_resources_dir=None):
    """
    检查图片中所有6个位置的4个检测点是否都匹配到模板

    Args:
        source_image_path: 源图片路径
        base_resources_dir: 资源根目录

    Returns:
        bool: True表示所有24个点位都匹配成功，False表示至少有一个不匹配
    """
    try:
        with Image.open(source_image_path) as img:
            success, _ = check_all_position_checkpoints_match_from_object(img, base_resources_dir)
        return success
    except Exception as e:
        print(f"打开图片失败: {e}")
        return False


# 定义牌面和花色
RANKS = '23456789TJQKA'
SUITS = 'shdc'


# 中间函数，组合花色和牌面
def process_hand(source_image_path, suit_positions, rank_positions, suit_folder, rank_folder, suit_threshold,
                 rank_threshold, base_resources_dir='.'):
    # 兼容两种格式: ((x,y,w,h), 'label') 和 (x,y,w,h)
    def get_coords(pos):
        return pos[0] if isinstance(pos[0], (tuple, list)) else pos

    suits = [process_card_part(source_image_path, *get_coords(pos), suit_folder, suit_threshold, base_resources_dir)
             for pos in suit_positions]
    ranks = [process_card_part(source_image_path, *get_coords(pos), rank_folder, rank_threshold, base_resources_dir)
             for pos in rank_positions]
    return suits, ranks


# 获取手牌
def get_hero_hands(source_image_path, base_resources_dir='.'):
    hero_hands_config = POSITION.SIX_MAX_TABLE.hero_hands
    hand_info = [
        ('left_hand_suits', 'left_hand_ranks', [hero_hands_config[0][0]], [hero_hands_config[1][0]]),
        ('right_hand_suits', 'right_hand_ranks', [hero_hands_config[2][0]], [hero_hands_config[3][0]])
    ]
    all_suits = []
    all_ranks = []
    for suit_folder, rank_folder, suit_positions, rank_positions in hand_info:
        suits, ranks = process_hand(source_image_path, suit_positions, rank_positions,
                                    suit_folder, rank_folder, 280, 400, base_resources_dir)
        all_suits.extend(suits)
        all_ranks.extend(ranks)
    return [x + y for x, y in zip(all_ranks, all_suits) if x and y]


# 定义标记颜色的HSV范围
MARK_COLORS = {
    'red': {
        'lower1': np.array([0, 150, 100]),  # HSV 红色范围1
        'upper1': np.array([10, 255, 255]),
        'lower2': np.array([170, 150, 100]),  # HSV 红色范围2（跨越色相环）
        'upper2': np.array([180, 255, 255])
    },
    'cyan': {
        'lower': np.array([80, 100, 100]),  # HSV 青色范围
        'upper': np.array([100, 255, 255])
    },
    'orange': {
        'lower': np.array([10, 150, 100]),  # HSV 橙色范围
        'upper': np.array([20, 255, 255])
    },
    'blue': {
        'lower': np.array([100, 150, 100]),  # HSV 蓝色范围
        'upper': np.array([130, 255, 255])
    },
    'yellow': {
        'lower': np.array([20, 150, 100]),  # HSV 黄色范围
        'upper': np.array([40, 255, 255])
    },
    'green': {
        'lower1': np.array([40, 150, 100]),  # HSV 绿色范围（较浅的绿色）
        'upper1': np.array([60, 255, 255]),
        'lower2': np.array([60, 150, 100]),  # HSV 绿色范围（较深的绿色）
        'upper2': np.array([80, 255, 255])
    },
    'purple': {
        'lower': np.array([130, 100, 100]),  # HSV 紫色范围
        'upper': np.array([155, 255, 255])
    }
}


def get_player_mark_color(source_image_path, player_position):
    """
    检测玩家是否有标记以及标记的颜色
    :param source_image_path: 源图片路径
    :param player_position: 玩家位置 (L1-L6)
    :return: 标记颜色名称，如果没有标记则返回None
    """
    # 从配置文件获取玩家标记位置
    player_marks = POSITION.SIX_MAX_TABLE.player_marks
    mark_positions = {pos[1]: pos[0] for pos in player_marks}

    if player_position not in mark_positions:
        return None

    try:
        # 打开图片
        img = cv2.imread(source_image_path)
        if img is None:
            print(f"无法读取图片: {source_image_path}")
            return None

        # 获取检测区域
        x, y, w, h = mark_positions[player_position]

        # 确保坐标不越界
        height, width = img.shape[:2]
        x = max(0, min(x, width - 1))
        y = max(0, min(y, height - 1))
        w = min(w, width - x)
        h = min(h, height - y)

        # 裁剪区域
        roi = img[y:y + h, x:x + w]

        # 转换到HSV颜色空间
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)

        # 检查每种颜色
        max_pixels = 0
        detected_color = None

        for color_name, ranges in MARK_COLORS.items():
            # 创建颜色掩码
            if 'lower1' in ranges and 'upper1' in ranges:
                # 处理有两个范围的颜色（如红色和绿色）
                mask1 = cv2.inRange(hsv, ranges['lower1'], ranges['upper1'])
                mask2 = cv2.inRange(hsv, ranges['lower2'], ranges['upper2'])
                mask = cv2.bitwise_or(mask1, mask2)
            else:
                # 处理只有一个范围的颜色
                mask = cv2.inRange(hsv, ranges['lower'], ranges['upper'])

            # 计算该颜色的像素数量
            pixel_count = np.sum(mask) // 255

            # 如果像素数量超过阈值且大于之前检测到的最大值
            if pixel_count > 20 and pixel_count > max_pixels:  # 将阈值从10提高到20
                max_pixels = pixel_count
                detected_color = color_name

        return detected_color

    except Exception as e:
        print(f"检测标记颜色时发生错误: {e}")
        return None


def get_all_players_marks(source_image_path, active_players):
    """
    获取所有活跃玩家的标记颜色
    :param source_image_path: 源图片路径
    :param active_players: 活跃玩家列表
    :return: 字典，键为玩家位置，值为标记颜色
    """
    marks = {}
    for player in active_players:
        color = get_player_mark_color(source_image_path, player)
        if color:
            marks[player] = color
    return marks


# 判断是否是合法的牌
def is_valid_card(cards):
    return all(len(card) == 2 and card[0] in RANKS and card[1] in SUITS for card in cards)


# 获取获胜玩家的位置 (OCR版本)
def get_ocr_winners(ocr, source_image_path, active_players):
    """
    使用OCR识别获胜玩家
    :param ocr: OCR实例
    :param source_image_path: 源图片路径
    :param active_players: 有效玩家列表
    :return: (winning_players, win_details)
             winning_players: 获胜玩家位置列表 ['L1', 'L4']
             win_details: 详细信息字典 {'L1': {'text': 'win', 'score': 0.9, 'is_win': True}}
    """
    winning_players = []
    win_details = {}

    # 从配置文件获取获胜标记位置
    player_positions = POSITION.SIX_MAX_TABLE.ocr_winners

    for active_player_position in active_players:
        for crop_params, player_position in player_positions:
            if active_player_position == player_position:
                # 裁剪图像
                cropped = crop_image(source_image_path, *crop_params)
                if not cropped:
                    continue

                # 转换为 NumPy 数组
                np_image = np.array(cropped)

                # 使用公共函数进行识别
                is_win, text, score = identify_winner_from_image(ocr, np_image)

                if is_win:
                    winning_players.append(active_player_position)

                win_details[active_player_position] = {
                    'text': text,
                    'score': score,
                    'is_win': is_win
                }

    return winning_players, win_details


# --- Template Matching for Player Names ---

PLAYER_NAME_BINARY_THRESHOLD = 128

# Server coordinates for template matching (Legacy/Template Compatibility)
TEMPLATE_PLAYER_NAME_POSITIONS = {
    'L1': (58, 434, 80, 15),
    'L2': (84, 187, 80, 15),
    'L3': (389, 127, 80, 15),
    'L4': (695, 187, 80, 15),
    'L5': (721, 434, 80, 15),
    'L6': (375, 538, 100, 15)
}


def _binarize_player_name_image(image, threshold=PLAYER_NAME_BINARY_THRESHOLD):
    """Binarize player name image for hashing."""
    gray = image.convert('L')
    return gray.point(lambda p: 255 if p > threshold else 0)


def _compute_image_hash(image):
    """Compute MD5 hash of binarized image."""
    image_bytes = image.tobytes()
    return hashlib.md5(image_bytes).hexdigest()


def match_player_name_by_position(source_image_path, position, templates_cache):
    """通过模板 hash 匹配识别指定位置的玩家名称

        使用预加载的模板 hash 字典直接查找，实现 O(1) 时间复杂度的精确匹配。

        Args:
            source_image_path: 源图片路径
            position: 玩家位置 ('L1'-'L5')
            templates_cache: 预加载的模板缓存 {position: {template_hash: account, ...}}

        Returns:
            str | None: 匹配成功返回玩家账号名，否则返回None
        """
    """Match player name at position using template hash (O(1))."""
    if position not in templates_cache or not templates_cache[position]:
        return None

    # Use specific template coordinates instead of generic OCR coordinates
    if position not in TEMPLATE_PLAYER_NAME_POSITIONS:
        return None

    # Crop
    x, y, w, h = TEMPLATE_PLAYER_NAME_POSITIONS[position]
    cropped = crop_image(source_image_path, x, y, w, h)
    if not cropped:
        return None

    # Binarize & Hash
    binary = _binarize_player_name_image(cropped)
    source_hash = _compute_image_hash(binary)

    # DEBUG
    # print(f"[DEBUG] Position {position}: Hash={source_hash}")
    # if templates_cache[position]:
    #    print(f"[DEBUG] Known Hashes for {position}: {list(templates_cache[position].keys())}")

    return templates_cache[position].get(source_hash)


def match_active_player_names(source_image_path, active_players, templates_cache):
    """Batch match player names for list of positions."""
    results = []
    for position in active_players:
        name = match_player_name_by_position(source_image_path, position, templates_cache)
        results.append(name)
    return results


def load_player_names_templates(base_resources_dir: str) -> dict:
    """Load player name template hashes into a dictionary.

    Returns:
        dict: {position: {hash: account_name}}
    """
    player_names_dir = os.path.join(base_resources_dir, 'suits_and_ranks', 'player_names')
    if not os.path.exists(player_names_dir):
        # print(f"Warning: Player names template directory not found: {player_names_dir}")
        return {}

    positions = ['L1', 'L2', 'L3', 'L4', 'L5']
    templates_cache = {}

    for position in positions:
        position_dir = os.path.join(player_names_dir, position)
        if not os.path.exists(position_dir):
            continue

        hash_to_account = {}
        for template_file in os.listdir(position_dir):
            if not template_file.lower().endswith(('.jpg', '.jpeg', '.png')):
                continue

            template_path = os.path.join(position_dir, template_file)
            try:
                with Image.open(template_path) as template_img:
                    template_hash = _compute_image_hash(template_img)

                filename = os.path.splitext(template_file)[0]
                # Filename format: name_hash or just name
                parts = filename.rsplit('_', 1)
                # Heuristic: if last part is 8 chars hex, treat as hash
                if len(parts) == 2 and len(parts[1]) == 8:
                    account = parts[0]
                else:
                    account = filename

                hash_to_account[template_hash] = account

            except Exception:
                pass

        templates_cache[position] = hash_to_account

    # DEBUG
    print(f"[DEBUG] Loaded Templates: { {k: len(v) for k, v in templates_cache.items()} }")

    return templates_cache


# --- Winner Detection (Template Based) ---


def get_winners(source_image_path, base_resources_dir='.'):
    folder_name = 'winner'
    button_threshold = 374
    winning_players = []

    # 从配置文件获取获胜标记位置
    player_positions = POSITION.SIX_MAX_TABLE.winners

    for (x, y, width, height), player_position in player_positions:
        winner__tag = process_card_part(source_image_path, x, y, width, height, folder_name, button_threshold,
                                        base_resources_dir)
        # 'g' (green/gray) likely means empty/not active. 'w' (white) ??
        # The original code: if winner__tag != 'g' and winner__tag != 'w':
        # Assuming only specific matches indicate winner.
        if winner__tag and winner__tag != 'g' and winner__tag != 'w':  # nd not winner__tag.startswith('e'):
            winning_players.append(player_position)

    return winning_players


def get_active_players(source_image_path, base_resources_dir='.'):
    """
    Identifies players who have cards (active in the hand).
    Returns a list of positions e.g., ['L1', 'L3'].
    """
    folder_name = 'has_hands'
    button_threshold = 73
    active_players = []

    # Get positions from config
    player_positions = POSITION.SIX_MAX_TABLE.has_hands

    for (x, y, width, height), player_position in player_positions:
        vh__tag = process_card_part(source_image_path, x, y, width, height, folder_name, button_threshold,
                                    base_resources_dir)
        if vh__tag == 'vhh' or vh__tag == 'hhh':
            active_players.append(player_position)

    return active_players


# --- Community Cards Detection (Template Based) ---

def get_cards(source_image_path, suit_positions, rank_positions, suit_folder, rank_folder, suit_threshold,
              rank_threshold, base_resources_dir='.'):
    suits, ranks = process_hand(source_image_path, suit_positions, rank_positions,
                                suit_folder, rank_folder, suit_threshold, rank_threshold, base_resources_dir)
    return [x + y for x, y in zip(ranks, suits) if x and y]


def get_flop_cards(source_image_path, base_resources_dir='.'):
    # Fixed coordinates from server code
    return get_cards(source_image_path,
                     POSITION.SIX_MAX_TABLE.community_card_suits[:3],
                     POSITION.SIX_MAX_TABLE.community_card_ranks[:3],
                     'community_card_suits', 'community_card_ranks', 280, 400, base_resources_dir)


def validate_cards(cards):
    """
    Validates a list of cards using is_valid_card (which checks the whole list).
    Returns the cards if valid, otherwise empty list.
    """
    if not cards:
        return []
    if is_valid_card(cards):
        return cards
    return []


# 全局缓存：存储预加载的协商模板hash
_hero_negotiation_templates_cache = {
    'negotiation_hashes': [],  # 协商区域模板的hash列表
    'confirm_hashes': [],  # 确认区域模板的hash列表
    'choice_hashes': [],  # 协商选择区域模板的hash列表
    'loaded': False  # 是否已加载
}


def _load_hero_negotiation_templates(base_resources_dir):
    """
    预加载Hero协商相关的模板hash，避免每次调用都重新计算

    Args:
        base_resources_dir: 资源根目录（应该是指向suits_and_ranks的路径）

    Returns:
        dict: 包含negotiation_hashes和confirm_hashes的字典
    """
    global _hero_negotiation_templates_cache

    # 如果已经加载过，直接返回缓存
    if _hero_negotiation_templates_cache['loaded']:
        return _hero_negotiation_templates_cache

    logger.info(f'加载协商位置的hash模板到全局缓存中===>{base_resources_dir}')

    try:
        negotiation_dir = Path(base_resources_dir) / "hero_negotiation_position"
        confirm_dir = Path(base_resources_dir) / "hero_negotiation_confirm_position"
        choice_dir = Path(base_resources_dir) / "hero_negotiation_choice_position"

        negotiation_hashes = []
        confirm_hashes = []
        choice_hashes = []

        # 加载协商区域模板
        if negotiation_dir.exists():
            print(f"[DEBUG] 加载协商模板目录: {negotiation_dir}")
            for file_path in negotiation_dir.iterdir():
                if file_path.suffix.lower() in ('.png', '.jpg', '.jpeg'):
                    try:
                        with Image.open(file_path) as template_img:
                            template_np = np.array(template_img)

                        if len(template_np.shape) == 3:
                            template_cv = cv2.cvtColor(template_np, cv2.COLOR_RGB2BGR)
                            template_gray = cv2.cvtColor(template_cv, cv2.COLOR_BGR2GRAY)
                        else:
                            template_gray = template_np

                        _, template_binary = cv2.threshold(template_gray, 128, 255, cv2.THRESH_BINARY)
                        template_hash = hashlib.md5(template_binary.tobytes()).hexdigest()[:8]
                        negotiation_hashes.append(template_hash)
                        print(f"[DEBUG] 加载协商模板: {file_path.name} -> hash={template_hash}")
                    except Exception:
                        continue
        else:
            print(f"[DEBUG] 协商模板目录不存在: {negotiation_dir}")

        # 加载确认区域模板
        if confirm_dir.exists():
            print(f"[DEBUG] 加载确认模板目录: {confirm_dir}")
            for file_path in confirm_dir.iterdir():
                if file_path.suffix.lower() in ('.png', '.jpg', '.jpeg'):
                    try:
                        with Image.open(file_path) as template_img:
                            template_np = np.array(template_img)

                        if len(template_np.shape) == 3:
                            template_cv = cv2.cvtColor(template_np, cv2.COLOR_RGB2BGR)
                            template_gray = cv2.cvtColor(template_cv, cv2.COLOR_BGR2GRAY)
                        else:
                            template_gray = template_np

                        _, template_binary = cv2.threshold(template_gray, 128, 255, cv2.THRESH_BINARY)
                        template_hash = hashlib.md5(template_binary.tobytes()).hexdigest()[:8]
                        confirm_hashes.append(template_hash)
                        print(f"[DEBUG] 加载确认模板: {file_path.name} -> hash={template_hash}")
                    except Exception:
                        continue
        else:
            print(f"[DEBUG] 确认模板目录不存在: {confirm_dir}")

        # 加载协商选择区域模板
        if choice_dir.exists():
            print(f"[DEBUG] 加载协商选择模板目录: {choice_dir}")
            for file_path in choice_dir.iterdir():
                if file_path.suffix.lower() in ('.png', '.jpg', '.jpeg'):
                    try:
                        with Image.open(file_path) as template_img:
                            template_np = np.array(template_img)

                        if len(template_np.shape) == 3:
                            template_cv = cv2.cvtColor(template_np, cv2.COLOR_RGB2BGR)
                            template_gray = cv2.cvtColor(template_cv, cv2.COLOR_BGR2GRAY)
                        else:
                            template_gray = template_np

                        _, template_binary = cv2.threshold(template_gray, 128, 255, cv2.THRESH_BINARY)
                        template_hash = hashlib.md5(template_binary.tobytes()).hexdigest()[:8]
                        choice_hashes.append(template_hash)
                        print(f"[DEBUG] 加载协商选择模板: {file_path.name} -> hash={template_hash}")
                    except Exception:
                        continue
        else:
            print(f"[DEBUG] 协商选择模板目录不存在: {choice_dir}")

        _hero_negotiation_templates_cache['negotiation_hashes'] = negotiation_hashes
        _hero_negotiation_templates_cache['confirm_hashes'] = confirm_hashes
        _hero_negotiation_templates_cache['choice_hashes'] = choice_hashes
        _hero_negotiation_templates_cache['loaded'] = True

        print(
            f"[DEBUG] 已加载Hero协商模板: negotiation_hashes={len(negotiation_hashes)}, confirm_hashes={len(confirm_hashes)}, choice_hashes={len(choice_hashes)}")

    except Exception as ex:
        print(f"[DEBUG] 加载Hero协商模板缓存失败: {ex}")
        _hero_negotiation_templates_cache['loaded'] = True  # 标记为已加载，避免重复尝试

    return _hero_negotiation_templates_cache


def is_negotiation_detected(image_object, base_resources_dir=None) -> bool:
    """
    检测Hero是否处于协商状态
    使用Hash匹配方式，根据hero_negotiation_position区域的相似度判断

    Args:
        image_object: PIL Image对象或numpy数组
        base_resources_dir: 资源根目录，如果为None则自动获取

    Returns:
        bool: 是否处于协商状态（negotiation_position 区域匹配）
    """
    try:
        from recognition.gg.constants.positions import POSITION

        # 加载模板缓存
        templates_cache = _load_hero_negotiation_templates(base_resources_dir)

        if not templates_cache['negotiation_hashes']:
            logger.debug("协商区域模板缓存为空")
            return False

        # 检查协商选择区域
        x, y, w, h = POSITION.SIX_MAX_TABLE.hero_negotiation_position
        negotiation_cropped = crop_image_from_object(image_object, x, y, w, h)
        if not negotiation_cropped:
            logger.error('检查协商选择区域 ERROR')
            return False

        try:
            # 转为 numpy array 并处理
            negotiation_np = np.array(negotiation_cropped)

            # 转换为灰度图
            if len(negotiation_np.shape) == 3:
                negotiation_cv = cv2.cvtColor(negotiation_np, cv2.COLOR_RGB2BGR)
                negotiation_gray = cv2.cvtColor(negotiation_cv, cv2.COLOR_BGR2GRAY)
            else:
                negotiation_gray = negotiation_np

            # 二值化
            _, negotiation_binary = cv2.threshold(negotiation_gray, 128, 255, cv2.THRESH_BINARY)
            # 计算 Hash (取前8位)
            negotiation_hash = hashlib.md5(negotiation_binary.tobytes()).hexdigest()[:8]

        except Exception as e:
            logger.error(f"处理协商区域hash失败: {e}")
            return False

        # 直接在缓存中查找匹配的hash
        return negotiation_hash in templates_cache['negotiation_hashes']

    except Exception as e:
        logger.error(f"is_negotiation_detected函数执行错误: {e}")
        return False


def has_negotiation_confirm_button(image_object, base_resources_dir=None) -> bool:
    """
    检测协商确认区域中是否有"是"确认按钮
    使用Hash匹配方式，根据hero_negotiation_confirm_position区域的相似度判断

    Args:
        image_object: PIL Image对象或numpy数组
        base_resources_dir: 资源根目录，如果为None则自动获取

    Returns:
        bool: 是否检测到"是"确认按钮
    """
    logger.info('检测协商确认区域中是否有"是"确认按钮=======>')
    try:
        from recognition.gg.constants.positions import POSITION

        # 加载模板缓存
        templates_cache = _load_hero_negotiation_templates(base_resources_dir)

        if not templates_cache['confirm_hashes']:
            logger.debug("协商确认区域模板缓存为空")
            return False

        # 检查确认区域
        x, y, w, h = POSITION.SIX_MAX_TABLE.hero_negotiation_confirm_position
        confirm_cropped = crop_image_from_object(image_object, x, y, w, h)
        if not confirm_cropped:
            logger.error('检查协商确认区域ERROR')
            return False

        try:
            # 转为 numpy array 并处理
            confirm_np = np.array(confirm_cropped)

            # 转换为灰度图
            if len(confirm_np.shape) == 3:
                confirm_cv = cv2.cvtColor(confirm_np, cv2.COLOR_RGB2BGR)
                confirm_gray = cv2.cvtColor(confirm_cv, cv2.COLOR_BGR2GRAY)
            else:
                confirm_gray = confirm_np

            # 二值化
            _, confirm_binary = cv2.threshold(confirm_gray, 128, 255, cv2.THRESH_BINARY)
            # 计算 Hash (取前8位)
            confirm_hash = hashlib.md5(confirm_binary.tobytes()).hexdigest()[:8]

        except Exception as e:
            logger.error(f"处理确认区域hash失败: {e}")
            return False

        # 直接在缓存中查找匹配的hash
        return confirm_hash in templates_cache['confirm_hashes']

    except Exception as e:
        logger.error(f"has_negotiation_confirm_button函数执行错误: {e}")
        return False


def has_negotiation_choice_button(image_object, base_resources_dir=None) -> bool:
    """
    检测协商选择区域中是否有选择按钮
    使用Hash匹配方式，根据hero_negotiation_choice_position区域的相似度判断

    Args:
        image_object: PIL Image对象或numpy数组
        base_resources_dir: 资源根目录，如果为None则自动获取

    Returns:
        bool: 是否检测到选择按钮
    """
    logger.info('检测协商选择区域中是否有选择按钮=======>')
    try:
        from recognition.gg.constants.positions import POSITION

        # 加载模板缓存
        templates_cache = _load_hero_negotiation_templates(base_resources_dir)

        if not templates_cache['choice_hashes']:
            logger.debug("协商选择区域模板缓存为空")
            return False

        # 检查选择区域
        x, y, w, h = POSITION.SIX_MAX_TABLE.hero_negotiation_choice_position
        choice_cropped = crop_image_from_object(image_object, x, y, w, h)
        if not choice_cropped:
            logger.error('检查协商选择区域ERROR')
            return False

        try:
            # 转为 numpy array 并处理
            choice_np = np.array(choice_cropped)

            # 转换为灰度图
            if len(choice_np.shape) == 3:
                choice_cv = cv2.cvtColor(choice_np, cv2.COLOR_RGB2BGR)
                choice_gray = cv2.cvtColor(choice_cv, cv2.COLOR_BGR2GRAY)
            else:
                choice_gray = choice_np

            # 二值化
            _, choice_binary = cv2.threshold(choice_gray, 128, 255, cv2.THRESH_BINARY)
            # 计算 Hash (取前8位)
            choice_hash = hashlib.md5(choice_binary.tobytes()).hexdigest()[:8]

        except Exception as e:
            logger.error(f"处理选择区域hash失败: {e}")
            return False

        # 直接在缓存中查找匹配的hash
        return choice_hash in templates_cache['choice_hashes']

    except Exception as e:
        logger.error(f"has_negotiation_choice_button函数执行错误: {e}")
        return False


# 保险检测相关
_hero_insurance_templates_cache = {
    'position_1_hashes': [],
    'position_2_hashes': [],
    'loaded': False
}


def _load_hero_insurance_templates(base_resources_dir):
    """
    加载保险位置的hash模板到全局缓存中（延迟加载）

    Args:
        base_resources_dir: 资源根目录（应该是指向suits_and_ranks的路径）

    Returns:
        dict: 包含所有保险hash的缓存字典
    """
    global _hero_insurance_templates_cache

    # 如果已加载，直接返回缓存
    if _hero_insurance_templates_cache['loaded']:
        return _hero_insurance_templates_cache

    try:
        # 确保资源目录是Path对象
        if isinstance(base_resources_dir, str):
            base_resources_dir = Path(base_resources_dir)

        if not base_resources_dir:
            logger.warning("无法确定资源根目录，保险hash模板加载失败")
            return _hero_insurance_templates_cache
        logger.info(f'加载保险位置的hash模板到全局缓存中===>{base_resources_dir}')

        # 加载保险位置1的hash
        position_1_dir = base_resources_dir / "hero_insurance_position_1"
        if position_1_dir.exists():
            for png_file in position_1_dir.glob("*.png"):
                try:
                    template_img = cv2.imread(str(png_file), cv2.IMREAD_GRAYSCALE)
                    if template_img is not None:
                        _, binary = cv2.threshold(template_img, 127, 255, cv2.THRESH_BINARY)
                        img_hash = hashlib.md5(binary.tobytes()).hexdigest()
                        _hero_insurance_templates_cache['position_1_hashes'].append(img_hash)
                        logger.debug(f"加载保险位置1模板: {png_file.name} - hash: {img_hash[:16]}")
                except Exception as e:
                    logger.warning(f"处理保险位置1模板 {png_file.name} 时出错: {e}")

        # 加载保险位置2的hash
        position_2_dir = base_resources_dir / "hero_insurance_position_2"
        if position_2_dir.exists():
            for png_file in position_2_dir.glob("*.png"):
                try:
                    template_img = cv2.imread(str(png_file), cv2.IMREAD_GRAYSCALE)
                    if template_img is not None:
                        _, binary = cv2.threshold(template_img, 127, 255, cv2.THRESH_BINARY)
                        img_hash = hashlib.md5(binary.tobytes()).hexdigest()
                        _hero_insurance_templates_cache['position_2_hashes'].append(img_hash)
                        logger.debug(f"加载保险位置2模板: {png_file.name} - hash: {img_hash[:16]}")
                except Exception as e:
                    logger.warning(f"处理保险位置2模板 {png_file.name} 时出错: {e}")

        _hero_insurance_templates_cache['loaded'] = True
        logger.info(
            f"保险hash模板加载完成: 位置1({len(_hero_insurance_templates_cache['position_1_hashes'])}个), 位置2({len(_hero_insurance_templates_cache['position_2_hashes'])}个)")

    except Exception as e:
        logger.error(f"加载保险hash模板时出错: {e}")

    return _hero_insurance_templates_cache


def is_insurance_position_1(image_object, base_resources_dir):
    """
    检测保险位置1（位置1优先）

    Args:
        image_object: PIL Image对象或numpy数组
        base_resources_dir: 资源根目录（指向suits_and_ranks的路径）

    Returns:
        bool: 如果检测到保险位置1返回True，否则返回False
    """
    try:
        # 转换为numpy数组
        if isinstance(image_object, Image.Image):
            image_np = np.array(image_object)
        else:
            image_np = image_object

        if image_np is None or image_np.size == 0:
            return False

        # 加载模板
        templates_cache = _load_hero_insurance_templates(base_resources_dir)
        if not templates_cache['position_1_hashes']:
            logger.warning("保险位置1没有加载任何hash模板")
            return False

        # 从six_max_table获取保险位置1坐标
        insurance_pos = POSITION.SIX_MAX_TABLE.hero_insurance_position_1
        cropped = image_np[insurance_pos[1]:insurance_pos[1] + insurance_pos[3],
                  insurance_pos[0]:insurance_pos[0] + insurance_pos[2]]

        if cropped.size == 0:
            return False

        # 转换为灰度图并二值化
        if len(cropped.shape) == 3:
            gray = cv2.cvtColor(cropped, cv2.COLOR_BGR2GRAY)
        else:
            gray = cropped

        _, binary = cv2.threshold(gray, 128, 255, cv2.THRESH_BINARY)
        img_hash = hashlib.md5(binary.tobytes()).hexdigest()

        # 直接在缓存中查找匹配的hash
        return img_hash in templates_cache['position_1_hashes']

    except Exception as e:
        logger.error(f"is_insurance_position_1函数执行错误: {e}")
        return False


def is_insurance_position_2(image_object, base_resources_dir):
    """
    检测保险位置2（位置2备选）

    Args:
        image_object: PIL Image对象或numpy数组
        base_resources_dir: 资源根目录（指向suits_and_ranks的路径）

    Returns:
        bool: 如果检测到保险位置2返回True，否则返回False
    """
    try:
        # 转换为numpy数组
        if isinstance(image_object, Image.Image):
            image_np = np.array(image_object)
        else:
            image_np = image_object

        if image_np is None or image_np.size == 0:
            return False

        # 加载模板
        templates_cache = _load_hero_insurance_templates(base_resources_dir)
        if not templates_cache['position_2_hashes']:
            logger.warning("保险位置2没有加载任何hash模板")
            return False

        # 从six_max_table获取保险位置2坐标
        insurance_pos = POSITION.SIX_MAX_TABLE.hero_insurance_position_2
        cropped = image_np[insurance_pos[1]:insurance_pos[1] + insurance_pos[3],
                  insurance_pos[0]:insurance_pos[0] + insurance_pos[2]]

        if cropped.size == 0:
            return False

        # 转换为灰度图并二值化
        if len(cropped.shape) == 3:
            gray = cv2.cvtColor(cropped, cv2.COLOR_BGR2GRAY)
        else:
            gray = cropped

        _, binary = cv2.threshold(gray, 128, 255, cv2.THRESH_BINARY)
        img_hash = hashlib.md5(binary.tobytes()).hexdigest()

        # 直接在缓存中查找匹配的hash
        return img_hash in templates_cache['position_2_hashes']

    except Exception as e:
        logger.error(f"is_insurance_position_2函数执行错误: {e}")
        return False


def is_insurance_position_0(ocr,image_object):
    """
    检测保险位置0（使用OCR识别 '10s'）

    Args:
        ocr: OCR实例
        image_object: PIL Image对象或numpy数组

    Returns:
        bool: 如果检测到'10s'返回True，否则返回False
    """
    try:
        # 从six_max_table获取保险位置0坐标
        insurance_pos = POSITION.SIX_MAX_TABLE.hero_insurance_position_0

        # 裁剪区域
        cropped = crop_image_from_object(image_object, *insurance_pos)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到"10s"
        if ocr_result and ocr_result['text']:
            text = ocr_result['text']
            # logger.info(f"保险位置0识别结果: {text}")
            if '10s' in text.lower():
                return True

        return False

    except Exception as e:
        logger.error(f"is_insurance_position_0函数执行错误: {e}")
        return False


def is_hero_negotiation(image_object, base_resources_dir=None):
    """
    检测Hero是否处于协商状态，以及是否需要点击"是"确认按钮或选择按钮

    Args:
        image_object: PIL Image对象或numpy数组
        base_resources_dir: 资源根目录，如果为None则自动获取

    Returns:
        tuple: (is_negotiation, has_confirm_button, has_choice_button)
            - is_negotiation: 是否处于协商状态（需要同时满足negotiation_position匹配，且confirm或choice其中之一匹配）
            - has_confirm_button: 是否检测到"是"确认按钮
            - has_choice_button: 是否检测到选择按钮
    """
    is_negotiation = is_negotiation_detected(image_object, base_resources_dir)
    has_confirm = has_negotiation_confirm_button(image_object, base_resources_dir) if is_negotiation else False
    has_choice = has_negotiation_choice_button(image_object, base_resources_dir) if is_negotiation else False
    return is_negotiation, has_confirm, has_choice



#          4.8 修复BUG：高亮牌花色会识别成白色，暂时将阈值从300改成280，然后把community_card_suits文件夹里面的binary_white.jpg删掉          #
#          4.9 修复BUG：高亮牌花色会识别成白色，暂时将阈值从300改成280，然后把left_hand_suits和right_hand_suits文件夹里面的binary_white.jpg删掉          #
#          4.14 修复BUG：1. 是否Hero行动正向识别会受到高光干扰，改成反向识别，只要不是识别为g，就返回True          #
#          4.14 修复BUG：2. 获取有效玩家时，如果Hero手牌高光，修改阈值从180到150，然后把has_hands文件夹里面的binary_white.jpg删掉          #
#          4.14 修复BUG：3. 增加remove_chars_before_first_digit，以移除cnocr返回结果中数字前面的非数字字符          #
#          4.15 修复BUG：1. remove_non_chinese，以处理全押          #
#          4.16 增加功能：1. 增加识别有效玩家名字的函数get_active_player_names，但由于使用easyocr，响应时间偏长          #
#          4.16 增加功能：2. 增加识别合法牌的函数is_valid_card 3. 增加检查识别结果是否都是gg的函数check_all_gg          #
#          4.19 修改参数：1. get_number_from_cnocr阈值从0.2改为0.1          #

# from PIL import Image
# import time
# from pathlib import Path
# import numpy as np
# from cnocr import CnOcr
# import cv2
# import re
# from easyocr import easyocr
#
# # 导入位置配置
# from gg.constants.positions import POSITION

# 定义牌面和花色
# RANKS = '23456789TJQKA'
# SUITS = 'shdc'

# 初始化OCR阅读器（仅启用英文模型+GPU加速）
if 'reader' not in globals():
    reader = easyocr.Reader(
        lang_list=['en'],  # 英文模型包含数字字符集[3](@ref)
        gpu=True,  # 启用GPU加速[6](@ref)
        model_storage_directory='model_cache'  # 可选模型缓存目录
    )


def get_result_from_easyocr(image):
    return reader.readtext(image, detail=0, paragraph=False, text_threshold=0.5)


def get_text_from_easyocr(lst):
    return lst[0] if lst else None


# 将cnocr的结果解析成字符串
def get_text_from_cnocr(result):
    # 移除 text 前面的非数字字符
    window_title = result['text']
    score = result['score']
    ## window_title去除空格
    if window_title:
        window_title = window_title.replace(' ', '')
        ## 白色德扑37-$0.01/$0.02，只保留横杠前面的数字序号
        import re
        # 提取第一个数字作为桌号
        match = re.search(r'\d+', window_title)
        if match:
            window_title = match.group()
        # 如果没有数字，保持原始标题（已去除空格）
    return window_title
    # threshold = 0.2
    #
    # # 如果置信度大于阈值，则返回text；否则，返回None
    # if score > threshold:
    #     return window_title
    # else:
    #     return None


# 获取转牌
def get_turn_card(source_image_path, base_resources_dir='.'):
    return get_cards(source_image_path,
                     POSITION.SIX_MAX_TABLE.community_card_suits[3:4],
                     POSITION.SIX_MAX_TABLE.community_card_ranks[3:4],
                     'community_card_suits', 'community_card_ranks', 280, 400, base_resources_dir)


# 获取河牌
def get_river_card(source_image_path, base_resources_dir='.'):
    return get_cards(source_image_path,
                     POSITION.SIX_MAX_TABLE.community_card_suits[4:5],
                     POSITION.SIX_MAX_TABLE.community_card_ranks[4:5],
                     'community_card_suits', 'community_card_ranks', 280, 400, base_resources_dir)


def _verify_card_position(source_image_path, checkpoint_position, card_name):
    """
    验证指定位置的牌是否已完全发出的基础函数

    Args:
        source_image_path: 源图片路径
        checkpoint_position: 检查点位置元组 (x, y, w, h)
        card_name: 牌的名称，用于错误日志

    Returns:
        bool: True表示牌已发完整，False表示牌可能在发牌过程中
    """
    try:
        from PIL import Image
        import numpy as np

        # 裁剪检查区域
        with Image.open(source_image_path) as img:
            x, y, w, h = checkpoint_position
            cropped = img.crop((x, y, x + w, y + h))

        # 转换为灰度图
        gray_array = np.array(cropped.convert('L'))

        # 计算白色像素占比（阈值200）
        white_pixels = np.sum(gray_array > 200)
        total_pixels = gray_array.size
        white_ratio = white_pixels / total_pixels

        print(f"{card_name}位置检查结果: {white_ratio:.2%}")

        # 如果白色像素占比超过50%，认为牌已发完整
        return bool(white_ratio > 0.4)

    except Exception as e:
        print(f"验证{card_name}位置时出错: {str(e)}")
        return True  # 出错时默认返回True，避免阻塞流程


def verify_flop_card_position(source_image_path):
    """
    验证翻牌圈最后一张牌是否已完全发出

    Args:
        source_image_path: 源图片路径

    Returns:
        bool: True表示最后一张翻牌已发完整，False表示牌可能在发牌过程中
    """
    from recognition.gg.constants.positions.six_max_table import SIX_MAX_TABLE as POSITION
    return _verify_card_position(source_image_path, POSITION.card_2_checkpoint, "翻牌")


def verify_turn_card_position(source_image_path):
    """
    验证转牌是否已完全发出

    Args:
        source_image_path: 源图片路径

    Returns:
        bool: True表示转牌已发完整，False表示牌可能在发牌过程中
    """
    from recognition.gg.constants.positions.six_max_table import SIX_MAX_TABLE as POSITION
    return _verify_card_position(source_image_path, POSITION.card_3_checkpoint, "转牌")


def verify_river_card_position(source_image_path):
    """
    验证河牌是否已完全发出

    Args:
        source_image_path: 源图片路径

    Returns:
        bool: True表示河牌已发完整，False表示牌可能在发牌过程中
    """
    from recognition.gg.constants.positions.six_max_table import SIX_MAX_TABLE as POSITION
    return _verify_card_position(source_image_path, POSITION.card_4_checkpoint, "河牌")


def _verify_rabbit_card_position(source_image_path, checkpoint_position, card_name):
    """
    验证指定位置是否为兔子牌的基础函数
    通过检测特定的灰色来判断兔子牌，类似于get_player_mark_color的方法

    兔子牌特征：检查点区域为特定的灰色
    正常牌特征：检查点区域为白色
    无牌特征：检查点区域为深色桌面背景

    Args:
        source_image_path: 源图片路径
        checkpoint_position: 检查点位置元组 (x, y, w, h)
        card_name: 牌的名称，用于错误日志

    Returns:
        bool: True表示是兔子牌，False表示不是兔子牌
    """
    try:
        import cv2
        import numpy as np

        # 读取图片
        img = cv2.imread(source_image_path)
        if img is None:
            print(f"无法读取图片: {source_image_path}")
            return False

        # 获取检测区域（不调整坐标，保持原始位置）
        x, y, w, h = checkpoint_position

        # 裁剪区域
        roi = img[y:y + h, x:x + w]

        # 转换到HSV颜色空间
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)

        # 计算平均HSV值
        mean_h = np.mean(hsv[:, :, 0])
        mean_s = np.mean(hsv[:, :, 1])
        mean_v = np.mean(hsv[:, :, 2])

        # 转换到RGB获取平均颜色
        rgb = cv2.cvtColor(roi, cv2.COLOR_BGR2RGB)
        mean_r = np.mean(rgb[:, :, 0])
        mean_g = np.mean(rgb[:, :, 1])
        mean_b = np.mean(rgb[:, :, 2])

        print(f"{card_name}颜色检查结果:")
        print(f"  HSV: H={mean_h:.1f}, S={mean_s:.1f}, V={mean_v:.1f}")
        print(f"  RGB: R={mean_r:.1f}, G={mean_g:.1f}, B={mean_b:.1f}")

        # 根据实际测试结果，兔子牌的颜色特征是：
        # HSV: H=80.7, S=113.5, V=38.9 (偏绿色的深色)
        # RGB: R=21.6, G=38.8, B=33.4

        # 定义兔子牌的颜色范围（基于实际测试数据）
        rabbit_color_ranges = {
            'lower': np.array([70, 80, 20]),  # HSV 兔子牌颜色范围下限
            'upper': np.array([90, 150, 60])  # HSV 兔子牌颜色范围上限
        }

        # 创建兔子牌颜色掩码
        mask = cv2.inRange(hsv, rabbit_color_ranges['lower'], rabbit_color_ranges['upper'])
        rabbit_pixel_count = np.sum(mask) // 255
        total_pixels = roi.shape[0] * roi.shape[1]
        rabbit_ratio = rabbit_pixel_count / total_pixels if total_pixels > 0 else 0

        print(f"  兔子牌颜色像素占比: {rabbit_ratio:.2%}")

        # 兔子牌判断条件（基于实际测试数据）：
        # 1. 色相在绿色范围 (70-90)
        # 2. 饱和度中等 (80-150)
        # 3. 亮度较低 (20-60)
        # 4. 兔子牌颜色像素占比要足够高 (> 50%)
        is_rabbit_card = (
                rabbit_ratio > 0.5 and  # 兔子牌颜色像素占主导
                70 <= mean_h <= 90 and  # 色相在绿色范围
                80 <= mean_s <= 150 and  # 饱和度中等
                20 <= mean_v <= 60  # 亮度较低
        )

        # 输出判断结果
        if is_rabbit_card:
            print(f"  -> 判断为兔子牌（偏绿色深色背景）")
        elif mean_v > 150:
            print(f"  -> 判断为正常牌（亮色背景）")
        elif mean_v < 20:
            print(f"  -> 判断为无牌（深色桌面背景）")
        else:
            print(f"  -> 判断为其他情况（可能是边界情况）")
        if is_rabbit_card:
            return True
        else:
            return False

    except Exception as e:
        print(f"检测{card_name}兔子牌颜色时发生错误: {e}")
        return False


def verify_turn_rabbit_card_position(source_image_path):
    """
    验证转牌位置是否为兔子牌

    Args:
        source_image_path: 源图片路径

    Returns:
        bool: True表示是兔子牌，False表示不是兔子牌
    """
    from recognition.gg.constants.positions.six_max_table import SIX_MAX_TABLE as POSITION
    return _verify_rabbit_card_position(source_image_path, POSITION.card_3_rabbit_checkpoint, "转牌")


def verify_river_rabbit_card_position(source_image_path):
    """
    验证河牌位置是否为兔子牌

    Args:
        source_image_path: 源图片路径

    Returns:
        bool: True表示是兔子牌，False表示不是兔子牌
    """
    from recognition.gg.constants.positions.six_max_table import SIX_MAX_TABLE as POSITION
    return _verify_rabbit_card_position(source_image_path, POSITION.card_4_rabbit_checkpoint, "河牌")


# 检查公共牌是否发完整
def check_card_fully_dealt(source_image_path, checkpoint_position):
    """
    检查公共牌是否发完整（通过检查点的白色像素占比）

    Args:
        source_image_path: 源图片路径
        checkpoint_position: 检查点位置，格式为 (x, y, width, height)

    Returns:
        bool: True表示牌已发完整，False表示牌未发完整或正在发牌中
    """
    try:
        # 裁剪检查区域
        cropped = crop_image(source_image_path, *checkpoint_position)
        if not cropped:
            return False

        # 转换为灰度图
        gray_array = np.array(cropped.convert('L'))

        # 计算白色像素占比（阈值设为200以确保是较亮的像素）
        white_threshold = 200
        total_pixels = gray_array.size
        white_pixels = np.sum(gray_array > white_threshold)
        white_ratio = white_pixels / total_pixels

        # 如果白色像素占比超过50%，认为牌已发完整
        return white_ratio > 0.5

    except Exception as e:
        print(f"检查公共牌发牌完整性时发生错误: {e}")
        return False


# 检查所有公共牌是否发完整
def check_all_community_cards_fully_dealt(source_image_path):
    """
    检查所有公共牌是否发完整

    Args:
        source_image_path: 源图片路径

    Returns:
        dict: 包含每张牌的发牌状态的字典
    """
    # 从配置文件获取检查点位置
    card_2_checkpoint = POSITION.SIX_MAX_TABLE.card_2_checkpoint
    card_3_checkpoint = POSITION.SIX_MAX_TABLE.card_3_checkpoint
    card_4_checkpoint = POSITION.SIX_MAX_TABLE.card_4_checkpoint
    card_3_rabbit_checkpoint = POSITION.SIX_MAX_TABLE.card_3_rabbit_checkpoint
    card_4_rabbit_checkpoint = POSITION.SIX_MAX_TABLE.card_4_rabbit_checkpoint

    # 检查每个检查点
    results = {
        'card_2': check_card_fully_dealt(source_image_path, card_2_checkpoint),
        'card_3': check_card_fully_dealt(source_image_path, card_3_checkpoint),
        'card_4': check_card_fully_dealt(source_image_path, card_4_checkpoint),
        'card_3_rabbit': verify_turn_rabbit_card_position(source_image_path),
        'card_4_rabbit': verify_river_rabbit_card_position(source_image_path)
    }

    return results


# 判断Hero手牌是否处于高亮状态
def is_hero_hand_highlighted(source_image_path):
    """
    通过检测左侧边缘区域的亮度和颜色来判断Hero手牌是否处于高亮状态。
    高亮状态下OCR识别容易出错（如QQ识别成9Q）。

    判断依据：高亮时牌面边缘亮度升高且呈现暖色调（R > B）
    - 正常：左边缘灰度~64, R-B≈0（中性灰）
    - 高亮：左边缘灰度~75-90, R-B>+16（暖色调）
    - 遮挡：左边缘灰度~100+, R-B≈0（中性灰，不误判）

    Args:
        source_image_path: 源图片路径

    Returns:
        bool: True表示手牌高亮，False表示正常
    """
    try:
        with Image.open(source_image_path) as img:

            # 1. 检查是否有手牌（整体区域亮度>100）
            ox, oy, ow, oh = 364, 451, 125, 58
            overall_gray = np.mean(np.array(img.crop((ox, oy, ox + ow, oy + oh)).convert('L')))
            if overall_gray <= 100:
                return False

            # 2. 检测左侧边缘的灰度和RGB
            lx, ly, lw, lh = 359, 463, 13, 46
            left_crop = img.crop((lx, ly, lx + lw, ly + lh))
            left_edge_gray = np.mean(np.array(left_crop.convert('L')))
            left_rgb = np.array(left_crop)
            left_r = np.mean(left_rgb[:, :, 0])
            left_b = np.mean(left_rgb[:, :, 2])
            r_b_diff = left_r - left_b

            # 3. 高亮判定：边缘亮度升高(>70) 且 有暖色调(R-B>10)
            is_highlighted = left_edge_gray > 70 and r_b_diff > 10

            if is_highlighted:
                print(f"Hero手牌高亮检测: 左边缘灰度={left_edge_gray:.1f}, R-B差={r_b_diff:+.1f}, 判定为高亮")

            return is_highlighted

    except Exception as e:
        print(f"检测Hero手牌高亮时发生错误: {e}")
        return False


#

# 根据有效玩家位置和按钮位置，得到有效玩家的位置
def get_relative_positions(player_positions, button_position):
    positions = ['SB', 'BB', 'UTG', 'MP', 'CO', 'BTN']
    button_index = player_positions.index(button_position)
    result = []
    for i in range(len(player_positions)):
        # 计算相对于 button_index 的偏移量
        offset = (i - button_index) % len(player_positions)
        # 从 'BTN' 位置开始循环分配位置
        result.append(positions[(len(positions) - 1 + offset) % len(positions)])

    return result


# 获取有效玩家相关信息，并按相对位置输出
def get_active_players_info(relative_positions, active_players, active_player_stacks, active_player_bets):
    positions = ['SB', 'BB', 'UTG', 'MP', 'CO', 'BTN']
    # 创建一个映射，将 active_players 中的元素映射到 relative_positions 中对应的值
    mapping = dict(zip(active_players, relative_positions))
    # 置换 active_players 中的元素
    new_active_players = [mapping.get(player) for player in active_players]

    # 创建一个字典，用于存储每个位置对应的玩家信息
    player_info = {}
    for i, pos in enumerate(new_active_players):
        player_info[pos] = (active_player_stacks[i], active_player_bets[i])

    # 按照 positions 的顺序重新排序
    sorted_active_players = []
    sorted_active_player_stacks = []
    sorted_active_player_bets = []
    for pos in positions:
        if pos in player_info:
            sorted_active_players.append(pos)
            stack, bet = player_info[pos]
            sorted_active_player_stacks.append(stack)
            sorted_active_player_bets.append(bet)

    return sorted_active_players, sorted_active_player_stacks, sorted_active_player_bets


# 获取是否Hero行动中
def is_hero_action(source_image_path, base_resources_dir='.')-> bool:
    """
    判断是否为Hero行动阶段
    逻辑：检查指定区域 (70, 67, 10, 10) 的红色占比是否超过 50%
    """
    try:
        img = cv2.imread(source_image_path)
        if img is None:
            return False
        return is_hero_action_by_image(img)
    except Exception as e:
        print(f"is_hero_action 发生错误: {e}")
        return False


def is_hero_action_by_image(image_object)-> bool:
    """
    通过图片对象判断是否为Hero行动阶段
    """
    try:
        # 定义检测区域
        x, y, w, h = 70, 67, 10, 10

        # 获取裁剪区域并提取通道
        if hasattr(image_object, 'crop'):  # PIL Image
            cropped = image_object.crop((x, y, x + w, y + h))
            img_np = np.array(cropped)
            # PIL 为 RGB 格式
            if img_np.shape[2] >= 3:
                r, g, b = img_np[:, :, 0], img_np[:, :, 1], img_np[:, :, 2]
            else:
                return False
        else:  # numpy array
            # 确保不越界
            img_h, img_w = image_object.shape[:2]
            if x + w > img_w or y + h > img_h:
                return False
            cropped = image_object[y:y + h, x:x + w]
            # OpenCV 默认为 BGR 格式
            if len(cropped.shape) == 3:
                b, g, r = cv2.split(cropped)
            else:
                return False

        # 转换为浮点数进行比较，避免溢出，并参考 check_red_channel 逻辑
        r_f = r.astype(float)
        g_f = g.astype(float)
        b_f = b.astype(float)

        # 红色判定条件：红色值 > 100 且 显著高于蓝绿通道 (1.5倍)
        red_mask = (r_f > 100) & (r_f > b_f * 1.5) & (r_f > g_f * 1.5)

        # 计算红色像素占比
        red_ratio = np.mean(red_mask)

        # logger.debug(f"[Hero行动检测] 区域: ({x}, {y}, {w}, {h}), 红色占比: {red_ratio:.4f}")
        return bool(red_ratio > 0.5)

    except Exception as e:
        print(f"is_hero_action_by_image 发生错误: {e}")
        return False


# 获取是否等待盲注阶段
def is_waiting_blinds(ocr, source_image_path):
    # 定义等待盲注区域位置及大小
    crop_params =  POSITION.SIX_MAX_TABLE.waiting_blinds # 等待盲注

    # 裁剪图像
    cropped = crop_image(source_image_path, *crop_params)
    # 转换为 NumPy 数组
    np_image = np.array(cropped)
    # 进行 OCR 识别
    ocr_result = get_result_from_cnocr(ocr, np_image)

    # 判断是否检测到"等待盲注"
    if ocr_result and ocr_result['text']:
        text = ocr_result['text']
        text_compact = text.lower().replace(" ", "")
        # 判断文本中是否包含"等待盲注"字样
        if (
            '等待盲注' in text
            or '等待' in text
            or '盲注' in text
            or '等盲' in text
            or 'waitforblinds' in text_compact
        ):
            return True

    return False

def preprocess_for_ocr(image, brightness_boost=50, dark_threshold=55, bigger=True, fx=1,fy=1):
    """
    OCR预处理 - 低于阈值的完全变黑，高于阈值的提亮

    Args:
        image: BGR格式的OpenCV图像
        brightness_boost: 亮度提升值 (0-255)，默认60
        dark_threshold: 黑色阈值，低于此值完全变黑(0)，高于此值提亮

    Returns:
        预处理后的图像（灰度+放大+阈值处理）
    """
    # 1 转灰度
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # 2 放大 (HUD字体很小，放大效果明显)
    if bigger:
        gray = cv2.resize(gray, None, fx=fx, fy=fy, interpolation=cv2.INTER_LINEAR)

    # 3 阈值处理：低于dark_threshold完全变黑(0)，高于的提亮
    # 效果：背景更黑，文字更亮，对比度增强
    enhanced = np.where(gray > dark_threshold,
                        np.clip(gray + brightness_boost, 0, 255),
                        0).astype(np.uint8)

    return enhanced

# 获取有效玩家的后手筹码量
def get_active_player_stacks(ocr, source_image_path, active_players):
    active_player_stacks = []

    # 从配置文件获取筹码位置
    player_positions = POSITION.SIX_MAX_TABLE.player_stacks

    for active_player_position in active_players:
        for crop_params, player_position in player_positions:
            if active_player_position == player_position:
                # 裁剪图像
                cropped = crop_image(source_image_path, *crop_params)
                # 转换为 NumPy 数组
                np_image = np.array(cropped)
                processed = preprocess_for_ocr(np_image, 
                                               brightness_boost=45, 
                                               dark_threshold=60, 
                                               bigger=True, fx=2.4, fy=2.5)

                # 进行 OCR 识别
                ocr_result = get_result_from_cnocr(ocr, processed)
                # save_crop_image(np_image)
                # print(ocr_result)
                # save_crop_image(processed)
                
                # 提取数字
                active_player_stacks.append(get_number_from_cnocr(ocr_result))
    # print("-------Stacks: ",active_player_stacks)
    return active_player_stacks


# 获取有效玩家的下注
def get_active_player_bets(ocr, source_image_path, active_players):
    active_player_bets = []

    # 从配置文件获取下注位置
    player_positions = POSITION.SIX_MAX_TABLE.player_bets

    for active_player_position in active_players:
        for crop_params, player_position in player_positions:
            if active_player_position == player_position:
                # 裁剪图像
                cropped = crop_image(source_image_path, *crop_params)
                # 转换为 NumPy 数组
                np_image = np.array(cropped)
                processed = preprocess_for_ocr(np_image,
                                               brightness_boost=10,
                                               dark_threshold=85,
                                               bigger=True, fx=2, fy=2)
                # 进行 OCR 识别
                ocr_result = get_result_from_cnocr(ocr, processed)
                # print("-------Bets: ",ocr_result)
                # save_crop_image(processed)
                # 提取数字
                active_player_bets.append(get_number_from_cnocr(ocr_result))

    return active_player_bets


# 获取有效玩家的玩家名 (EasyOCR版本)
def get_active_player_names(source_image_path, active_players):
    active_player_names = []

    # 从配置文件获取玩家名位置
    player_positions = POSITION.SIX_MAX_TABLE.player_names

    for active_player_position in active_players:
        for crop_params, player_position in player_positions:
            if active_player_position == player_position:
                # 裁剪图像
                cropped = crop_image(source_image_path, *crop_params)
                # 转换为 NumPy 数组
                np_image = np.array(cropped)
                # 进行 OCR 识别
                ocr_result = get_result_from_easyocr(np_image)
                # 提取数字
                active_player_names.append(get_text_from_easyocr(ocr_result))

    return active_player_names


# 是否识别元素都是gg
def check_all_gg(lst):
    return all(element == 'gg' for element in lst)


# 根据输入位置列表，获取符合的切图列表
def get_images_by_params(source_image_path, params_list):
    """
    根据参数列表获取切图列表
    :param source_image_path: 源图片路径
    :param params_list: 参数列表，每个元素为 (x, y, width, height)
    :return: 切图列表
    """
    images = []
    for params in params_list:
        x, y, width, height = params
        image = crop_and_binarize_image(source_image_path, x, y, width, height)
        images.append(image)
    return images


def get_window_title_by_match(source_image_path, base_resources_dir='.'):
    """
    使用模板匹配方式获取窗口标题
    类似 get_turn_card 的实现方式，通过像素比较找到最相似的模板

    如果二值化后白色像素占比为0（图片太暗），返回 None

    :param source_image_path: 源图片路径
    :param base_resources_dir: 资源目录 (suits_and_ranks 目录)
    :return: 匹配到的窗口标题文本，如 "11" 或 "100"，匹配失败返回 None
    """
    # 从配置文件获取窗口标题区域位置及大小
    crop_params = POSITION.SIX_MAX_TABLE.window_title_position
    x, y, width, height = crop_params

    # 裁剪并二值化
    source_image = crop_and_binarize_image(source_image_path, x, y, width, height, threshold=90)
    if not source_image:
        return None

    # 检查白色像素占比，如果为0则认为图片太暗，无法匹配
    arr = np.array(source_image)
    white_pixels = np.sum(arr > 90)
    total_pixels = arr.size
    white_ratio = white_pixels / total_pixels if total_pixels > 0 else 0

    if white_ratio < 0.05:
        # 白色像素为0，返回 None（可由调用方决定是否 fallback 到 OCR）
        return None

    # 检查模板目录是否存在
    folder = check_folder_exists(base_resources_dir, 'window_titles')
    if not folder:
        return None

    # 与模板进行比较，找到最相似的模板
    max_same_count, most_similar_image_path = get_most_similar_image(source_image, folder)

    # 阈值：基于图像尺寸 (23x14 = 322 像素)，相似度需要足够高
    threshold = 280

    if most_similar_image_path and max_same_count > threshold:
        # 从文件名提取标题文本
        # 文件名格式: binary_{title}.jpg 或 binary_{title}_{variant}.jpg
        filename = most_similar_image_path.stem  # e.g., "binary_11" 或 "binary_11_2"
        if filename.startswith('binary_'):
            title = filename[7:]  # 去掉 "binary_" 前缀
            # 如果有变体后缀（如 _2, _3），去掉它
            parts = title.rsplit('_', 1)
            if len(parts) == 2 and parts[1].isdigit():
                title = parts[0]
            return title

    return None

# 检测是否存在"等待更换牌桌"按钮
def is_waiting_change_table(ocr, source_image_path):
    """
    检测是否存在"等待更换牌桌"按钮
    :param ocr: OCR实例
    :param source_image_path: 源图片路径
    :return: True表示存在等待更换牌桌按钮，False表示不存在
    """
    try:
        # 从配置文件获取等待更换牌桌按钮位置
        crop_params = POSITION.SIX_MAX_TABLE.wait_change_table_checkpoint

        # 裁剪按钮区域
        cropped = crop_image(source_image_path, *crop_params)
        if not cropped:
            return False

        # 转换为 NumPy 数组进行OCR
        np_image = np.array(cropped)
        ocr_result = get_result_from_cnocr(ocr, np_image)

        # 判断是否检测到"等待更换牌桌"相关文字
        if ocr_result and ocr_result['text']:
            text = ocr_result['text']
            text_compact = text.lower().replace(" ", "")
            # 检查是否包含相关关键词
            keywords = ['更换牌桌', '更换', '牌桌']
            if any(keyword in text for keyword in keywords) or 'movetable' in text_compact:
                return True

        return False

    except Exception as e:
        print(f"检测'等待更换牌桌'按钮时发生错误: {e}")
        return False

def is_raise_button_available(image):
    """
    判断加注按钮是否可用（基于像素相似度，阈值99%）

    Args:
        image: 图片路径(str)或numpy数组或PIL Image

    Returns:
        bool: True表示加注按钮存在，False表示不存在
    """
    import os
    import cv2
    import numpy as np
    from PIL import Image
    from pathlib import Path

    from recognition.gg.constants.positions import POSITION

    # 相似度阈值
    SIMILARITY_THRESHOLD = 95.0
    VALID_RAISE_BUTTON_HASH = [
        "012d226f", "a8d01310", "fbf798c9", "7b007e65", "9a8fa8db"
    ]

    # 模板目录
    from recognition.context.context import context
    base_resources_dir = context.ggconf.base_resources_dir
    TEMPLATE_DIR = os.path.join(base_resources_dir, 'suits_and_ranks', 'hero_raise_check_button')

    # 二值化阈值
    BINARY_THRESHOLD = 128

    def count_same_pixels(img1, img2):
        """计算两个二值化图片的相同像素个数"""
        if img1.size != img2.size:
            return 0
        arr1 = np.where(np.array(img1) > 10, 255, 0)
        arr2 = np.where(np.array(img2) > 10, 255, 0)
        return int(np.sum(arr1 == arr2))

    try:
        x, y, w, h = POSITION.SIX_MAX_TABLE.hero_raise_check_button  # (200, 754, 21, 22)

        # 如果是字符串路径，读取图片
        if isinstance(image, str):
            img = cv2.imread(image)
            if img is None:
                return False
        elif isinstance(image, Image.Image):
            # PIL Image -> numpy array
            img = np.array(image)
            # 确保是 BGR 格式（OpenCV 格式）
            if len(img.shape) == 3 and img.shape[2] == 3:
                img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        else:
            img = image

        # 检查图像尺寸是否足够
        if img.shape[0] < y + h or img.shape[1] < x + w:
            return False

        # 裁剪区域并二值化
        cropped_bgr = img[y:y+h, x:x+w]
        cropped_rgb = cv2.cvtColor(cropped_bgr, cv2.COLOR_BGR2RGB)
        cropped_pil = Image.fromarray(cropped_rgb)
        gray = cropped_pil.convert('L')
        binary = gray.point(lambda p: 255 if p > BINARY_THRESHOLD else 0)

        total_pixels = w * h

        # 遍历模板目录，计算相似度
        template_dir = Path(TEMPLATE_DIR)
        if not template_dir.exists():
            print(f"加注按钮模板目录不存在: {template_dir}")
            return False

        best_similarity = 0.0

        for template_path in template_dir.iterdir():
            if not template_path.is_file() or template_path.suffix.lower() not in ('.png', '.jpg', '.jpeg'):
                continue

            try:
                with Image.open(template_path) as _template_raw:
                    template = _template_raw.convert('L')
                template_binary = template.point(lambda p: 255 if p > BINARY_THRESHOLD else 0)

                # 尺寸必须完全一致
                if template.size != binary.size:
                    continue

                same_pixels = count_same_pixels(binary, template_binary)
                similarity = (same_pixels / total_pixels) * 100

                if similarity > best_similarity:
                    best_similarity = similarity

                # 如果达到阈值，直接返回
                if similarity >= SIMILARITY_THRESHOLD:
                    return True

            except Exception as e:
                continue

        if best_similarity > 0:
            print(f"[加注按钮检测] 最佳相似度: {best_similarity:.2f}%")

        return False

    except Exception as e:
        print(f"检测'加注按钮'时发生错误: {e}")
        return False
