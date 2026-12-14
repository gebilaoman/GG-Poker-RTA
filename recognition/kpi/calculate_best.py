import itertools
import time

from numpy.core.defchararray import lower

from recognition.kpi.v2.poker_basic import find_nuts_hands

# 根据输入的公共牌型，输出可以跟公共牌型组成最大牌型的手牌组合，以及最大牌型的名字
# 定义牌面
RANKS = ['2', '3', '4', '5', '6', '7', '8',
         '9', 'T', 'J', 'Q', 'K', 'A']
SUITS = ['H', 'D', 'C', 'S']
RANK_VALUES = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6,
               '7': 7, '8': 8, '9': 9, 'T': 10,
               'J': 11, 'Q': 12, 'K': 13, 'A': 14}
HAND_RANKS = {
    'High Card': 1,
    'One Pair': 2,
    'Two Pair': 3,
    'Three of a Kind': 4,
    'Straight': 5,
    'Flush': 6,
    'Full House': 7,
    'Four of a Kind': 8,
    'Straight Flush': 9,
    'Royal Flush': 10
}
# 反向映射
HAND_RANK_NAMES = dict((v, k) for k, v in HAND_RANKS.items())


# 定义卡牌类
class Card:
    def __init__(self, rank_suit_str):
        self.rank_str = rank_suit_str[:-1]
        ##小写
        self.suit = rank_suit_str[-1].lower()
        self.rank_value = RANK_VALUES[self.rank_str]

    def __repr__(self):
        return self.rank_str + self.suit

    def __str__(self):
        return self.__repr__()


# 解析输入的牌
def parse_cards(card_str_list):
    return [Card(c) for c in card_str_list]


# 评估5张牌的手牌类型
def evaluate_hand(cards):
    ranks = [card.rank_value for card in cards]
    suits = [card.suit for card in cards]
    rank_counts = {}
    for rank in ranks:
        rank_counts[rank] = rank_counts.get(rank, 0) + 1

    counts = list(rank_counts.values())
    counts.sort(reverse=True)

    is_flush = len(set(suits)) == 1

    sorted_ranks = sorted(set(ranks))
    # 检查顺子
    is_straight = False
    straight_high = None
    unique_ranks = sorted(set(ranks))
    if len(unique_ranks) >= 5:
        for i in range(len(unique_ranks) - 4):
            window = unique_ranks[i:i + 5]
            if window[4] - window[0] == 4:
                is_straight = True
                straight_high = window[4]
    # 特殊处理A,2,3,4,5的情况
    if set([14, 2, 3, 4, 5]).issubset(set(ranks)):
        is_straight = True
        straight_high = 5

    if is_flush and is_straight:
        if straight_high == 14:
            return (HAND_RANKS['Royal Flush'],)
        else:
            return (HAND_RANKS['Straight Flush'], straight_high)
    elif 4 in counts:
        four_rank = max(rank for rank, count in rank_counts.items() if count == 4)
        kicker = max(rank for rank in ranks if rank != four_rank)
        return (HAND_RANKS['Four of a Kind'], four_rank, kicker)
    elif 3 in counts and 2 in counts:
        three_rank = max(rank for rank, count in rank_counts.items() if count == 3)
        pair_rank = max(rank for rank, count in rank_counts.items() if count == 2)
        return (HAND_RANKS['Full House'], three_rank, pair_rank)
    elif is_flush:
        return (HAND_RANKS['Flush'], sorted(ranks, reverse=True))
    elif is_straight:
        return (HAND_RANKS['Straight'], straight_high)
    elif 3 in counts:
        three_rank = max(rank for rank, count in rank_counts.items() if count == 3)
        kickers = sorted([rank for rank in ranks if rank != three_rank], reverse=True)
        return (HAND_RANKS['Three of a Kind'], three_rank, kickers)
    elif counts.count(2) >= 2:
        pair_ranks = sorted([rank for rank, count in rank_counts.items() if count == 2], reverse=True)
        kicker = max(rank for rank in ranks if rank not in pair_ranks)
        return (HAND_RANKS['Two Pair'], pair_ranks, kicker)
    elif 2 in counts:
        pair_rank = max(rank for rank, count in rank_counts.items() if count == 2)
        kickers = sorted([rank for rank in ranks if rank != pair_rank], reverse=True)
        return (HAND_RANKS['One Pair'], pair_rank, kickers)
    else:
        return (HAND_RANKS['High Card'], sorted(ranks, reverse=True))


# 从总牌中选择最佳的5张牌
def best_hand(cards):
    best = None
    for combo in itertools.combinations(cards, 5):
        hand_value = evaluate_hand(combo)
        if best is None or hand_value > best:
            best = hand_value
    return best


def get_best_hands(community_cards_str):
    """
    根据输入的公共牌，计算可以组成最大牌型的手牌组合
    
    Args:
        community_cards_str: 公共牌字符串列表，例如 ['AH', 'KH', 'QH']
        
    Returns:
        tuple: (best_hand_name, best_hand_hole_cards)
            - best_hand_name: 最大牌型名称(str)
            - best_hand_hole_cards: 可以组成最大牌型的手牌组合列表(list of tuples)
    """
    # 参数验证
    if not community_cards_str or len(community_cards_str) < 3 or len(community_cards_str) > 5:
        return '', []
        
    # 将'10'替换为'T'
    community_cards_list = [c.replace('10', 'T') for c in community_cards_str]
    
    try:
        community_cards = parse_cards(community_cards_list)
    except:
        return '', []

    # 构建牌堆，排除公共牌
    all_cards = []
    for r in RANKS:
        for s in SUITS:
            all_cards.append(r + s)

    # 将公共牌转为字符串列表
    community_cards_str_list = [str(card) for card in community_cards]
    
    remaining_cards_str = [c for c in all_cards if c not in community_cards_str_list]
    remaining_cards = parse_cards(remaining_cards_str)

    # 生成所有可能的手牌组合
    hole_card_combinations = itertools.combinations(remaining_cards, 2)

    best_hand_rank = None
    best_hand_hole_cards = []

    for hole_cards in hole_card_combinations:
        total_cards = community_cards + list(hole_cards)
        hand_value = best_hand(total_cards)
        if best_hand_rank is None or hand_value > best_hand_rank:
            best_hand_rank = hand_value
            best_hand_hole_cards = [hole_cards]
        elif hand_value == best_hand_rank:
            best_hand_hole_cards.append(hole_cards)

    # 转换结果格式
    best_hand_name = HAND_RANK_NAMES[best_hand_rank[0]] if best_hand_rank else ''
    formatted_hole_cards = [f"{cards[0]},{cards[1]}" for cards in best_hand_hole_cards]
    
    return best_hand_name, formatted_hole_cards

def get_best_handsV2(community_cards_str):
    """
    根据输入的公共牌，计算可以组成最大牌型的手牌组合

    Args:
        community_cards_str: 公共牌字符串列表，例如 ['AH', 'KH', 'QH']

    Returns:
        tuple: (best_hand_name, best_hand_hole_cards)
            - best_hand_name: 最大牌型名称(str)
            - best_hand_hole_cards: 可以组成最大牌型的手牌组合列表(list of tuples)
    """
    # 参数验证
    if not community_cards_str or len(community_cards_str) < 3 or len(community_cards_str) > 5:
        return '', []

    # 将'10'替换为'T'
    community_cards_list = [c.replace('10', 'T') for c in community_cards_str]

    try:
        community_cards = parse_cards(community_cards_list)
    except:
        return '', []

    # 构建牌堆，排除公共牌
    all_cards = []
    for r in RANKS:
        for s in SUITS:
            all_cards.append(r + s)

    # 将公共牌转为字符串列表
    community_cards_str_list = [str(card) for card in community_cards]

    best_hand_name, best_hand_hole_cards_list = find_nuts_hands(community_cards_str_list)
    
    # 格式化结果，使其与V1一致
    formatted_hole_cards = []
    for hole_cards in best_hand_hole_cards_list:
        formatted_hole_cards.append(f"{hole_cards[0]},{hole_cards[1]}")
    
    return best_hand_name, formatted_hole_cards

def main():
    # 修改main函数使用新的get_best_hands函数
    # community_cards_str = input("请输入公共牌（用空格分隔，例如：'AH KH QH' 或 'AH KH QH JH' 或 'AH KH QH JH TH'）：")
    # community_cards_list = community_cards_str.strip().split()
    # community_cards_list =["4s", "5s", "6?"]
    community_cards_list =["Ts", "Js", "Qs"]

    # community_cards_list =[]

    #Flush [['4d', 'Ad'], ['5d', 'Ad'], ['6d', 'Ad'], ['7d', 'Ad'], ['8d', 'Ad'], ['9d', 'Ad'], ['Td', 'Ad'], ['Qd', 'Ad'], ['Kd', 'Ad']]
    # best_hand_name, best_hand_hole_cards = get_best_hands(community_cards_list)
    # print('[V1]',best_hand_name, best_hand_hole_cards )
    # best_hand_name, best_hand_hole_cards = get_best_handsV2(community_cards_list)
    # print('[V2]',best_hand_name, best_hand_hole_cards )

    # if best_hand_name:
    #     print(f"\n可以组成的最大牌型是：{best_hand_name}")
    #     print("可以组成该牌型的手牌组合有：")
    #     for hole_cards in best_hand_hole_cards:
    #         print(hole_cards)
    #     print(f"总共有 {len(best_hand_hole_cards)} 种手牌组合。")
    # else:
    #     print("输入无效或发生错误")
