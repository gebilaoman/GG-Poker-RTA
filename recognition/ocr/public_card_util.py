import os
from typing import List

import cv2
from skimage.metrics import structural_similarity as ssim

from recognition.gg.holem.game import GGGame
from recognition.ocr.card_util import is_valid_card, check_invalid_suits
from recognition.gg.holem.community_cards_util import get_flop_cards, get_turn_card, get_river_card, \
    verify_river_rabbit_card_position, verify_turn_rabbit_card_position


# from sympy.physics.control.control_plots import plt
def calculate_similarity(imageA, imageB):
    similarity_index, _ = ssim(imageA, imageB, full=True, data_range=imageA.max() - imageB.min())
    return similarity_index


def binarize_image(image, threshold=230):
    # 应用二值化
    _, binary_image = cv2.threshold(image, threshold, 255, cv2.THRESH_BINARY)
    return binary_image


def identify_card(source_base_file_name, img_gray, rank_images, suit_images, top_ratio=0.55, threshold: float = 0.9):
    # Split the image into top and bottom halves based on the top_ratio
    # img_gray = cv2.cvtColor(img_gray, cv2.COLOR_BGR2GRAY)

    height, width = img_gray.shape[:2]
    split_index = int(height * top_ratio)
    top_half = img_gray[:split_index, :]
    bottom_half = img_gray[split_index:, :]

    # 应用不同的阈值进行二值化处理
    top_half_thresh = binarize_image(top_half, threshold=170)
    bottom_half_thresh = binarize_image(bottom_half, threshold=200)

    # Initialize variables to store the best match
    best_suit = None
    best_rank = None
    best_suit_score = 0
    best_rank_score = 0

    # Compare top half with rank images
    for rank, rank_image in rank_images.items():
        # score, _ = ssim(top_half_thresh, rank_image, full=True)
        score = calculate_similarity(top_half_thresh, rank_image)
        # print(f"Rank:{source_base_file_name} vs {rank} ={score}")
        if score > best_rank_score and score >= threshold:
            best_rank_score = score
            best_rank = rank.split('-')[0]
        if score == 1:
            break

    # Compare bottom half with suit images
    for suit, suit_image in suit_images.items():
        # if source_base_file_name == 'card-0':
        #     suit_image = cv2.cvtColor(img_gray, cv2.COLOR_BGR2GRAY)
        # score, _ = ssim(bottom_half_thresh, suit_image, full=True)
        score = calculate_similarity(bottom_half_thresh, suit_image)
        # print(f"Suit: {suit}, Score: {score}")

        if score > best_suit_score and score >= threshold:
            best_suit_score = score
            best_suit = suit.split('-')[0]
        if score == 1:
            break
    if not best_rank and not best_suit:
        return None
    return {'rank': best_rank, 'suit': best_suit}

def convert_cards_to_json(cards: List[str]) -> dict:
    """
    Convert card array to JSON format
    Example: ['3S', '4H'] -> {'card-0': {'rank': '3', 'suit': 'S'}, 'card-1': {'rank': '4', 'suit': 'H'}}
    """
    result = {}
    for i, card in enumerate(cards):
        if len(card) >= 2:
            rank = card[:-1]  # 所有字符除了最后一个
            suit = card[-1]  # 最后一个字符
            result[f'card-{i}'] = {'rank': rank, 'suit': suit}
    return result

def validate_cards(cards: List[str]) -> List[str]:
    """
    验证牌的列表，如果存在无效的牌则返回空列表

    Args:
        cards: 牌面字符串列表

    Returns:
        List[str]: 如果所有牌都有效则返回原列表，否则返回空列表
    """
    if not cards:
        return []

    for card in cards:
        if not is_valid_card(card):
            return []
    return cards


def get_community_cards(game: GGGame, full_image_file_path, base_resources_dir):
    """
    获取公共牌信息
    
    Args:
        game: GGGame实例
        full_image_file_path: 完整图片文件路径
        base_resources_dir: 基础资源目录
        
    Returns:
        tuple: (flop_cards, turn_card, river_card, has_invalid_cards)
        - flop_cards: 翻牌列表
        - turn_card: 转牌列表
        - river_card: 河牌列表
        - has_invalid_cards: 布尔值，表示是否存在无效的牌
    """
    suits_and_ranks_path = os.path.join(base_resources_dir, 'suits_and_ranks')

    # 获取之前的牌面信息
    old_flop_cards = game.get_flop_cards(prev=True)
    old_turn_card = game.get_turn_card(prev=True)
    old_river_card = game.get_river_card(prev=True)

    community_cards = old_flop_cards + old_turn_card + old_river_card

    # 如果没有翻牌，只获取翻牌
    if not old_flop_cards:
        flop_cards = get_flop_cards(full_image_file_path, suits_and_ranks_path)
            
        flop_cards = [card.upper() for card in flop_cards] if flop_cards else []
        validated_flop_cards = validate_cards(flop_cards)
        # 检查是否存在点数合法但花色不合法的牌
        has_invalid_cards = check_invalid_suits(flop_cards)  if flop_cards else False
        return validated_flop_cards, [], [], has_invalid_cards, flop_cards, False

    # 如果有翻牌但没有转牌，只获取转牌
    if old_flop_cards and not old_turn_card:
        turn_card = get_turn_card(full_image_file_path, suits_and_ranks_path)
            
        turn_card = [card.upper() for card in turn_card] if turn_card else []
        validated_turn_card = validate_cards(turn_card)
        # 检查是否存在点数合法但花色不合法的牌
        has_invalid_cards = check_invalid_suits(turn_card)  if turn_card else False
        is_rabbit_card  = verify_turn_rabbit_card_position(full_image_file_path) if has_invalid_cards else False

        return old_flop_cards, validated_turn_card, [], has_invalid_cards, turn_card, is_rabbit_card

    # 如果有转牌但没有河牌，只获取河牌
    if old_turn_card and not old_river_card:
        river_card = get_river_card(full_image_file_path, suits_and_ranks_path)
            
        river_card = [card.upper() for card in river_card] if river_card else []
        validated_river_card = validate_cards(river_card)
        # 检查是否存在点数合法但花色不合法的牌
        has_invalid_cards = check_invalid_suits(river_card)  if river_card else False
        is_rabbit_card = verify_river_rabbit_card_position(full_image_file_path) if has_invalid_cards else False
        return old_flop_cards, old_turn_card, validated_river_card, has_invalid_cards, river_card,is_rabbit_card

    # 如果都有，返回之前的牌面，且没有无效牌
    return old_flop_cards, old_turn_card, old_river_card, False,[],False
