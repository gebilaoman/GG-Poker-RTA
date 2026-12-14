import itertools
from collections import defaultdict
import time

from recognition.kpi.v2.poker_basic import get_hand_strength

# 根据输入的Hero手牌，公共牌和对手的范围，输出Hero手牌和公共牌组成的最大牌型，对手范围中更强/相等/更弱的手牌组合和相应频率
# 牌型映射表
rank_names = {
    8: "同花顺",
    7: "四条",
    6: "葫芦",
    5: "同花",
    4: "顺子",
    3: "三条",
    2: "两对",
    1: "一对",
    0: "高牌",
    -1: "无效"
}

rank_order = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9,
              'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}
rank_to_str = {v: k for k, v in rank_order.items()}


def parse_card(card_str):
    card_str=card_str.replace('10', 'T')
    rank_str = card_str[0].upper()
    suit = card_str[1].lower()
    return (rank_order[rank_str], suit)


def reverse_parse_card(card):
    rank, suit = card
    return f"{rank_to_str[rank]}{suit.upper()}"


def generate_all_cards():
    ranks = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']
    suits = ['h', 'd', 'c', 's']
    return [parse_card(r + s) for r in ranks for s in suits]


def evaluate_hand(hand):
    values = [card[0] for card in hand]
    suits = [card[1] for card in hand]
    value_counts = defaultdict(int)
    for v in values:
        value_counts[v] += 1
    sorted_values = sorted(values, reverse=True)
    counts = sorted(value_counts.items(), key=lambda x: (-x[1], -x[0]))

    # 同花和顺子判断
    is_flush = len(set(suits)) == 1
    unique_values = sorted(value_counts.keys(), reverse=True)
    is_straight = False
    high_value = 0

    if len(unique_values) == 5:
        if unique_values[0] - unique_values[4] == 4:
            is_straight = True
            high_value = unique_values[0]
        elif set(unique_values) == {14, 2, 3, 4, 5}:
            is_straight = True
            high_value = 5

    # 牌型判断
    if is_straight and is_flush:
        return (8, (high_value,))
    if counts[0][1] == 4:
        return (7, (counts[0][0], counts[1][0]))
    if counts[0][1] == 3 and counts[1][1] == 2:
        return (6, (counts[0][0], counts[1][0]))
    if is_flush:
        return (5, tuple(sorted_values))
    if is_straight:
        return (4, (high_value,))
    if counts[0][1] == 3:
        kickers = [v for v in sorted_values if v != counts[0][0]]
        return (3, (counts[0][0], kickers[0], kickers[1]))
    if counts[0][1] == 2 and counts[1][1] == 2:
        pair1, pair2 = sorted([counts[0][0], counts[1][0]], reverse=True)
        return (2, (pair1, pair2, counts[2][0]))
    if counts[0][1] == 2:
        kickers = [v for v in sorted_values if v != counts[0][0]]
        return (1, (counts[0][0], kickers[0], kickers[1], kickers[2]))
    return (0, tuple(sorted_values))


def get_max_hand(cards):
    max_rank = -1
    max_key = ()
    for combo in itertools.combinations(cards, 5):
        rank, key = evaluate_hand(combo)
        if (rank > max_rank) or (rank == max_rank and key > max_key):
            max_rank, max_key = rank, key
    return (rank_names[max_rank], max_rank, max_key)


class RangeManager:
    def __init__(self, range_list=None):
        self.range = defaultdict(float)
        if range_list is not None:
            self.parse_range_list(range_list)

    def parse_range_list(self, range_list):
        """解析手牌概率列表格式示例：[['AhKs',0.9], ['AcAd',1.0]]"""
        for hand_str, prob in range_list:
            if len(hand_str) != 4:
                raise ValueError(f"无效的手牌格式: {hand_str}")

            # 解析两张牌
            card1 = parse_card(hand_str[:2])
            card2 = parse_card(hand_str[2:])

            # 检查是否重复
            if card1 == card2:
                raise ValueError(f"手牌包含重复卡牌: {hand_str}")

            # 转换为不可变集合
            hand_set = frozenset({card1, card2})

            # 保留最大概率
            self.range[hand_set] = max(self.range[hand_set], prob)


def analyze_ranges(hero_hand, community_cards, opponent_range=None):
    all_cards = generate_all_cards()
    used_cards = hero_hand + community_cards
    remaining_cards = [c for c in all_cards if c not in used_cards]

    # 计算Hero的最大牌型
    hero_cards = hero_hand + community_cards
    hero_name, hero_rank, hero_key = get_max_hand(hero_cards)

    better_hands = []
    tied_hands = []
    worse_hands = []

    # 判断游戏阶段
    stage = "翻牌" if len(community_cards) == 3 else "转牌" if len(community_cards) == 4 else "河牌" if len(
        community_cards) == 5 else "未知阶段"

    # 处理对手范围
    if opponent_range is None:
        # 随机范围
        for opp_hand in itertools.combinations(remaining_cards, 2):
            hand_set = frozenset(opp_hand)
            prob = 1.0
            opp_cards = list(opp_hand) + community_cards
            opp_name, opp_rank, opp_key = get_max_hand(opp_cards)

            hand_str = sorted([reverse_parse_card(c) for c in opp_hand],
                              key=lambda x: (rank_order[x[0]], x[1]))

            if opp_rank > hero_rank:
                better_hands.append((hand_str, prob))
            elif opp_rank == hero_rank:
                if opp_key > hero_key:
                    better_hands.append((hand_str, prob))
                elif opp_key == hero_key:
                    tied_hands.append((hand_str, prob))
                else:
                    worse_hands.append((hand_str, prob))
            else:
                worse_hands.append((hand_str, prob))
    else:
        # 处理自定义范围
        for hand_set, prob in opponent_range.range.items():
            # 检查手牌是否可用
            if any(card in used_cards for card in hand_set):
                continue

            opp_hand = list(hand_set)
            opp_cards = opp_hand + community_cards
            opp_name, opp_rank, opp_key = get_max_hand(opp_cards)

            hand_str = sorted([reverse_parse_card(c) for c in opp_hand],
                              key=lambda x: (rank_order[x[0]], x[1]))

            if opp_rank > hero_rank:
                better_hands.append((hand_str, prob))
            elif opp_rank == hero_rank:
                if opp_key > hero_key:
                    better_hands.append((hand_str, prob))
                elif opp_key == hero_key:
                    tied_hands.append((hand_str, prob))
                else:
                    worse_hands.append((hand_str, prob))
            else:
                worse_hands.append((hand_str, prob))

    # 按概率降序排序
    better_hands.sort(key=lambda x: (-x[1], x[0]))
    tied_hands.sort(key=lambda x: (-x[1], x[0]))
    worse_hands.sort(key=lambda x: (-x[1], x[0]))

    return hero_name, stage, better_hands, tied_hands, worse_hands


# def analyze_ranges(hero_hand, community_cards, opponent_range=None):
#     all_cards = generate_all_cards()
#     used_cards = hero_hand + community_cards
#     remaining_cards = [c for c in all_cards if c not in used_cards]
#     hand_strength = get_hand_strength(community_cards, hero_hand)

    # return hero_name, stage, better_hands, tied_hands, worse_hands


# 示例用法
