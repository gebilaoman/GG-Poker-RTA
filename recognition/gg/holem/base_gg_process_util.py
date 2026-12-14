import json
import json
import os
import random
import string
import time
from datetime import datetime
from decimal import Decimal
from typing import List

import cv2
import numpy as np

from recognition.common.protocols import GameProtocol
from recognition.context.context import context
from recognition.db.services.game_service import GameData
from recognition.db.services.poker_flow_service import PokerFlowData
from recognition.ocr.public_card_util import convert_cards_to_json
from recognition.util.card_util import process_hero_card_data
from recognition.util.feishu_util import FeishuEnvironment
from recognition.util.logger import setup_logger

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
logger = setup_logger(__name__)

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return str(obj)
        elif isinstance(obj, datetime):
            return obj.strftime('%Y-%m-%d %H:%M:%S')
        return super(DecimalEncoder, self).default(obj)


def build_poker_flow_rounds(poker_data: List[PokerFlowData]) -> json:
    from collections import defaultdict

    # Group poker data by round_flag
    grouped_data = defaultdict(list)
    for data in poker_data:
        grouped_data[data.round_flag].append(data)

    rounds = []
    for round_flag, actions in grouped_data.items():
        round_info = {
            "round_flag": round_flag,
            "actions": []
        }
        for action in actions:
            action_info = {
                # "table_name": action.table_name,
                # "round": action.round,
                "round_flag": action.round_flag,
                "pot": action.pot,
                # "public_cards": action.public_cards,
                # "user_name": action.user_name,
                # "user_cards": action.user_cards,
                "position": action.position,
                "position_flag": action.position_flag,
                # "is_dealer": action.is_dealer,
                "action_type": action.action_type,
                "original_action_type": action.original_action_type,
                "is_legal_raise": action.is_legal_raise,
                "chips": action.chips,
                "initial_amount": action.initial_amount,
                "action_amount": action.action_amount,
                "bet_amount": action.bet_amount,
                "total_bet": action.total_bet,
                "remain_amount": action.remain_amount,
                # "remark": action.remark,
                # "screenshot_timestamp": action.screenshot_timestamp,
                # "ocr_timestamp": action.ocr_timestamp,
                # "order_num": action.order_num,
                "amount_unit": action.amount_unit,
                # "batch_num": action.batch_num,
                # "game_id": action.game_id,
                # "fixed_card_position": action.fixed_card_position
            }
            round_info["actions"].append(action_info)
        rounds.append(round_info)

    return rounds


def build_flow_game_result(game_id, game_data: GameData, poker_data: List[PokerFlowData]):
    hand_cards = {}
    if not game_id:
        game_id = game_data.game_id

    if game_data:
        hand_cards = game_data.hand_cards
    rounds = build_poker_flow_rounds(poker_data)

    result = {
        "game_id": game_id,
        "hand_cards": hand_cards,
        "rounds": rounds
    }

    return result



def fix_stack(stack):
    # 检查 stack 是否为 None 或非数值类型
    if stack is None or not isinstance(stack, (int, float, Decimal)):
        return stack
    # 检查 stack 是否满足转换条件
    if stack > 1000 and stack % 100 == 88:
        return int(str(stack)[:-2])
    ## TODO 如果大于1000，并且最后一个是8

    return stack


def auto_fix_result_json(result_json):
    active_player_stacks = result_json.get('active_player_stacks', None)
    if active_player_stacks is not None:
        # 使用辅助函数 fix_stack 处理每个 stack
        corrected_stacks = [fix_stack(stack) for stack in active_player_stacks]
        if corrected_stacks != active_player_stacks:
            result_json['active_player_stacks'] = corrected_stacks
            result_json['active_player_stacks_original'] = active_player_stacks.copy()  # 保存原始数据以供对比

def save_file(file_binary, file_base_name, user_name, file_ext, trace_alias=None):
    """Save the file to the upload directory with unique name and organized structure.
    If image size exceeds 850x615, resize it to this dimension before saving."""
    base_upload_directory = context.ggconf.upload_directory

    # 获取当前时间和用户名
    now = datetime.now()
    # 构建文件夹路径：base_dir/username/year/month/day
    relative_path = os.path.join(
        str(now.year),
        f"{now.month:02d}",
        f"{now.day:02d}",
        user_name,
    )

    # 完整的上传目录
    if trace_alias:
        relative_path = os.path.join(relative_path, trace_alias)
    upload_directory = os.path.join(base_upload_directory, relative_path)
    os.makedirs(upload_directory, exist_ok=True)

    # 生成文件名 留时分秒，并且精确到毫秒
    timestamp = now.strftime("%H%M%S_%f")[:10]  # 只需要时分秒和毫秒的前三位

    random_str = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
    base_file_name = f"{file_base_name}-{timestamp}-{random_str}.{file_ext}"

    # 完整的文件路径
    file_path = os.path.join(upload_directory, base_file_name)

    # 检查并调整图片尺寸
    if file_ext.lower() in ALLOWED_EXTENSIONS:
        # 记录开始时间
        resize_start_time = time.time()

        # 从二进制数据读取图像
        nparr = np.frombuffer(file_binary, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_UNCHANGED)

        if img is not None:
            height, width = img.shape[:2]
            # target_width, target_height = 850, 615
            target_width, target_height = 520, 933

            # 如果尺寸超过目标尺寸，进行缩放
            if width > target_width or height > target_height:
                logger.info(f"调整图片尺寸从 {width}x{height} 到 {target_width}x{target_height}")
                img = cv2.resize(img, (target_width, target_height), interpolation=cv2.INTER_AREA)

                # 将调整后的图像编码回二进制
                _, buffer = cv2.imencode(f'.{file_ext}', img)
                file_binary = buffer.tobytes()

                logger.info(f"图片尺寸已调整为 {target_width}x{target_height}")

        # 计算并记录耗时
        resize_end_time = time.time()
        resize_time_ms = (resize_end_time - resize_start_time) * 1000
        logger.info(f"检查并调整图片尺寸耗时: {resize_time_ms:.2f} ms")

    # 保存文件
    with open(file_path, 'wb') as f:
        f.write(file_binary)

    # 返回完整路径和相对路径+文件名
    relative_file_path = os.path.join(relative_path, base_file_name)
    return file_path, relative_file_path


# def build_poker_flow_rounds(poker_data: List[PokerFlowData]) -> json:
#     from collections import defaultdict
#
#     # Group poker data by round_flag
#     grouped_data = defaultdict(list)
#     for data in poker_data:
#         grouped_data[data.round_flag].append(data)
#
#     rounds = []
#     for round_flag, actions in grouped_data.items():
#         round_info = {
#             "round_flag": round_flag,
#             "actions": []
#         }
#         for action in actions:  # type: PokerFlowData
#             action_info = {
#                 # "table_name": action.table_name,
#                 # "round": action.round,
#                 "round_flag": action.round_flag,
#                 "pot": action.pot,
#                 # "public_cards": action.public_cards,
#                 # "user_name": action.user_name,
#                 # "user_cards": action.user_cards,
#                 "position": action.position,
#                 "position_flag": action.position_flag,
#                 "is_dealer": action.is_dealer,
#                 "action_type": action.action_type,
#                 "original_action_type": action.original_action_type,
#                 "is_legal_raise": action.is_legal_raise,
#                 "chips": action.chips,
#                 "initial_amount": action.initial_amount,
#                 "action_amount": action.action_amount,
#                 "bet_amount": action.bet_amount,
#                 "total_bet": action.total_bet,
#                 "remain_amount": action.remain_amount,
#                 # "remark": action.remark,
#                 # "screenshot_timestamp": action.screenshot_timestamp,
#                 # "ocr_timestamp": action.ocr_timestamp,
#                 # "order_num": action.order_num,
#                 "amount_unit": action.amount_unit,
#                 # "batch_num": action.batch_num,
#                 # "game_id": action.game_id,
#                 "fixed_card_position": action.fixed_card_position,
#                 'hand_tag': action.hand_tag,
#             }
#             round_info["actions"].append(action_info)
#         rounds.append(round_info)
#
#     return rounds


def recognize_and_update_cards(game, image_path, base_resources_dir, result_json=None):
    """
    识别图片中的公共牌并验证位置有效性，结果写入result_json（如有）。
    返回 (community_cards_position_valid, 详细结果dict)
    """
    from recognition.ocr.public_card_util import get_community_cards
    from recognition.gg.holem.community_cards_util import (
        verify_flop_card_position,
        verify_turn_card_position,
        verify_river_card_position
    )

    flop_cards, turn_card, river_card, has_invalid_cards, original_ocr_cards,is_rabbit_card = get_community_cards(
        game, image_path, base_resources_dir
    )
    community_cards = flop_cards + turn_card + river_card

    # 验证
    if len(river_card) > 0:
        community_cards_position_valid = verify_river_card_position(image_path)
    elif len(turn_card) > 0:
        community_cards_position_valid = verify_turn_card_position(image_path)
    elif len(flop_cards) > 0:
        community_cards_position_valid = verify_flop_card_position(image_path)
    else:
        community_cards_position_valid = False

    result = {
        'flop_cards': flop_cards,
        'turn_card': turn_card,
        'river_card': river_card,
        'community_cards': community_cards,
        'community_cards_json': convert_cards_to_json(community_cards),
        'original_ocr_cards': original_ocr_cards,
        'has_invalid_cards': has_invalid_cards,
        'community_cards_position_valid': community_cards_position_valid
    }
    if result_json is not None:
        result_json.update(result)
    return community_cards_position_valid, result

def recognize_and_update_hero_hands(game, image_path, base_resources_dir, result_json=None):
    """
    识别图片中的hero手牌，结果写入result_json（如有）。
    返回 (hero_hands_valid, 详细结果dict)
    """
    suits_and_ranks_path = os.path.join(base_resources_dir, 'suits_and_ranks')
    from recognition.gg.holem.community_cards_util import get_hero_hands
    hero_hands = get_hero_hands(image_path, suits_and_ranks_path)
    # hero手牌有效性判断：有两张牌且都不为空
    hand_cards, hands_json = process_hero_card_data(hero_hands)
    hero_hands_valid = bool(hand_cards and len(hand_cards) == 2 and all(hand_cards))
    result = {
        'hero_hands': hero_hands,
        'hero_hands_valid': hero_hands_valid,
        'hand_cards': hand_cards,
        'hands_json': hands_json
    }
    if result_json is not None:
        result_json.update(result)
    return hero_hands_valid, result


def save_base64_image(image_base64: str, base_file_path: str, suffix: str = "2") -> str:
    """
    保存base64编码的图片文件，新的文件名是旧的base_file_path增加一个后缀.jpeg

    Args:
        image_base64: base64编码的图片数据
        base_file_path: 原始文件路径，用于生成新文件名
        suffix: 文件名后缀，默认为"2"，用于区分不同次的重试

    Returns:
        str: 新保存文件的完整路径
    """
    import base64

    # 解码base64数据
    try:
        image_binary = base64.b64decode(image_base64)
    except Exception as e:
        logger.error(f"解码base64图片数据失败: {str(e)}")
        raise ValueError(f"无效的base64图片数据: {str(e)}")

    # 从原始文件路径生成新的文件名
    base_dir = os.path.dirname(base_file_path)
    base_name = os.path.basename(base_file_path)
    name_without_ext, ext = os.path.splitext(base_name)

    # 生成新的文件名：原文件名{suffix}.jpeg
    new_file_name = f"{name_without_ext}{suffix}.jpeg"
    new_file_path = os.path.join(base_dir, new_file_name)

    # 保存文件
    with open(new_file_path, 'wb') as f:
        f.write(image_binary)

    logger.info(f"保存base64图片到: {new_file_path}")

    return new_file_path
