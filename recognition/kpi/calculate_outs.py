from collections import Counter

from recognition.kpi.v1.calculate_outs import calculate_outs
from recognition.kpi.v2.poker_basic import find_hero_outs

# 在翻牌阶段根据Hero手牌和公共牌，输出转牌或河牌可能形成的更大牌型，及其补牌和补牌数量
# 定义牌面和花色
ranks = '23456789TJQKA'
suits = 'shdc'

# 将牌面字符映射到数值
rank_values = {r: i for i, r in enumerate(ranks, start=2)}
value_ranks = {i: r for r, i in rank_values.items()}

# 构建完整的扑克牌
deck = [r + s for r in ranks for s in suits]


def normalize_card(card):
    """
    标准化牌面格式：
    - 将花色转换为小写
    - 将'10'转换为'T'
    - 将牌面转换为大写

    Args:
        card: 单张牌，如 'AS' 或 '10h' 或 'as'

    Returns:
        str: 标准化后的牌面，如 'As' 或 'Th'
    """
    # 处理'10'的情况
    if len(card) == 3:
        rank, suit = card[:2], card[2]
        if rank == '10':
            rank = 'T'
    elif len(card) == 2:
        rank, suit = card[0], card[1]
    else:
        return None

    # 牌面大写，花色小写
    return rank.upper() + suit.lower()

def parse_cards(cards_str):
    """
    解析输入的牌，支持大小写和10/T
    """
    if not cards_str:
        return []

    cards = []
    i = 0
    while i < len(cards_str):
        # 检查是否是'10'
        if i + 2 < len(cards_str) and cards_str[i:i+2] == '10':
            card = cards_str[i:i+3]
            i += 3
        else:
            card = cards_str[i:i+2]
            i += 2
        cards.append(normalize_card(card))
    return cards

def get_possible_hands(community_cards_list, in_hero_cards_list):
    """
    获取可能的牌型和补牌
    
    Args:
        community_cards_list: 公共牌列表，如 ['2c', '3h', '4h'] 或 ['10C', 'AS', '4H']
        hero_cards_list: Hero手牌列表，如 ['As', '7h'] 或 ['10S', '7H']
        
    Returns:
        tuple: (possible_hands, total_outs_count)
            possible_hands: 列表，每个元素是字典 {'hand_name': str, 'unique_outs': list}
            total_outs_count: 所有补牌的总数
    """
    # 标准化输入的牌
    hero_cards_list = [normalize_card(card) for card in in_hero_cards_list]
    community_cards_list = [normalize_card(card) for card in community_cards_list]
    
    # 将列表转换为字符串格式
    hero_str = ''.join(hero_cards_list)
    community_str = ''.join(community_cards_list)
    
    # 调用原有的calculate_outs函数
    result = calculate_outs(hero_str, community_str)
    
    # 转换结果格式
    possible_hands = []
    total_outs_count = 0
    
    if 'message' not in result:  # 如果有可能的牌型
        for hand in result['possible_hands']:
            hand_dict = {
                'hand_name': hand['name'],
                'unique_outs': hand['outs']
            }
            possible_hands.append(hand_dict)
            total_outs_count += len(hand['outs'])
    
    return possible_hands, total_outs_count

def get_possible_handsV2(community_cards_list, in_hero_cards_list):
    """
    获取可能的牌型和补牌

    Args:
        community_cards_list: 公共牌列表，如 ['2c', '3h', '4h'] 或 ['10C', 'AS', '4H']
        hero_cards_list: Hero手牌列表，如 ['As', '7h'] 或 ['10S', '7H']

    Returns:
        tuple: (possible_hands, total_outs_count)
            possible_hands: 列表，每个元素是字典 {'hand_name': str, 'unique_outs': list}
            total_outs_count: 所有补牌的总数
    """
    # 标准化输入的牌
    hero_cards_list = [normalize_card(card) for card in in_hero_cards_list]
    community_cards_list = [normalize_card(card) for card in community_cards_list]

    # 使用 find_hero_outs 获取结果
    outs_name, hero_outs = find_hero_outs(community_cards_list, hero_cards_list)
    
    # 调试输出
    # print("DEBUG - outs_name:", outs_name)
    # print("DEBUG - hero_outs:", hero_outs)
    
    # 转换结果格式以匹配 get_possible_hands 的返回格式
    possible_hands = []
    total_outs_count = 0
    
    for i, (name, outs_groups) in enumerate(zip(outs_name, hero_outs)):
        # print(f"DEBUG - 处理第{i+1}项: name={name}, outs_groups={outs_groups}")
        
        # 根据hero_outs的实际结构调整展平逻辑
        flat_outs = []
        for group in outs_groups:
            if isinstance(group, list) and len(group) > 0:
                # 如果是嵌套列表且非空
                if isinstance(group[0], list):
                    # 如果是二级嵌套 [['9h'], ['9d']]
                    flat_outs.extend([item[0] for item in group if item])
                else:
                    # 如果是一级嵌套 ['9h', '9d']
                    flat_outs.append(group[0])
            elif isinstance(group, str):
                # 如果是字符串
                flat_outs.append(group)
        
        # print(f"DEBUG - 展平后: flat_outs={flat_outs}")
        
        hand_dict = {
            'hand_name': name,
            'unique_outs': flat_outs
        }
        possible_hands.append(hand_dict)
        total_outs_count += len(flat_outs)
    
    return possible_hands, total_outs_count

# 示例使用
