#          5.19 修复BUG：1. 修复find_straight_hands单张成顺下排除同花的情况        #
#          5.19 修复BUG：2. 修复find_flush_outs单张成花时，只考虑nuts和seconds的补牌        #
#          5.19 增加功能：3. 增加获取手牌与公共牌组成牌型的标签函数get_hand_tag        #
#          5.20 修复BUG：修复find_two_pair_outs，手牌和公共牌组成一对时，只考虑另外手牌大于公共牌最大牌的补牌        #
#          5.26 增加功能：1. 更新获取手牌与公共牌组成牌型的标签函数get_hand_tag，增加翻牌公共牌葫芦/转牌/河牌        #
#          5.27 修复BUG：修复find_flush_hands，单张成花时，需要同花组合+非同花候选牌的两两组合        #
#          5.27 修复BUG：修复find_two_pair_outs，公共牌有一对时，手牌最大值要大于公共牌最大值        #
#          5.28 更新功能：1. 更新获取手牌与公共牌组成牌型的标签函数get_hand_tag，增加更多公共牌面类型        #
#          6.05 增加功能：1. 增加判断后门花 is_backdoor_flush_draw 函数        #
#          6.05 增加功能：2. 增加判断后门顺 is_backdoor_straight_draw 函数        #
#          6.05 增加功能：3. 增加判断坚果花 is_nut_flush_draw 函数        #
#          6.05 增加功能：4. 增加判断坚果花 is_nut_straight_draw 函数        #
#          6.05 增加功能：5. 增加判断牌面超对 is_overpair 函数        #
#          6.05 增加功能：6. 增加判断牌面两高张 is_two_highcards 函数        #
#          6.05 增加功能：7. 增加判断牌面A高张 is_ace_high 函数        #
#          6.06 增加功能：7. 增加判断Hero手牌是否是手对 is_pocket_pair 函数        #
#          6.20 修复BUG：修复get_one_pair_type函数，并支持三级顶对类型        #
#          7.01 增加功能：1. 增加判断前门花是否中牌 is_front_door_flush_draw_made 函数        #
#          7.01 增加功能：2. 增加判断前门顺是否中牌 is_front_door_straight_draw_made 函数        #
#          7.01 增加功能：3. 增加判断是否是潮湿牌面 is_wet_board 函数        #
#          7.01 修复BUG：修复 find_max_one_pair_hands,find_one_pair_hands,get_other_suits_cards 函数        #
#          7.07 修复BUG：更新get_one_pair_type函数，支持TPTK，原TPTK改为Top pair good kicker        #
#          7.15 修复BUG：更新get_hand_tag函数，河牌不添加抽牌标签        #
#          7.21 增加功能：增加判断是否是潮湿牌面/牌面大小类型 is_dry_board/get_board_rank_type 函数        #
#          7.24 增加功能：增加判断公共牌是否存在有意义的两对组合 has_significant_two_pair_combination 函数        #
#          7.25 增加功能：1. 增加判断手牌是否包含坚果阻断牌 has_nuts_blocker 函数        #
#          7.26 增加功能：2. 增加判断手牌是否包含坚果顺阻断牌 has_nut_straight_blocker 函数        #
#          7.26 增加功能：3. 增加判断手牌是否包含坚果花阻断牌 has_nut_flush_blocker 函数        #
#          7.27 增加功能：4. 增加判断公共牌连接性 get_board_connectivity 函数        #
#          7.31 增加功能：1. 增加判断公共牌是否存在抽花抽双头顺 has_flush_draw/has_open_ended_straight_draw 函数        #
#          8.01 修复BUG：修复 has_nuts_blocker 函数        #
#          8.04 增加功能：1. 增加判断后门花顺是否中牌 is_back_door_flush_draw_made/is_back_door_straight_draw_made 函数        #
#          8.04 增加功能：2. 增加公共牌花顺牌面基于街道判断标签，例如“Flop flush board”等        #
#          8.06 修复BUG：修复 find_flush_hands 函数，当公共牌有4张同花牌时，输出正确的同花组合，即使有同花顺        #
#          8.07 修复BUG：修复 has_nuts_blocker 函数        #
#          8.11 增加功能：增加判断公共牌是否存在有意义的成顺组合 has_significant_straight_combination 函数        #
#          8.11 修复BUG：修复 has_significant_straight_combination 函数        #
#          8.12 修复BUG：修复 get_two_pair_type 函数        #
#          8.14 增加功能：获取手牌与公共牌组成一对的对子牌面 get_one_pair_rank 函数        #
#          8.18 修复BUG：修复 has_flush_draw/has_open_ended_straight_draw 函数参数，河牌不计算，区分Flop draw        #
#          8.19 修复BUG：修复 get_two_pair_type 函数        #
#          8.19 增加功能：获取手牌与公共牌组成两对的牌型时，手牌的对子等级 get_hand_pair_level_in_two_pair 函数        #
#          8.19 修复BUG：修复 has_nut_straight_blocker/has_nut_flush_blocker 函数，以及get_hand_tag中check_draw没有包含Flush        #
#          8.21 增加功能：增加判断公共牌是否存在卡顺抽牌 has_gutshot_straight_draw 函数        #
#          8.23 增加功能：增加判断三条类型 classify_set_and_three_of_a_kind 函数        #
#          8.28 修复BUG：修复 get_hand_pair_level_in_two_pair 函数        #
#          9.04 增加功能：增加判断同花和顺子类型 classify_straight/classify_flush 函数        #
#          9.11 更新参数：更新 Significant two pair board/Significant straight board 判断标准        #
#          9.18 增加功能：增加筛选有意义的组合和获取强牌范围 filter_significant_combination/get_strong_range 函数        #
#          11.27 修改功能：更新 get_strong_range 函数，令其输出具体手牌        #
#          12.02 更新功能：1. filter_significant_combination 函数改为返回具体手牌组合（保留花色），而非牌面组合        #
#          12.02 更新功能：2. get_strong_range 函数根据 hero_hand_name 决定计算范围，并对相同牌型进行强度比较        #

from collections import Counter
from itertools import combinations
from pokereval.hand_evaluator import HandEvaluator
from pokereval.card import Card
import time
import itertools
from itertools import groupby
from itertools import product
import random

##########          以下是基础定义          ##########

# 定义牌面和花色
RANKS = '23456789TJQKA'
SUITS = 'shdc'

# 定义牌面数值
RANK_VALUES = {'2': 2, '3': 3, '4': 4, '5': 5,
               '6': 6, '7': 7, '8': 8, '9': 9,
               'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}

SUITS_VALUES = {'s': 1, 'h': 2, 'd': 3, 'c': 4}


##########          以上是基础定义          ##########

##########          以下是工具函数（01）          ##########

# 01-1 定义将牌字符串转换为 Card 对象的函数
def str_to_card(card_str):
    rank_str = card_str[0]
    suit_str = card_str[1]
    rank = RANK_VALUES[rank_str]
    suit = SUITS_VALUES[suit_str]
    return Card(rank, suit)


# 01-2 牌的字符串表示转换为整数表示
def card_to_int(card_str):
    rank_index = RANKS.index(card_str[0])
    suit_index = SUITS.index(card_str[1])
    return rank_index * 4 + suit_index


# 01-3 整数表示转换为牌的字符串表示
def int_to_card(card_int):
    rank = RANKS[card_int // 4]
    suit = SUITS[card_int % 4]
    return rank + suit


# 01-4 手牌数值和
def sum_of_rank_values(hand):
    rank_sum = 0
    for card in hand:
        rank = card[:-1]
        if rank in RANK_VALUES:
            rank_sum += RANK_VALUES[rank]
    return rank_sum


# 01-5 选出5张牌，组成最大的一对
def get_one_pair_hand(board, hand):
    all_cards = hand + board
    # 统计每个牌面出现的次数
    rank_counts = {card[:-1]: 0 for card in all_cards}
    for card in all_cards:
        rank_counts[card[:-1]] += 1
    # 找出最大的对子牌面
    pairs = [rank for rank, count in rank_counts.items() if count >= 2]
    if not pairs:
        return []
    max_pair_rank = max(pairs, key=lambda r: RANK_VALUES[r])
    # 选出最大对子的两张牌
    pair_cards = [card for card in all_cards if card[:-1] == max_pair_rank][:2]
    # 选出剩余最大的三张牌
    rest_cards = sorted([card for card in all_cards if card[:-1] != max_pair_rank],
                        key=lambda c: RANK_VALUES[c[:-1]], reverse=True)[:3]
    return pair_cards + rest_cards


# 01-6 选出5张牌，组成最大的高牌
def get_high_card_hand(board, hand):
    all_cards = hand + board
    # 选出剩余最大的5张牌
    return sorted([card for card in all_cards],
                  key=lambda c: RANK_VALUES[c[:-1]], reverse=True)[:5]


# 01-7 选出5张牌，组成最大的葫芦
def get_full_house_hand(board, hand):
    all_cards = hand + board
    # 统计每个牌面出现的次数
    rank_counts = {card[:-1]: 0 for card in all_cards}
    for card in all_cards:
        rank_counts[card[:-1]] += 1
    # 找出所有三条和对子的牌面
    three_of_a_kinds = [rank for rank, count in rank_counts.items() if count >= 3]
    pairs = [rank for rank, count in rank_counts.items() if count >= 2]
    # 如果没有三条或者没有对子，无法组成葫芦，返回空列表
    if not three_of_a_kinds or not pairs:
        return []
    # 找出最大的三条牌面
    max_three_rank = max(three_of_a_kinds, key=lambda r: RANK_VALUES[r])
    # 找出除了最大三条牌面之外的最大对子牌面
    non_max_three_pairs = [rank for rank in pairs if rank != max_three_rank]
    if non_max_three_pairs:
        max_pair_rank = max(non_max_three_pairs, key=lambda r: RANK_VALUES[r])
    else:
        # 如果没有其他对子，且最大三条有多余的牌可以组成对子，就用最大三条中的牌组成对子
        if rank_counts[max_three_rank] >= 5:
            max_pair_rank = max_three_rank
        else:
            return []
    # 选出最大三条的三张牌
    three_cards = [card for card in all_cards if card[:-1] == max_three_rank][:3]
    # 选出最大对子的两张牌
    pair_cards = [card for card in all_cards if card[:-1] == max_pair_rank]
    if max_pair_rank == max_three_rank:
        # 如果对子是从最大三条中选的，要排除已经选入三条的牌
        remaining_three_cards = [card for card in pair_cards if card not in three_cards]
        pair_cards = remaining_three_cards[:2]
    else:
        pair_cards = pair_cards[:2]
    return three_cards + pair_cards


# 01-8 获取最大值牌
def get_max_value_hands(hands):
    if len(hands) > 0:
        groups = groupby(sorted(hands, key=sum_of_rank_values, reverse=True), key=sum_of_rank_values)
        return list(next(groups)[1])
    else:
        return []


# 01-9 获取顺子最大牌值
def get_max_straight_value(cards):
    max_value = 0
    # 生成所有可能的 5 张牌的组合
    for combo in combinations(cards, 5):
        ranks = [card_to_int(card) // 4 for card in combo]
        # 检查当前组合是否为顺子
        if is_straight_ranks(ranks):
            if sorted(ranks) == [0, 1, 2, 3, 12]:
                max_value = 3
            elif max(ranks) > max_value:
                max_value = max(ranks)
    return max_value


# 01-10 获取最大顺子牌
def get_max_value_straight_hands(hands):
    if len(hands) > 0:
        groups = groupby(sorted(hands, key=get_max_straight_value, reverse=True), key=get_max_straight_value)
        return list(next(groups)[1])
    else:
        return []


# 01-11 获取同花顺最大牌值
def get_max_straight_flush_value(cards):
    max_value = 0
    # 生成所有可能的 5 张牌的组合
    for combo in combinations(cards, 5):
        ranks = [card_to_int(card) // 4 for card in combo]
        suits = [card_to_int(card) % 4 for card in combo]
        # 检查当前组合是否为同花顺
        if len(set(suits)) == 1 and is_straight_ranks(ranks):
            if sorted(ranks) == [0, 1, 2, 3, 12]:
                max_value = 3
            elif max(ranks) > max_value:
                max_value = max(ranks)
    return max_value


# 01-12 获取剩余可用牌
def get_remaining_cards(board, hand):
    used_cards = set(card_to_int(card) for card in board + hand)
    return [int_to_card(card) for card in range(52) if card not in used_cards]


# 01-13 判断给定牌型是否能组成更大牌型
def is_not_higher_hand(cards, hand_name):
    if hand_name == 'Straight flush':
        return not is_royal_flush(cards)
    elif hand_name == 'Four of a kind':
        return not is_royal_flush(cards) and not is_straight_flush(cards)
    elif hand_name == 'Full house':
        return not is_royal_flush(cards) and not is_straight_flush(cards) and not is_four_of_a_kind(cards)
    elif hand_name == 'Flush':
        return not is_royal_flush(cards) and not is_straight_flush(cards) and not is_four_of_a_kind(
            cards) and not is_full_house(cards)
    elif hand_name == 'Straight':
        return not is_royal_flush(cards) and not is_straight_flush(cards) and not is_four_of_a_kind(
            cards) and not is_full_house(cards) and not is_flush(cards)
    elif hand_name == 'Three of a kind':
        return not is_royal_flush(cards) and not is_straight_flush(cards) and not is_four_of_a_kind(
            cards) and not is_full_house(cards) and not is_flush(cards) and not is_straight(cards)
    elif hand_name == 'Two pair':
        return not is_royal_flush(cards) and not is_straight_flush(cards) and not is_four_of_a_kind(
            cards) and not is_full_house(cards) and not is_flush(cards) and not is_straight(
            cards) and not is_three_of_a_kind(cards)
    elif hand_name == 'One pair':
        return not is_royal_flush(cards) and not is_straight_flush(cards) and not is_four_of_a_kind(
            cards) and not is_full_house(cards) and not is_flush(cards) and not is_straight(
            cards) and not is_three_of_a_kind(cards) and not is_two_pair(cards)
    elif hand_name == 'High card':
        return not is_royal_flush(cards) and not is_straight_flush(cards) and not is_four_of_a_kind(
            cards) and not is_full_house(cards) and not is_flush(cards) and not is_straight(
            cards) and not is_three_of_a_kind(cards) and not is_two_pair(cards) and not is_one_pair(cards)
    else:
        return None


# 01-14 根据牌型返回名称，如果满足更高牌型，则不再判断是否满足更低
def get_hand_name(hand):
    if is_royal_flush(hand):
        return "Royal flush"
    elif is_straight_flush(hand):
        return "Straight flush"
    elif is_four_of_a_kind(hand):
        return "Four of a kind"
    elif is_full_house(hand):
        return "Full house"
    elif is_flush(hand):
        return "Flush"
    elif is_straight(hand):
        return "Straight"
    elif is_three_of_a_kind(hand):
        return "Three of a kind"
    elif is_two_pair(hand):
        return "Two pair"
    elif is_one_pair(hand):
        return "One pair"
    else:
        return "High card"


# 01-15 根据花色，返回皇家同花顺组合
def get_royal_flush_hands_by_suit(suit):
    if suit == 's':
        return ['Ts', 'Js', 'Qs', 'Ks', 'As']
    elif suit == 'h':
        return ['Th', 'Jh', 'Qh', 'Kh', 'Ah']
    elif suit == 'c':
        return ['Tc', 'Jc', 'Qc', 'Kc', 'Ac']
    else:
        return ['Td', 'Jd', 'Qd', 'Kd', 'Ad']


# 01-16 对多组手牌组合进行去重排序
def get_deduplication_sorted_hands(hands):
    # 结果去重
    unique_dict = {tuple(sub_list): sub_list for sub_list in hands}
    unique_hands = list(unique_dict.values())

    # 结果排序
    sorted_hands = sorted([sorted(sub_list, key=card_to_int) for sub_list in unique_hands],
                          key=lambda x: [card_to_int(card) for card in x])

    return sorted_hands


# 01-17 对一组手牌组合进行去重排序
def get_deduplication_sorted_hand(hands):
    def custom_sort_key(card):
        rank = card[:-1]
        suit = card[-1]
        return (RANK_VALUES[rank], SUITS_VALUES[suit])

    return sorted(set(hands), key=custom_sort_key)


# 01-18 根据花色，返回同花组合
def get_flush_hands_by_suit(suit):
    if suit == 's':
        return ['2s', '3s', '4s', '5s', '6s', '7s', '8s', '9s', 'Ts', 'Js', 'Qs', 'Ks', 'As']
    elif suit == 'h':
        return ['2h', '3h', '4h', '5h', '6h', '7h', '8h', '9h', 'Th', 'Jh', 'Qh', 'Kh', 'Ah']
    elif suit == 'c':
        return ['2c', '3c', '4c', '5c', '6c', '7c', '8c', '9c', 'Tc', 'Jc', 'Qc', 'Kc', 'Ac']
    else:
        return ['2d', '3d', '4d', '5d', '6d', '7d', '8d', '9d', 'Td', 'Jd', 'Qd', 'Kd', 'Ad']


# 01-19 排除会组成更高牌型的手牌组合
def get_no_higher_hands(board, hands, hand_name):
    good_hands = []

    for hand in hands:
        if is_not_higher_hand(board + hand, hand_name):
            good_hands.append(hand)

    return good_hands


# 01-20 排除会组成更高牌型的补牌组合
def get_no_higher_outs(board, hand, outs, hand_name):
    good_outs = []

    for out in outs:
        if is_not_higher_hand(board + hand + out, hand_name):
            good_outs.append(out)

    return good_outs


# 01-21 获取多张牌中N张重复牌的组合，例如获取对子的组合或三条的组合
def get_n_of_a_kind_cards(cards, n):
    rank_count = Counter(card[:-1] for card in cards)
    result = []
    for rank, count in rank_count.items():
        if count == n:
            current_pair = [card for card in cards if card[:-1] == rank]
            result.append(current_pair)
    return result


# 01-22 获取给定牌的其他花色的牌
def get_other_suits_cards(cards):
    if not cards:
        return []

    # 扁平化处理并提取牌面和花色
    flat_cards = [card for sublist in (cards if isinstance(cards[0], list) else [cards]) for card in sublist]
    rank_suits = {card[:-1]: set() for card in flat_cards}

    # 收集每种牌面已有的花色
    for card in flat_cards:
        rank, suit = card[:-1], card[-1]
        rank_suits[rank].add(suit)

    # 生成剩余花色组合
    return [f"{rank}{suit}" for rank, suits in rank_suits.items() for suit in SUITS if suit not in suits]


# 01-23 获取给定牌的最多花色
def get_most_common_suit(cards):
    suit_count = {}
    for card in cards:
        suit = card[1]
        if suit in suit_count:
            suit_count[suit] += 1
        else:
            suit_count[suit] = 1
    return max(suit_count, key=suit_count.get)


# 01-24 获取手牌中给定花色最大的牌
def get_max_rank_suit_card(hands, given_suit):
    max_rank = -1
    max_card = None
    for hand in hands:
        for card in hand:
            rank = card[0]
            suit = card[1]
            rank_value = RANK_VALUES[rank]
            if rank_value > max_rank and suit == given_suit:
                max_rank = rank_value
                max_card = card
    return max_card


# 01-25 获取给定牌中的最大值
def get_max_rank(cards):
    ranks = [RANK_VALUES[card[:-1]] for card in cards]
    return max(ranks)


# 01-26 获取N张成顺的牌值
def get_n_card_straight_missing_rank_values(board, n):
    board_set = {RANK_VALUES[card[0]] for card in board}
    # 生成常规顺子和轮子顺子
    candidates = [list(range(start, start + 5)) for start in range(2, 11)] + [[2, 3, 4, 5, 14]]
    return [
        [v for v in candidate if v not in board_set]
        for candidate in candidates
        if len([v for v in candidate if v not in board_set]) == n
    ]


# 01-27 根据指定牌值和花色获取牌
def get_cards_by_ranks_and_suit(ranks, suit):
    reverse_rank_values = {value: key for key, value in RANK_VALUES.items()}
    return [[reverse_rank_values[value] + suit for value in sublist] for sublist in ranks]


# 01-28 根据指定牌值获取牌
def get_cards_by_ranks(ranks):
    reverse_rank_values = {value: key for key, value in RANK_VALUES.items()}
    all_hands = []
    suits = list(SUITS_VALUES.keys())
    for sublist in ranks:
        # 生成当前子列表所有可能的花色组合
        suit_combinations = product(suits, repeat=len(sublist))
        for suit_combination in suit_combinations:
            hand = [reverse_rank_values[value] + suit for value, suit in zip(sublist, suit_combination)]
            all_hands.append(hand)
    return all_hands


# 01-29 判断一手牌是否在多手牌中
def is_hand_in_hands(hand, hands):
    return any(set(sublist) == set(hand) for sublist in hands)


# 01-30 判断给定牌中是否有N张相同花色的牌
def check_same_suit(cards, n):
    suit_counter = Counter(card[-1] for card in cards)
    for suit, count in suit_counter.items():
        if count == n:
            return suit
    return None


# 01-31 获取排除指定花色牌中的部分牌后，还剩余的同花色的牌
def get_missing_cards_by_suit(cards, suit):
    existing = {card for card in cards if card.endswith(suit)}
    all_possible = {rank + suit for rank in RANK_VALUES}
    return list(all_possible - existing)


# 01-32 获取给定牌中，除去指定花色的其他牌
def get_cards_except_suit(cards, suit):
    return [card for card in cards if card[-1] != suit]


# 01-33 获取给定牌中的所有对子
def get_pairs(cards):
    return [list(pair) for rank in set(card[:-1] for card in cards)
            for pair in combinations([c for c in cards if c[:-1] == rank], 2)]


# 01-34 获取牌中指定花色的牌
def get_cards_by_suit(cards, suit):
    return [card for card in cards if card[-1] == suit]


# 01-35 获取两个列表组合后的列表
def get_combo_from_two_list(a, b):
    return [list(pair) for pair in product(a, b)]


# 01-36 获取给定牌中的任意两两组合
def get_combo_from_one_list(cards):
    return [list(pair) for pair in combinations(cards, 2)]


# 01-37 获取一维列表
def get_flat_cards(cards):
    return [item for sublist in cards for item in sublist]


# 01-38 计算手牌与公共牌组成最大牌型的强度
def get_hand_strength(board, hand):
    # 转换为 Card 对象列表
    hold_cards = [str_to_card(card) for card in hand]
    community_cards = [str_to_card(card) for card in board]

    return HandEvaluator.evaluate_hand(hold_cards, community_cards)


# 01-39 判断给定牌是否能组成最大顺子
def is_max_straight(cards):
    for combo in combinations(cards, 5):
        ranks = [card_to_int(card) // 4 for card in combo]
        sorted_ranks = sorted(ranks)
        if sorted_ranks == [8, 9, 10, 11, 12]:
            return True
    return False


# 01-40 生成随机的N组公共牌
def generate_community_cards(n):
    all_cards = [rank + suit for rank in RANKS for suit in SUITS]
    result = []
    for _ in range(n):
        # 随机选择 3 到 5 张牌
        num_cards = random.randint(3, 5)
        selected_cards = random.sample(all_cards, num_cards)
        result.append(selected_cards)
    return result


# 01-41 生成随机的排除公共牌的N组手牌
def generate_hand_cards(n, board):
    all_cards = [rank + suit for rank in RANKS for suit in SUITS]
    all_cards = list(set(all_cards) - set(board))
    result = []
    for _ in range(n):
        selected_cards = random.sample(all_cards, 2)
        result.append(selected_cards)
    return result


# 01-42 获取多个单张成同花，同花顺，皇家同花顺手牌中的相同牌
def get_common_element_in_flush_hands(hands):
    element_count = {}
    for sublist in hands:
        for element in sublist:
            if element in element_count:
                return [element]
            element_count[element] = 1

    return "No common element in flush hands"


# 01-43 获取多个单张成顺手牌中的相同牌
def find_common_element_in_straight_hands(hands):
    # 去掉每个元素的第二个字符
    new_hands = [[item[0] for item in sub_list] for sub_list in hands]

    # 去重
    unique_card = []
    for sub_list in new_hands:
        if sub_list not in unique_card:
            unique_card.append(sub_list)

    element_count = {}
    for sublist in unique_card:
        for element in sublist:
            if element in element_count:
                return [element]
            element_count[element] = 1

    return "No common element in straight hands"


# 01-44 获取手牌与公共牌组成一对牌型的分类
def get_one_pair_type(board, hand):
    """
    判断一对的类型，精确识别不同强度的踢脚：
    1. 手牌必须与公共牌形成顶对
    2. 踢脚牌是前两大 → Top pair top kicker
    3. 踢脚牌是第3-5大 → Top pair medium kicker
    4. 其他情况 → Top pair weak kicker
    """
    # 合并公共牌和手牌
    all_cards = board + hand

    # 提取牌面等级并统计出现次数
    rank_counts = {}
    for card in all_cards:
        rank = card[0]
        rank_counts[rank] = rank_counts.get(rank, 0) + 1

    # 找到所有对子
    pairs = [rank for rank, count in rank_counts.items() if count == 2]

    # 如果没有对子，返回None
    if not pairs:
        return None

    # 定义牌面等级顺序
    rank_order = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']

    # 找到最大的对子
    max_pair_rank = max(pairs, key=lambda x: rank_order.index(x))

    # 获取公共牌中的最大牌面等级
    board_ranks = [card[0] for card in board]
    highest_board_rank = max(board_ranks, key=lambda x: rank_order.index(x))

    # 确定对子的类型（基于公共牌面）
    if max_pair_rank == highest_board_rank:
        pair_type = "Top pair"
    else:
        # 计算公共牌中比当前对子大的牌的数量
        higher_ranks = [r for r in board_ranks if rank_order.index(r) > rank_order.index(max_pair_rank)]

        if len(higher_ranks) == 0:
            pair_type = "Top pair"
        elif len(higher_ranks) == 1:
            pair_type = "Medium pair"
        else:
            pair_type = "Weak pair"

    # 仅对顶对检查踢脚
    if pair_type == "Top pair":
        # 提取手牌中未参与对子的牌作为踢脚
        kicker_rank = None
        for card in hand:
            if card[0] != max_pair_rank:
                kicker_rank = card[0]
                break

        # 如果没有找到踢脚牌（理论上不可能）
        if kicker_rank is None:
            return "Top pair weak kicker"

        # 获取公共牌中除对子外的其他牌值
        board_non_pair_ranks = [r for r in board_ranks if r != max_pair_rank]

        # 获取所有可能的牌值（除对子外），按从大到小排序
        possible_ranks = [r for r in reversed(rank_order) if r != max_pair_rank]

        # 计算每个牌值的排名（排除公共牌中已有的）
        kicker_rank_index = None
        current_rank = 0
        for rank in possible_ranks:
            if rank not in board_non_pair_ranks:
                current_rank += 1
                if rank == kicker_rank:
                    kicker_rank_index = current_rank
                    break

        # 根据排名确定踢脚类型
        if kicker_rank_index is not None:
            if kicker_rank_index == 1:
                return "Top pair top kicker"
            elif 2 <= kicker_rank_index <= 3:
                return "Top pair good kicker"
            elif 4 <= kicker_rank_index <= 5:
                return "Top pair medium kicker"
            else:
                return "Top pair weak kicker"
        else:
            return "Top pair weak kicker"

    # 中对和弱对直接返回
    return pair_type


# 01-45 获取手牌与公共牌组成两对牌型的分类；***Flop手对会返回bottom two pair***
def get_two_pair_type(board, hand):
    # 合并公共牌和手牌
    all_cards = board + hand

    # 提取牌面等级并统计出现次数（所有牌）
    rank_counts = {}
    for card in all_cards:
        rank = card[0]
        rank_counts[rank] = rank_counts.get(rank, 0) + 1

    # 找到所有对子（出现次数为2的牌面）
    pairs = [rank for rank, count in rank_counts.items() if count == 2]

    # 如果对子数量不足2个，返回None
    if len(pairs) < 2:
        return None

    # 定义牌面等级顺序（从低到高）
    rank_order = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']

    # 按牌面等级从高到低排序对子
    sorted_pairs = sorted(pairs, key=lambda x: rank_order.index(x), reverse=True)
    top_pair = sorted_pairs[0]
    bottom_pair = sorted_pairs[1]

    # 提取公共牌的等级统计（用于判断公共牌中的对子和单牌）
    board_rank_counts = {}
    for card in board:
        rank = card[0]
        board_rank_counts[rank] = board_rank_counts.get(rank, 0) + 1

    # 公共牌中的对子（出现次数≥2的牌面）
    board_pairs = [rank for rank, count in board_rank_counts.items() if count >= 2]
    # 公共牌中的单牌（出现次数=1的牌面）
    board_singles = [rank for rank, count in board_rank_counts.items() if count == 1]

    # 判断手牌是否为对子
    is_hand_pair = (len(hand) == 2) and (hand[0][0] == hand[1][0])
    hand_pair_rank = hand[0][0] if is_hand_pair else None

    # 核心修改逻辑：手牌为对子且同时大于公共牌所有对子和所有单牌时，返回Top two pair
    if is_hand_pair and (board_pairs or board_singles):
        # 计算公共牌中最大的牌（包括对子和单牌）
        all_board_ranks = list(board_rank_counts.keys())
        max_board_rank = max(all_board_ranks, key=lambda x: rank_order.index(x))

        # 检查手牌对子是否大于公共牌中最大的牌（包括所有对子和单牌）
        if rank_order.index(hand_pair_rank) > rank_order.index(max_board_rank):
            return "Top two pair"

    # 获取公共牌中的牌面等级（用于原有逻辑判断）
    board_ranks = [card[0] for card in board]
    sorted_board_ranks = sorted(board_ranks, key=lambda x: rank_order.index(x), reverse=True)
    unique_board_ranks = list(dict.fromkeys(sorted_board_ranks))  # 去重并保持顺序

    # 提取公共牌最大和次大牌面
    highest_board_rank = unique_board_ranks[0] if len(unique_board_ranks) >= 1 else None
    second_highest_board_rank = unique_board_ranks[1] if len(unique_board_ranks) >= 2 else None

    # 原有Top two pair判断逻辑（两对均为公共牌最大的两个牌面）
    if (highest_board_rank is not None and top_pair == highest_board_rank and
            second_highest_board_rank is not None and bottom_pair == second_highest_board_rank):
        return "Top two pair"

    # 高低两对（一对为公共牌最大牌，另一对为小牌）
    elif (highest_board_rank is not None and top_pair == highest_board_rank and
          bottom_pair != highest_board_rank):
        return "Top and bottom two pair"

    # 底两对（两对均不是公共牌最大牌）
    else:
        return "Bottom two pair"


# 01-46 判断是否是后门花听牌
def is_backdoor_flush_draw(board, hand):
    # 检查公共牌是否为单花色
    board_suits = {card[-1] for card in board}
    if len(board_suits) == 1:
        return False  # 公共牌为单花色，不符合条件

    # 合并公共牌和手牌，统计各花色数量
    all_cards = board + hand
    suit_counts = {}
    for card in all_cards:
        suit = card[-1]
        suit_counts[suit] = suit_counts.get(suit, 0) + 1

    # 检查是否有花色恰好有3张牌
    return any(count == 3 for count in suit_counts.values())


# 01-47 判断是否是后门顺听牌
def is_backdoor_straight_draw(board, hand):
    """
    判断是否为后门顺听牌：
    1. 检查公共牌+手牌中是否存在任意4张牌与1张补牌组成顺子（若是则返回False）；
    2. 若不存在上述情况，检查是否存在任意3张牌与2张补牌组成顺子（若是则返回True）。
    """
    all_cards = board + hand
    rank_map = {'A': 14, 'K': 13, 'Q': 12, 'J': 11, 'T': 10, **{str(n): n for n in range(2, 10)}}
    ranks = [rank_map[card[0]] for card in all_cards]

    # 检查是否存在4张牌与1张补牌组成顺子（前门顺听牌）
    from itertools import combinations

    for combo in combinations(ranks, 4):
        missing_ranks = set(range(2, 15)) - set(combo)  # 不在当前组合中的牌

        # 检查每种可能的顺子结构
        for s_start in range(2, 11):  # 顺子起始点：2-10
            straight = set(range(s_start, s_start + 5))  # 完整顺子
            required = straight - set(combo)  # 缺失的牌

            # 如果缺失的牌正好是1张，且这张牌存在于missing_ranks中
            if len(required) == 1 and required.issubset(missing_ranks):
                return False  # 存在前门顺听牌，返回False

        # 处理A-2-3-4-5的特殊情况
        low_straight = {1, 2, 3, 4, 5}  # A视为1
        combo_with_low_a = {r if r != 14 else 1 for r in combo}
        required_low = low_straight - combo_with_low_a

        if len(required_low) == 1:
            # 检查缺失的牌是否存在（注意：1在原始牌中是14）
            if (1 in required_low and 14 not in combo) or \
                    (required_low.pop() in missing_ranks):
                return False  # 存在前门顺听牌，返回False

    # 检查是否存在3张牌与2张补牌组成顺子（后门顺听牌）
    for combo in combinations(ranks, 3):
        missing_ranks = set(range(2, 15)) - set(combo)  # 不在当前组合中的牌

        # 检查每种可能的顺子结构
        for s_start in range(2, 11):
            straight = set(range(s_start, s_start + 5))
            required = straight - set(combo)  # 缺失的牌

            # 如果缺失的牌正好是2张，且这两张牌都存在于missing_ranks中
            if len(required) == 2 and required.issubset(missing_ranks):
                return True

        # 处理A-2-3-4-5的特殊情况
        low_straight = {1, 2, 3, 4, 5}
        combo_with_low_a = {r if r != 14 else 1 for r in combo}
        required_low = low_straight - combo_with_low_a

        if len(required_low) == 2:
            # 检查缺失的两张牌是否都存在（注意：1在原始牌中是14）
            valid = True
            for rank in list(required_low):  # 复制集合避免迭代中修改
                if rank == 1:
                    if 14 in combo:
                        valid = False
                        break
                elif rank not in missing_ranks:
                    valid = False
                    break
            if valid:
                return True

    return False


# 01-48 判断是否是坚果花听牌
def is_nut_flush_draw(board, hand):
    """
    判断是否为坚果同花听牌：
    1. 手牌+公共牌中至少有4张同花色（补1张可成同花）；
    2. 手牌中包含当前同花中未出现的最大牌或次大牌（考虑所有13张牌）。
    """
    # 合并手牌和公共牌，提取花色及牌值
    all_cards = board + hand
    suit_groups = {}
    rank_map = {'A': 14, 'K': 13, 'Q': 12, 'J': 11, 'T': 10, **{str(n): n for n in range(2, 10)}}

    for card in all_cards:
        suit = card[-1]
        rank = card[0]
        value = rank_map[rank]
        if suit not in suit_groups:
            suit_groups[suit] = {'ranks': [], 'values': []}
        suit_groups[suit]['ranks'].append(rank)
        suit_groups[suit]['values'].append(value)

    # 筛选出至少有4张的花色（听牌条件：补1张可成同花）
    potential_suits = [suit for suit, data in suit_groups.items() if len(data['values']) >= 4]

    if not potential_suits:
        return False  # 无同花听牌

    # 遍历每个可能的同花听牌花色
    for suit in potential_suits:
        hand_suit_values = [rank_map[card[0]] for card in hand if card[-1] == suit]
        data = suit_groups[suit]
        sorted_values = sorted(data['values'], reverse=True)  # 降序排列牌值
        unique_values = list(filter(lambda x: x not in set(hand_suit_values), set(sorted_values)))  # 去重后的牌值

        # 公共牌中的同花色牌值
        board_suit_values = [rank_map[card[0]] for card in board if card[-1] == suit]

        # 计算手牌中的同花色牌值
        if not hand_suit_values:
            continue  # 手牌中无该花色，无法组成坚果听牌

        # 所有可能的牌值（2-14）
        all_possible_values = list(range(2, 15))

        # 排除已出现的牌值，得到剩余可补牌值，并按降序排列
        remaining_values = sorted([v for v in all_possible_values if v not in unique_values], reverse=True)

        # 当前同花的最大两张剩余牌（降序排列）
        if len(remaining_values) >= 2:
            top_two = remaining_values[:2]
        elif len(remaining_values) == 1:
            top_two = [remaining_values[0]]
        else:
            continue  # 无剩余牌可补，无法构成坚果听牌

        # 检查手牌是否包含至少一张最大两张牌
        if any(hand_val in top_two for hand_val in hand_suit_values):
            return True

    return False


# 01-49 判断是否是坚果顺听牌
def is_nut_straight_draw(board, hand):
    """
    判断是否为坚果顺子听牌：
    1. 找出所有可能的补牌形成顺子抽牌（排除已出现的牌）
    2. 确定最大顺子对应的补牌
    3. 将补牌加入原始公共牌形成新公共牌
    4. 检查是否存在未使用的牌能与新公共牌组成更大顺子
    """
    rank_map = {'A': 14, 'K': 13, 'Q': 12, 'J': 11, 'T': 10, **{str(n): n for n in range(2, 10)}}

    # 原始公共牌的牌值
    board_ranks = {rank_map[card[0]] for card in board}
    # 所有已使用的牌值（公共牌+手牌）
    all_used = {rank_map[card[0]] for card in board + hand}

    # 处理A-2-3-4-5的特殊情况
    def adjust_aces(ranks_set):
        ranks = list(ranks_set)
        if 14 in ranks and 2 in ranks and 3 in ranks and 4 in ranks:
            return ranks + [1]  # 添加A作为1的情况
        return ranks

    adjusted_ranks = adjust_aces(all_used)

    # 步骤1: 找出所有可能的补牌（排除已出现的牌）
    def find_potential_outs(ranks_list, used_values):
        outs = set()
        sorted_ranks = sorted(ranks_list)

        # 开放式顺子听牌（4张连续，补首尾）
        for i in range(len(sorted_ranks) - 3):
            if sorted_ranks[i + 3] - sorted_ranks[i] == 3:
                if sorted_ranks[i] - 1 >= 2 and (sorted_ranks[i] - 1) not in used_values:
                    outs.add(sorted_ranks[i] - 1)
                if sorted_ranks[i + 3] + 1 <= 14 and (sorted_ranks[i + 3] + 1) not in used_values:
                    outs.add(sorted_ranks[i + 3] + 1)

        # 缺口顺子听牌（3张连续，补中间）
        for i in range(len(sorted_ranks) - 2):
            if sorted_ranks[i + 2] - sorted_ranks[i] == 2:
                needed = sorted_ranks[i] + 1
                if needed not in used_values:
                    outs.add(needed)

        # 两组2张连续（中间缺一张，补中间）
        for i in range(len(sorted_ranks) - 1):
            if sorted_ranks[i + 1] - sorted_ranks[i] == 1:
                for j in range(i + 1, len(sorted_ranks) - 1):
                    if sorted_ranks[j + 1] - sorted_ranks[j] == 1 and sorted_ranks[j] - sorted_ranks[i + 1] == 2:
                        needed = sorted_ranks[i + 1] + 1
                        if needed not in used_values:
                            outs.add(needed)

        return outs

    all_possible_outs = find_potential_outs(adjusted_ranks, all_used)

    if not all_possible_outs:
        return False

    # 步骤2: 确定每个补牌能形成的最大顺子
    def calculate_max_straight(new_rank, used_values):
        combined = sorted(adjusted_ranks + [new_rank])
        max_straight = 0

        # 检查标准顺子
        for i in range(len(combined) - 4):
            if combined[i + 4] - combined[i] == 4:
                current_high = combined[i + 4]
                # 处理A-2-3-4-5的情况
                if current_high == 14 and 1 in combined and 2 in combined and 3 in combined and 4 in combined:
                    current_high = 5  # A-2-3-4-5的最大牌是5
                max_straight = max(max_straight, current_high)

        # 单独检查A-2-3-4-5
        if 1 in combined and 2 in combined and 3 in combined and 4 in combined and 5 in combined:
            max_straight = max(max_straight, 5)

        return max_straight

    max_straight_info = {out: calculate_max_straight(out, all_used) for out in all_possible_outs}
    if not max_straight_info:
        return False

    # 找到最大顺子及其补牌
    max_straight_val = max(max_straight_info.values())
    key_outs = [out for out, val in max_straight_info.items() if val == max_straight_val]

    # 步骤3-4: 检查新公共牌是否可能被更大顺子击败
    all_possible_ranks = set(range(2, 15)) | {1}  # 所有可能牌值（含A=1）

    for out in key_outs:
        # 仅使用原始公共牌的牌值加上补牌
        new_board_ranks = sorted(board_ranks | {out})
        # 处理A-2-3-4-5的特殊情况
        new_board_low_ace = new_board_ranks.copy()
        if 14 in new_board_low_ace:
            new_board_low_ace.remove(14)
            new_board_low_ace.append(1)

        # 步骤4: 检查是否存在未使用的牌能组成更大顺子
        can_be_beaten = False

        # 遍历所有可能的顺子起始点（考虑补1或2张牌）
        for start in range(1, 11):  # 顺子起始点1(A)-10
            straight = set(range(start, start + 5))
            # 转换A=14的情况
            if 1 in straight:
                straight.remove(1)
                straight.add(14)

            # 计算形成该顺子需要的牌
            needed_cards = straight - set(new_board_ranks)
            # 允许使用未出现的牌（最多2张，因德州最多补2张牌）
            if len(needed_cards) <= 2 and needed_cards.issubset(all_possible_ranks - all_used):
                # 检查该顺子的最大牌是否大于当前最大顺子
                straight_high = max(straight) if 14 not in straight else 5  # A-5顺子最大牌为5
                if straight_high > max_straight_val:
                    can_be_beaten = True
                    break

        if not can_be_beaten:
            # 检查手牌是否参与当前顺子的形成
            hand_ranks = {rank_map[card[0]] for card in hand}
            for s in [max_straight_val, max_straight_val - 1]:  # 检查最大和次大顺子参与情况
                if s == 5:  # A-5顺子
                    if all(r in new_board_low_ace + list(hand_ranks) for r in [1, 2, 3, 4, 5]):
                        if any(r in hand_ranks for r in [1, 2, 3, 4, 5]):
                            return True
                else:
                    straight_cards = set(range(s - 4, s + 1))
                    if 14 in straight_cards:
                        straight_cards.remove(14)
                        straight_cards.add(1)
                    if any(r in hand_ranks for r in straight_cards):
                        return True

    return False


# 01-50 判断是否是牌面超对
def is_overpair(board, hand):
    """
    判断手牌是否为超对：
    1. 手牌必须是对子
    2. 公共牌中不能有对子
    3. 手牌的对子值必须大于公共牌中的最大牌值
    """
    # 映射牌面值到数值
    rank_map = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8,
                '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}

    # 检查手牌是否为对子
    hand_ranks = [rank_map[card[0]] for card in hand]
    if len(set(hand_ranks)) != 1:
        return False  # 手牌不是对子

    hand_pair_rank = hand_ranks[0]  # 对子的值

    # 检查公共牌中是否有对子
    board_ranks = [rank_map[card[0]] for card in board]
    #     if len(set(board_ranks)) != len(board_ranks):
    #         return False  # 公共牌中有对子或更高

    # 检查公共牌中的最大牌值
    max_board_rank = max(board_ranks)

    # 判断手牌对子是否大于公共牌最大牌
    return hand_pair_rank > max_board_rank


# 01-51 判断是否是牌面两高张
def is_two_highcards(board, hand):
    """
    判断手牌是否为两高张：
    1. 手牌必须不是对子
    2. 手牌的两张牌值都必须大于公共牌中的最大牌值
    """
    # 映射牌面值到数值
    rank_map = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8,
                '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}

    # 检查手牌是否不是对子
    hand_ranks = [rank_map[card[0]] for card in hand]
    if len(set(hand_ranks)) == 1:
        return False  # 手牌是对子

    # 检查公共牌中的最大牌值
    board_ranks = [rank_map[card[0]] for card in board]
    max_board_rank = max(board_ranks)

    # 判断手牌的两张牌是否都大于公共牌最大牌
    return all(rank > max_board_rank for rank in hand_ranks)


# 01-52 判断是否是牌面A高张
def is_ace_high(board, hand):
    """
    判断手牌是否为A高牌：
    1. 手牌必须不是对子
    2. 手牌必须包含一张A
    3. 公共牌中不能有A
    """
    # 映射牌面值到数值
    rank_map = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8,
                '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}

    # 检查手牌是否不是对子
    hand_ranks = [rank_map[card[0]] for card in hand]
    if len(set(hand_ranks)) == 1:
        return False  # 手牌是对子

    # 检查手牌中是否有A
    has_ace = any(card[0] == 'A' for card in hand)
    if not has_ace:
        return False

    # 检查公共牌中是否有A
    board_ranks = [card[0] for card in board]
    return 'A' not in board_ranks


# 01-53 判断Hero手牌是否是手对
def is_pocket_pair(hand):
    """
    判断手牌是否为A高牌：
    1. 手牌必须不是对子
    2. 手牌必须包含一张A
    3. 公共牌中不能有A
    """
    # 映射牌面值到数值
    rank_map = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8,
                '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}

    # 检查手牌是否不是对子
    hand_ranks = [rank_map[card[0]] for card in hand]
    if len(set(hand_ranks)) == 1:
        return True  # 手牌是对子
    else:
        return False


# 01-54 判断前门同花听牌是否中牌
def is_front_door_flush_draw_made(board):
    if len(board) == 3:
        return False

    # 定义需要检查的索引组合
    check_combinations = [
        (0, 1, 3),  # Flop前两张与Turn
        (0, 2, 3),  # Flops首尾两张与Turn
        (1, 2, 3),  # Flop后两张与Turn
    ]

    # 如果是5张牌的情况，添加与River的组合
    if len(board) == 5:
        check_combinations.extend([
            (0, 1, 4),  # Flop前两张与River
            (0, 2, 4),  # Flops首尾两张与River
            (1, 2, 4),  # Flop后两张与River
        ])

    # 检查每个组合是否能形成同花
    for combo in check_combinations:
        new_board = [board[i] for i in combo]
        if find_flush_hands(new_board):
            return True

    return False


# 01-55 判断前门顺子听牌是否中牌
def is_front_door_straight_draw_made(board):
    if len(board) == 3:
        return False

    # 定义需要检查的索引组合
    check_combinations = [
        (0, 1, 3),  # Flop前两张与Turn
        (0, 2, 3),  # Flops首尾两张与Turn
        (1, 2, 3),  # Flop后两张与Turn
    ]

    # 如果是5张牌的情况，添加与River的组合
    if len(board) == 5:
        check_combinations.extend([
            (0, 1, 4),  # Flop前两张与River
            (0, 2, 4),  # Flops首尾两张与River
            (1, 2, 4),  # Flop后两张与River
        ])

    # 检查每个组合是否能形成顺子
    for combo in check_combinations:
        new_board = [board[i] for i in combo]
        if find_straight_hands(new_board):
            return True

    return False


# 01-56 判断当前公共牌是否为潮湿牌面
def is_wet_board(board):
    """
    判断公共牌是否为潮湿牌面：
    1. 公共牌是3张或4张
    2. 包含两个或以上连续的牌（如67或9TJ）
    3. 存在至少两个同样花色的牌
    """

    # 提取牌面等级和花色
    rank_map = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8,
                '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}
    ranks = sorted([rank_map[card[0]] for card in board])
    suits = [card[1] for card in board]

    # 检查是否有连续的牌
    has_consecutive = False
    for i in range(len(ranks) - 1):
        if ranks[i + 1] - ranks[i] == 1:
            has_consecutive = True
            break

    # 检查是否有相同花色
    suit_counts = {}
    for suit in suits:
        suit_counts[suit] = suit_counts.get(suit, 0) + 1
    has_same_suit = any(count >= 2 for count in suit_counts.values())

    # 同时满足两个条件
    return has_consecutive and has_same_suit


# 01-57 判断当前公共牌是否为干燥牌面
def is_dry_board(board):
    """
    判断公共牌是否为潮湿牌面：
    1. 公共牌是3张或4张
    2. 包含两个或以上连续的牌（如67或9TJ）
    3. 存在至少两个同样花色的牌
    """

    # 提取牌面等级和花色
    rank_map = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8,
                '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}
    ranks = sorted([rank_map[card[0]] for card in board])
    suits = [card[1] for card in board]

    # 检查是否有连续的牌
    has_consecutive = False
    for i in range(len(ranks) - 1):
        if ranks[i + 1] - ranks[i] == 1:
            has_consecutive = True
            break

    # 检查是否有相同花色
    suit_counts = {}
    for suit in suits:
        suit_counts[suit] = suit_counts.get(suit, 0) + 1
    has_same_suit = any(count >= 2 for count in suit_counts.values())

    # 同时不满足两个条件
    return not has_consecutive and not has_same_suit


# 01-58 判断当前公共牌牌面等级类型
def get_board_rank_type(board):
    """
    判断公共牌的等级特点：
    1. 所有牌等级都是11及以上 → "All high cards board"
    2. 所有牌等级都是6及以下 → "All low cards board"
    3. 所有牌等级都是7-10之间 → "All medium cards board"
    4. 其他情况 → 返回具体牌数描述，如 "1 high card 2 medium cards 0 low cards board"
    """

    # 定义牌面等级映射
    rank_map = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8,
                '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}

    # 提取所有牌的数值等级
    ranks = [rank_map[card[0]] for card in board]

    # 分类统计
    high_count = sum(1 for r in ranks if r >= 11)
    medium_count = sum(1 for r in ranks if 7 <= r <= 10)
    low_count = sum(1 for r in ranks if r <= 6)

    # 检查是否所有牌都满足同一条件
    if high_count == len(ranks):
        return "All high cards board"
    elif low_count == len(ranks):
        return "All low cards board"
    elif medium_count == len(ranks):
        return "All medium cards board"
    else:
        # 生成具体牌数描述（处理单复数）
        high_text = f"{high_count} high card{'s' if high_count != 1 else ''}"
        medium_text = f"{medium_count} medium card{'s' if medium_count != 1 else ''}"
        low_text = f"{low_count} low card{'s' if low_count != 1 else ''}"
        return f"{high_text} {medium_text} {low_text} board"


# 01-59 判断当前公共牌牌面是否存在有意义的两对组合
def has_significant_two_pair_combination(board):
    """
    判断公共牌中是否存在有意义的两对手牌组合
    有意义的组合定义为包含以下牌面组合之一：
    (1) AK,AQ,AJ,AT,A9,A8,A7,A6,A5,A4,A3,A2;
    (2) KQ,KJ,KT,K9;
    (3) QJ,QT;
    (4) JT,J9;
    (5) T9;
    (6) 98;
    (7) 87;
    (8) 76;
    (9) 65;
    """
    if not board:
        return False

    # 提取公共牌的牌面（忽略花色）
    ranks = [card[0] for card in board]

    # 定义所有有意义的两牌组合
    significant_combinations = [
        {'A', 'K'}, {'A', 'Q'}, {'A', 'J'}, {'A', 'T'}, {'A', '9'},
        {'A', '8'}, {'A', '7'}, {'A', '6'}, {'A', '5'}, {'A', '4'},
        {'A', '3'}, {'A', '2'},

        {'K', 'Q'}, {'K', 'J'}, {'K', 'T'}, {'K', '9'},

        {'Q', 'J'}, {'Q', 'T'},

        {'J', 'T'}, {'J', '9'},

        {'T', '9'}, {'9', '8'}, {'8', '7'}, {'7', '6'},
        {'6', '5'}
    ]

    # 检查公共牌中是否存在任意有意义的组合
    for combination in significant_combinations:
        if combination.issubset(set(ranks)):
            return True

    return False


# 01-60 判断手牌中是否包含坚果阻断牌
def has_nuts_blocker(board, hand):
    """
    判断给定手牌中是否包含坚果阻断牌

    参数:
    hand (list): 玩家手牌，例如 ['As', 'Kd']
    nuts_blocker_result (tuple): find_nuts_blocker函数的返回结果，例如 ('Flush', [['Ks']])

    返回:
    bool: 手牌中是否包含至少一张坚果阻断牌
    """
    nuts_blocker_result = find_nuts_blocker(board)

    # 提取坚果阻断牌列表
    blocker_groups = flatten_list(nuts_blocker_result[1])  # 例如 [['Ks'], ['Ad', 'Ah']]

    # 将手牌转换为集合以便快速查找
    hand_set = set(hand)

    # 检查手牌是否包含任何坚果阻断牌组中的牌
    for blockers in blocker_groups:
        if blockers in hand_set:
            return True

    return False


def flatten_list(a):
    """
    将二维列表转换为一维列表，如果已是一维则保持不变

    参数:
    a (list): 可能是一维或二维列表

    返回:
    list: 处理后的一维列表
    """
    # 检查是否为二维列表（所有元素都是列表且长度为1）
    if isinstance(a, list) and all(isinstance(item, list) and len(item) == 1 for item in a):
        return [item[0] for item in a]
    # 对于一维列表或其他情况，直接返回原列表
    return a


# 01-61 判断手牌中是否包含坚果顺阻断牌
def has_nut_straight_blocker(board, hand):
    """
    判断给定手牌中是否包含坚果顺的核心阻断牌
    核心阻断牌指所有阻断牌组中共同的关键等级牌（如示例中的所有A的花色）
    """
    # 获取坚果顺的阻断牌组列表
    blocker_groups = find_max_straight_hands(board)
    if not blocker_groups:
        return False

    # 提取所有阻断牌组中包含的牌的等级，找到共同的关键等级（如示例中的'A'）
    # 步骤1：收集所有阻断牌的等级
    all_blocker_ranks = []
    for group in blocker_groups:
        group_ranks = [card[0] for card in group]  # 提取每张牌的等级（如'As'的等级是'A'）
        all_blocker_ranks.append(set(group_ranks))

    # 步骤2：找到所有组共有的等级（关键等级）
    if not all_blocker_ranks:
        return False
    common_ranks = all_blocker_ranks[0]
    for ranks in all_blocker_ranks[1:]:
        common_ranks.intersection_update(ranks)  # 取交集，找到所有组都包含的等级
    if not common_ranks:
        return False  # 无共同等级，不存在核心阻断牌

    # 步骤3：生成关键等级的所有可能牌（所有花色）
    suits = ['s', 'h', 'd', 'c']
    key_blockers = [f"{rank}{suit}" for rank in common_ranks for suit in suits]

    # 检查手牌是否包含任何核心阻断牌
    hand_set = set(hand)
    return any(blocker in hand_set for blocker in key_blockers)


# 01-62 判断手牌中是否包含坚果花阻断牌
def has_nut_flush_blocker(board, hand):
    """
    判断给定手牌中是否包含坚果同花的核心阻断牌
    核心阻断牌指所有阻断牌组中共同的关键牌（同一花色的关键等级）
    """
    # 获取坚果同花的阻断牌组列表
    blocker_groups = find_max_flush_hands(board)
    if not blocker_groups:
        return False

    # 提取所有阻断牌组中包含的牌，找到共同的关键牌（同一花色和等级）
    # 步骤1：收集所有阻断牌组的牌集合
    all_blocker_sets = [set(group) for group in blocker_groups]

    # 步骤2：找到所有组共有的牌（关键阻断牌）
    common_blockers = all_blocker_sets[0]
    for blk_set in all_blocker_sets[1:]:
        common_blockers.intersection_update(blk_set)  # 取交集，找到所有组都包含的牌
    if not common_blockers:
        return False  # 无共同阻断牌

    # 检查手牌是否包含任何核心阻断牌
    hand_set = set(hand)
    return any(blocker in hand_set for blocker in common_blockers)


# 01-63 判断公共牌的连接性
def get_board_connectivity(board):
    """
    判断公共牌面的连接程度：
    - 存在2张连续的牌 → "Low connected board"
    - 存在3张连续或2组2张连续的牌 → "Medium connected board"
    - 存在4张连续的牌 → "High connected board"
    - 否则 → "None connected board"
    """
    if len(board) < 2:
        return "None connected board"

    # 提取牌面等级并排序
    rank_map = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8,
                '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}
    ranks = sorted([rank_map[card[0]] for card in board])

    # 检查连续序列
    max_sequence = 0
    sequences = []
    current_start = 0

    for i in range(1, len(ranks)):
        if ranks[i] - ranks[i - 1] == 1:
            continue
        else:
            if i - current_start > 1:
                sequences.append(i - current_start)
                max_sequence = max(max_sequence, i - current_start)
            current_start = i

    # 检查最后一个序列
    if len(ranks) - current_start > 1:
        sequences.append(len(ranks) - current_start)
        max_sequence = max(max_sequence, len(ranks) - current_start)

    # 检查两组2连的情况
    two_sequences = sum(1 for s in sequences if s >= 2)

    if max_sequence >= 4:
        return "High connected board"
    elif max_sequence >= 3 or two_sequences >= 2:
        return "Medium connected board"
    elif max_sequence >= 2:
        return "Low connected board"
    else:
        return "None connected board"


# 01-64 判断公共牌是否存在同花抽牌
def has_flush_draw(board):
    """
    判断公共牌中是否存在同花抽牌（即是否有两张同样花色的牌）
    """

    # 统计每种花色的牌数
    suit_counts = {}
    for card in board:
        suit = card[1]  # 提取花色
        suit_counts[suit] = suit_counts.get(suit, 0) + 1

    # 检查是否有花色出现两次
    return any(count == 2 for count in suit_counts.values())


# 01-65 判断公共牌是否存在两头顺抽牌
def has_open_ended_straight_draw(board):
    """
    判断公共牌中是否存在两张连续的牌（非A2和AK），从而构成两头顺抽牌
    """

    # 提取牌面等级并排序（去重）
    rank_map = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8,
                '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}
    unique_ranks = sorted(set(rank_map[card[0]] for card in board))

    # 检查是否存在两张连续的牌（非A2和AK）
    for i in range(len(unique_ranks) - 1):
        if unique_ranks[i + 1] - unique_ranks[i] == 1:
            # 排除A2和AK的情况
            if not (unique_ranks[i] == 14 and unique_ranks[i + 1] == 2) and \
                    not (unique_ranks[i] == 13 and unique_ranks[i + 1] == 14):
                return True

    return False


# 01-66 判断后门同花听牌是否中牌
def is_back_door_flush_draw_made(board):
    if len(board) in [3, 4]:
        return False

    # 如果是5张牌的情况，添加与River的组合
    check_combinations = [
        (1, 2, 4),  # Turn前两张与River
        (1, 3, 4),  # Turn首尾两张与River
        (2, 3, 4),  # Turn后两张与River
    ]

    # 检查每个组合是否能形成同花
    for combo in check_combinations:
        new_board = [board[i] for i in combo]
        if find_flush_hands(new_board):
            return True

    return False


# 01-67 判断后门顺子听牌是否中牌
def is_back_door_straight_draw_made(board):
    if len(board) in [3, 4]:
        return False

    # 如果是5张牌的情况，添加与River的组合
    check_combinations = [
        (1, 2, 4),  # Turn前两张与River
        (1, 3, 4),  # Turn首尾两张与River
        (2, 3, 4),  # Turn后两张与River
    ]

    # 检查每个组合是否能形成同花
    for combo in check_combinations:
        new_board = [board[i] for i in combo]
        if find_straight_hands(new_board):
            return True

    return False


# 01-68 判断当前公共牌牌面是否存在有意义的成顺组合
def has_significant_straight_combination(straight_hands):
    """
    判断公共牌中是否存在有意义的两对手牌组合
    有意义的组合定义为包含以下牌面组合之一：
    (1) AK,AQ,AJ,AT,A5,A4,A3,A2;
    (2) KQ,KJ,KT,K9;
    (3) QJ,QT,Q9;
    (4) JT,J9;
    (5) T9;
    (6) 98;
    (7) 87;
    (8) 76;
    (9) 65;
    (10) 54;
    (11) 43;
    """
    if not straight_hands:
        return False

    # 提取公共牌的牌面（忽略花色）
    ranks = [card for card in straight_hands]

    # 定义所有有意义的成顺组合
    significant_combinations = [
        {14, 13}, {14, 12}, {14, 11}, {14, 10}, {14, 5}, {14, 4},
        {14, 3}, {14, 2},

        {13, 12}, {13, 11}, {13, 10}, {13, 9},

        {12, 11}, {12, 10}, {12, 9},

        {11, 10}, {11, 9},

        {10, 9}, {9, 8}, {8, 7}, {7, 6},
        {6, 5}, {5, 4}, {4, 3}
    ]

    # 检查公共牌中是否存在任意有意义的组合
    for combination in significant_combinations:
        for rank in ranks:
            if combination.issubset(set(rank)):
                return True

    return False


# 01-69 获取手牌与公共牌组成一对的对子牌面
def get_one_pair_rank(board, hand):
    """
    判断一对的类型，精确识别不同强度的踢脚：
    1. 手牌必须与公共牌形成顶对
    2. 踢脚牌是前两大 → Top pair top kicker
    3. 踢脚牌是第3-5大 → Top pair medium kicker
    4. 其他情况 → Top pair weak kicker
    """
    # 合并公共牌和手牌
    all_cards = board + hand

    # 提取牌面等级并统计出现次数
    rank_counts = {}
    for card in all_cards:
        rank = card[0]
        rank_counts[rank] = rank_counts.get(rank, 0) + 1

    # 找到所有对子
    pairs = [rank for rank, count in rank_counts.items() if count == 2]

    # 如果没有对子，返回None
    if not pairs:
        return None

    # 定义牌面等级顺序
    rank_order = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']

    # 找到最大的对子
    max_pair_rank = max(pairs, key=lambda x: rank_order.index(x))

    # 中对和弱对直接返回
    return max_pair_rank


# 01-70 获取手牌与公共牌组成两对的牌型时，手牌的对子等级
def get_hand_pair_level_in_two_pair(board, hand):
    """
    修正两对牌型中顶对顶踢脚的判断：
    - 当为顶对时，手牌单牌需是所有比另一对等级高的单牌中最大的，才返回顶对顶踢脚
    """
    # 合并公共牌和手牌，统计所有牌的等级出现次数
    all_cards = board + hand
    rank_counts = {}
    for card in all_cards:
        rank = card[0]
        rank_counts[rank] = rank_counts.get(rank, 0) + 1

    # 提取所有对子（出现次数为2的等级），不足2对则返回None
    pairs = [rank for rank, count in rank_counts.items() if count == 2]
    if len(pairs) < 2:
        return None

    # 定义牌面等级顺序（从低到高）
    rank_order = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']
    rank_index = {rank: idx for idx, rank in enumerate(rank_order)}  # 等级索引映射（便于比较）

    # 按等级从高到低排序对子
    sorted_pairs = sorted(pairs, key=lambda x: rank_index[x], reverse=True)
    top_pair_rank = sorted_pairs[0]  # 顶对等级
    second_pair_rank = sorted_pairs[1]  # 另一对（中对/底对）等级

    # 确定手牌参与组成的对子等级
    hand_ranks = [card[0] for card in hand]
    hand_in_pair_ranks = []
    for rank in hand_ranks:
        if rank_counts[rank] == 2 and hand_ranks.count(rank) >= 1:
            hand_in_pair_ranks.append(rank)
    hand_in_pair_ranks = list(set(hand_in_pair_ranks))
    if not hand_in_pair_ranks:
        return None
    hand_target_rank = max(hand_in_pair_ranks, key=lambda x: rank_index[x])
    target_position = sorted_pairs.index(hand_target_rank)

    # 提取手牌中的单牌（不参与对子的那张）
    hand_singles = [rank for rank in hand_ranks if rank != hand_target_rank]
    has_hand_single = len(hand_singles) == 1
    hand_single_rank = hand_singles[0] if has_hand_single else None

    # 提取公共牌中的单牌（仅公共牌中出现1次的等级）
    board_rank_counts = {}
    for card in board:
        rank = card[0]
        board_rank_counts[rank] = board_rank_counts.get(rank, 0) + 1
    board_singles = [rank for rank, count in board_rank_counts.items() if count == 1]

    # 找出所有比最高对子等级还高的单牌（影响对子等级判断）
    higher_singles = [rank for rank in board_singles
                      if rank_index[rank] > rank_index[top_pair_rank]]

    # 核心修正：判断顶对顶踢脚的条件
    def is_top_kicker():
        # 仅当手牌是顶对且有单牌时判断
        if target_position != 0 or not has_hand_single:
            return False

        # 所有比"另一对"等级高、且不是顶对等级的可能单牌等级
        valid_kicker_ranks = [
            rank for rank in rank_order
            if rank_index[rank] > rank_index[second_pair_rank]  # 比另一对高
               and rank != top_pair_rank  # 不是顶对等级
        ]
        if not valid_kicker_ranks:
            return False

        # 理论上最大的有效单牌等级（这些等级中最高的）
        max_possible_kicker = max(valid_kicker_ranks, key=lambda x: rank_index[x])

        # 手牌单牌是否等于理论最大有效单牌
        return hand_single_rank == max_possible_kicker

    # 根据是否存在更高单牌和位置判断等级
    if higher_singles:
        # 存在比最高对子还高的单牌，对子等级下调
        if len(sorted_pairs) == 2:
            return "Medium pair of two pair" if target_position == 0 else "Bottom pair of two pair"
        else:
            if target_position == 0:
                return "Medium pair of two pair"
            elif target_position == 1:
                return "Medium pair of two pair" if len(higher_singles) > 1 else "Bottom pair of two pair"
            else:
                return "Bottom pair of two pair"
    else:
        # 不存在更高单牌，按正常排序
        if len(sorted_pairs) == 2:
            if target_position == 0:
                # 顶对的两对，检查是否为顶踢脚
                return "Top pair top kicker of two pair" if is_top_kicker() else "Top pair of two pair"
            else:
                return "Bottom pair of two pair"
        else:
            if target_position == 0:
                return "Top pair top kicker of two pair" if is_top_kicker() else "Top pair of two pair"
            elif target_position == 1:
                return "Medium pair of two pair"
            else:
                return "Bottom pair of two pair"


# 01-71 判断公共牌是否存在卡顺抽牌
def has_gutshot_straight_draw(board):
    """
    判断公共牌面是否存在卡顺听牌，修复A2的处理逻辑：
    1. 存在三张连续的牌 → 不符合
    2. 存在两张连续的牌（非AK/A2）→ 不符合
    3. 存在两张连续的牌（AK或A2）→ 符合（A2视为特殊连续对）
    4. 存在两张间隔1张的牌，且其他牌与这对牌不构成连续 → 符合
    """
    # 牌面等级映射（常规：2→2，...，A→14；特殊：A同时视为1，用于A-2-3-4-5顺子）
    rank_map = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8,
                '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}

    # 提取公共牌等级，对A额外添加1（处理A-2连续的特殊情况）
    raw_ranks = []
    for card in board:
        rank = card[0]
        if rank == 'A':
            raw_ranks.append(1)  # A作为1（用于A-2连续）
        raw_ranks.append(rank_map[rank])  # A作为14（常规情况）

    # 去重并排序（包含A的双值处理）
    unique_ranks = sorted(list(set(raw_ranks)))
    n = len(unique_ranks)

    # 牌数不足2张时无法形成听牌
    if n < 2:
        return False

    # 规则1：存在三张连续的牌 → 不符合
    for i in range(n - 2):
        if unique_ranks[i + 1] == unique_ranks[i] + 1 and unique_ranks[i + 2] == unique_ranks[i + 1] + 1:
            return False

    # 检查所有两张牌的组合，判断连续（差1）或间隔1张（差2）
    consecutive_pairs = []  # 连续对（差1）
    gap_one_pairs = []  # 间隔1张（差2）

    for i in range(n - 1):
        diff = unique_ranks[i + 1] - unique_ranks[i]
        if diff == 1:
            consecutive_pairs.append((unique_ranks[i], unique_ranks[i + 1]))
        elif diff == 2:
            gap_one_pairs.append((unique_ranks[i], unique_ranks[i + 1]))

    # 规则2和3：处理连续对
    if consecutive_pairs:
        # 定义有效连续对：AK（13,14）或A2（1,2）
        valid_pairs = {(13, 14), (1, 2)}
        for pair in consecutive_pairs:
            if pair in valid_pairs:
                return True
        # 其他连续对（如KQ、QJ等）→ 不符合规则2
        return False

    # 规则4：处理间隔1张的牌对（差2），且其他牌不与这对连续
    if gap_one_pairs:
        for (a, b) in gap_one_pairs:
            # 检查其他所有牌是否与a或b连续（差1）
            is_valid = True
            for r in unique_ranks:
                if r == a or r == b:
                    continue
                if abs(r - a) == 1 or abs(r - b) == 1:
                    is_valid = False
                    break
            if is_valid:
                return True

    # 所有情况均不满足
    return False


# 01-72 判断三条类型
def classify_set_and_three_of_a_kind(board, hand):
    """
    修正明三条踢脚判断逻辑：
    1. 排除公共牌中所有等级和三条自身等级，基于剩余可能等级排序
    2. 踢脚在剩余等级中排名1 → top kicker
    3. 排名2-4 → medium kicker
    4. 其他 → weak kicker
    暗三条仍按原规则返回Top/Medium/Bottom set
    """
    # 牌面等级顺序（从低到高）
    rank_order = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']
    rank_index = {rank: idx for idx, rank in enumerate(rank_order)}

    # 合并牌组并统计等级出现次数
    all_cards = board + hand
    rank_counts = {}
    for card in all_cards:
        rank = card[0]
        rank_counts[rank] = rank_counts.get(rank, 0) + 1

    # 步骤1：检查是否存在唯一三条
    three_of_a_kind_ranks = [rank for rank, count in rank_counts.items() if count == 3]
    if len(three_of_a_kind_ranks) != 1:
        return None
    target_rank = three_of_a_kind_ranks[0]  # 三条的等级

    # 步骤2：排除更大牌型
    hand_name = get_hand_name(all_cards)  # 假设该函数返回当前最大牌型
    if hand_name not in ['Three of a kind']:
        return None

    # 统计目标等级在公共牌和手牌中的数量
    board_count = sum(1 for card in board if card[0] == target_rank)
    hand_count = sum(1 for card in hand if card[0] == target_rank)

    # 暗三条处理（手牌2张+公共牌1张）
    if hand_count == 2 and board_count == 1:
        board_ranks = list(set(card[0] for card in board))
        possible_set_ranks = [rank for rank in board_ranks if rank != target_rank] + [target_rank]
        sorted_possible = sorted(possible_set_ranks, key=lambda x: rank_index[x], reverse=True)
        target_pos = sorted_possible.index(target_rank)
        total_possible = len(sorted_possible)

        if target_pos == 0:
            return "Top set"
        elif 0 < target_pos < total_possible - 1:
            return "Medium set"
        else:
            return "Bottom set"

    # 明三条处理（公共牌2张+手牌1张）
    elif hand_count == 1 and board_count == 2:
        # 获取踢脚牌（手牌中非三条等级的那张）
        kicker_candidates = [card for card in hand if card[0] != target_rank]
        if not kicker_candidates:
            return None  # 无效手牌（两张均为三条等级）
        kicker_rank = kicker_candidates[0][0]

        # 步骤：排除公共牌中所有等级和三条等级，得到可能的踢脚等级池
        # 1. 提取公共牌中所有独特等级
        unique_board_ranks = set(card[0] for card in board)
        # 2. 需要排除的等级：三条等级 + 公共牌中其他所有等级
        excluded_ranks = unique_board_ranks | {target_rank}
        # 3. 剩余可能的踢脚等级（未出现在公共牌中，且不是三条等级）
        possible_kicker_ranks = [rank for rank in rank_order if rank not in excluded_ranks]
        # 4. 按从高到低排序可能的踢脚等级
        sorted_possible_kickers = sorted(possible_kicker_ranks, key=lambda x: rank_index[x], reverse=True)

        # 确定踢脚在剩余等级中的排名（1为最大）
        if kicker_rank not in sorted_possible_kickers:
            # 踢脚等级在公共牌中已存在（理论上不可能，因已排除，但做容错）
            return "Three of a kind with weak kicker"

        kicker_rank_pos = sorted_possible_kickers.index(kicker_rank) + 1  # 排名从1开始

        # 判断踢脚类型
        if kicker_rank_pos == 1:
            return "Three of a kind with top kicker"
        elif 2 <= kicker_rank_pos <= 4:
            return "Three of a kind with medium kicker"
        else:
            return "Three of a kind with weak kicker"

    # 不符合三条组成规则
    else:
        return None


# 01-73 获取手牌与公共牌组成顺子牌型时，最大牌的值
def get_max_straight_high_card_rank(board, hand):
    """
    根据公共牌和手牌，计算二者能组成的最大顺子中最大牌的等级数值（2-14，A为14）

    参数:
        board: 公共牌列表，如['As','2c','3h','4s']
        hand: 手牌列表，如['6c','5h']

    返回:
        int: 最大顺子中最大牌的等级数值（2-14）
        None: 如果不能组成顺子
    """
    # 1. 合并所有牌并提取等级（忽略花色）
    all_cards = board + hand
    ranks = [card[0] for card in all_cards]  # 提取等级，忽略花色

    # 2. 转换等级为数字，处理A的双值特性（14和1）
    rank_map = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8,
                '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}
    nums = [rank_map[rank] for rank in ranks]

    # 处理A可以作为1的情况
    if 14 in nums:
        nums_with_ace = nums + [1]  # 添加A作为1的情况
    else:
        nums_with_ace = nums

    # 去重并排序
    unique_nums = sorted(list(set(nums_with_ace)))

    # 3. 查找所有可能的顺子
    possible_straights = []

    # 检查所有连续的5个数字组合
    for i in range(len(unique_nums) - 4):
        if unique_nums[i + 4] == unique_nums[i] + 4:
            straight_nums = unique_nums[i:i + 5]
            possible_straights.append(straight_nums)

    if not possible_straights:
        return None  # 不能组成顺子

    # 4. 确定最大的顺子及其最大牌的数值
    def get_straight_value(straight_nums):
        """计算顺子的价值，A2345是最小的顺子"""
        if straight_nums == [1, 2, 3, 4, 5]:
            return 5
        return max(straight_nums)

    # 按价值排序，取最大的顺子
    possible_straights.sort(key=get_straight_value)
    max_straight = possible_straights[-1]

    # 5. 计算最大牌的等级数值
    # 特殊处理A2345（最大牌是5）
    if max_straight == [1, 2, 3, 4, 5]:
        return 5

    # 对于其他顺子，最大牌的数值就是其本身（注意A作为14）
    max_num = max(max_straight)
    # 转换A的1值回14
    return 14 if max_num == 1 else max_num


# 01-74 获取手牌与公共牌组成顺子牌型的分类
def classify_straight(board, hand):
    """
    按照指定步骤对顺子进行分类

    参数:
        board: 公共牌列表
        hand: 手牌列表

    返回:
        str: 顺子分类（"Nut straight"、"Low straight"或"Medium straight"）
        None: 如果不能组成顺子
    """
    # 步骤1：获取所有能与公共牌组成顺子的手牌组合
    straight_hands = find_straight_hands(board)

    # 检查输入的手牌是否能组成顺子
    hand_tuple = tuple(sorted(hand))
    if hand_tuple not in [tuple(sorted(h)) for h in straight_hands]:
        return None  # 手牌不能与公共牌组成顺子

    # 步骤2：计算每个有效手牌组合的最大牌rank，存入不重复的列表
    straight_ranks = []
    seen_ranks = set()

    for h in straight_hands:
        rank = get_max_straight_high_card_rank(board, h)
        if rank is not None and rank not in seen_ranks:
            seen_ranks.add(rank)
            straight_ranks.append(rank)

    if not straight_ranks:
        return None  # 没有有效的顺子组合

    # 步骤3：根据rank值进行分类
    current_rank = get_max_straight_high_card_rank(board, hand)
    rank_count = len(straight_ranks)

    if rank_count == 1:
        return "Nut straight"

    max_rank = max(straight_ranks)
    min_rank = min(straight_ranks)

    # 当只有两个值时，小值对应Medium straight
    if rank_count == 2:
        if current_rank == max_rank:
            return "Nut straight"
        else:  # current_rank == min_rank
            return "Medium straight"

    # 三个及以上值的情况
    if current_rank == max_rank:
        return "Nut straight"
    elif current_rank == min_rank:
        return "Low straight"
    else:
        return "Medium straight"


# 01-75 获取手牌与公共牌组成同花牌型的分类
def classify_flush(board, hand):
    """
    按同花最高牌在剩余同花色牌中的排名分类：
    第1名→Nut flush，第2-3名→Medium flush，其他→Low flush

    参数:
        board: 公共牌列表（如['Js','Qs','Ks']）
        hand: 手牌列表（如['3s','2s']）

    返回:
        str: 同花分类结果或None（不能组成同花时）
    """

    # 辅助函数：提取单张牌的花色
    def get_suit(card):
        return card[1]

    # 辅助函数：提取单张牌的等级
    def get_rank(card):
        return card[0]

    # 步骤1：获取所有能与公共牌组成同花的手牌组合
    flush_hands = find_flush_hands(board)

    # 验证输入手牌是否能组成同花
    input_hand_key = tuple(sorted(hand))
    if input_hand_key not in [tuple(sorted(h)) for h in flush_hands]:
        return None  # 不能组成同花

    # 步骤2：确定同花对应的花色（从公共牌中提取）
    # 统计公共牌各花色数量，找到能组成同花的花色（至少3张）
    suit_count = {}
    for card in board:
        suit = get_suit(card)
        suit_count[suit] = suit_count.get(suit, 0) + 1
    flush_suit = [suit for suit, count in suit_count.items() if count >= 3][0]

    # 步骤2：找出不在board中的同花色其他牌，按rank倒序存入other_flush_cards
    # 定义所有可能的牌等级（按从高到低排序）
    all_ranks = ['A', 'K', 'Q', 'J', 'T', '9', '8', '7', '6', '5', '4', '3', '2']
    # 提取公共牌中同花的等级
    board_flush_ranks = {get_rank(card) for card in board if get_suit(card) == flush_suit}
    # 筛选不在公共牌中的同花色等级，保持倒序
    other_flush_ranks = [rank for rank in all_ranks if rank not in board_flush_ranks]
    # 组合成完整牌名（等级+花色）
    other_flush_cards = [f"{rank}{flush_suit}" for rank in other_flush_ranks]

    # 步骤3：找到手牌中同花色的最大牌
    hand_flush_cards = [card for card in hand if get_suit(card) == flush_suit]
    # 按等级从高到低排序手牌中的同花牌
    hand_flush_cards_sorted = sorted(hand_flush_cards,
                                     key=lambda x: all_ranks.index(get_rank(x)))
    max_hand_flush_card = hand_flush_cards_sorted[0]  # 最大的同花色手牌

    # 步骤4：确定最大同花手牌在other_flush_cards中的排名（1-based）
    # 排名=索引+1（因为列表已倒序）
    rank = other_flush_cards.index(max_hand_flush_card) + 1

    # 步骤5：根据排名返回分类结果
    if rank == 1:
        return "Nut flush"
    elif 2 <= rank <= 3:
        return "Medium flush"
    else:
        return "Low flush"


# 01-76 筛选有意义的手牌组合，保留花色信息
def filter_significant_combination(hands):
    if not hands:
        return []

    rank_map = {'A': 14, 'K': 13, 'Q': 12, 'J': 11, 'T': 10, '9': 9, '8': 8, '7': 7, '6': 6, '5': 5, '4': 4, '3': 3,
                '2': 2}

    # 定义有意义的组合（使用集合格式便于比较）
    significant_combinations = [
        # {14,14}, {13,13}, {12,12}, {11,11}, {10,10},
        # {9,9}, {8,8}, {7,7}, {6,6},
        {5, 5}, {4, 4}, {3, 3}, {2, 2},
        {14, 13}, {14, 12}, {14, 11}, {14, 10}, {14, 5}, {14, 4}, {14, 3}, {14, 2},
        {13, 12}, {13, 11}, {13, 10}, {13, 9},
        {12, 11}, {12, 10}, {12, 9},
        {11, 10}, {11, 9},
        {10, 9}, {9, 8}, {8, 7}, {7, 6}, {6, 5}, {5, 4}, {4, 3}
    ]

    # 筛选匹配有意义组合的手牌，保留花色信息
    result = []
    for hand in hands:
        # 提取手牌的牌面等级并转换为集合
        hand_ranks = set(rank_map[card[0]] for card in hand)

        # 检查是否匹配任何有意义的组合
        if hand_ranks in significant_combinations:
            # 将手牌组合转换为字符串格式（如 ['As', 'Kh'] -> 'AsKh'）
            # 按等级降序排列，等级相同时按花色顺序排列
            sorted_hand = sorted(hand, key=lambda x: (-rank_map[x[0]], x[1]))
            hand_str = ''.join(sorted_hand)
            result.append(hand_str)

    return result


# 01-77 获取当前公共牌面的强牌范围
def get_strong_range(board, hand):
    strong_range = []

    hero_hand_name = get_hand_name(board + hand)
    hero_strength = get_hand_strength(board, hand)  # 当前手牌强度（数值越大越强）

    # 根据hero_hand_name决定计算哪些强牌范围
    if hero_hand_name in ["High card", "One pair"]:
        # (1) high card 或 one pair：全部计算
        strong_range += filter_significant_combination(find_straight_flush_hands(board))
        strong_range += filter_significant_combination(find_four_of_a_kind_hands(board))
        strong_range += filter_significant_combination(find_full_house_hands(board))
        strong_range += filter_significant_combination(find_flush_hands(board))
        strong_range += filter_significant_combination(find_straight_hands(board))
        strong_range += filter_significant_combination(find_three_of_a_kind_hands(board))
        strong_range += filter_significant_combination(find_two_pair_hands(board))
    elif hero_hand_name == "Two pair":
        # (2) two pair：只计算两对及以上，并且两对组合中只输出更强的
        strong_range += filter_significant_combination(find_straight_flush_hands(board))
        strong_range += filter_significant_combination(find_four_of_a_kind_hands(board))
        strong_range += filter_significant_combination(find_full_house_hands(board))
        strong_range += filter_significant_combination(find_flush_hands(board))
        strong_range += filter_significant_combination(find_straight_hands(board))
        strong_range += filter_significant_combination(find_three_of_a_kind_hands(board))
        # 两对需要比较强度
        two_pair_hands = filter_significant_combination(find_two_pair_hands(board))
        strong_range += two_pair_hands
    elif hero_hand_name == "Three of a kind":
        # (3) three of a kind：只计算三条及以上，并且三条组合中只输出更强的
        strong_range += filter_significant_combination(find_straight_flush_hands(board))
        strong_range += filter_significant_combination(find_four_of_a_kind_hands(board))
        strong_range += filter_significant_combination(find_full_house_hands(board))
        strong_range += filter_significant_combination(find_flush_hands(board))
        strong_range += filter_significant_combination(find_straight_hands(board))
        # 三条需要比较强度
        three_kind_hands = filter_significant_combination(find_three_of_a_kind_hands(board))
        strong_range += three_kind_hands
    elif hero_hand_name == "Straight":
        # (4) straight：只计算顺子及以上，并且顺子组合中只输出更强的
        strong_range += filter_significant_combination(find_straight_flush_hands(board))
        strong_range += filter_significant_combination(find_four_of_a_kind_hands(board))
        strong_range += filter_significant_combination(find_full_house_hands(board))
        strong_range += filter_significant_combination(find_flush_hands(board))
        # 顺子需要比较强度
        straight_hands = filter_significant_combination(find_straight_hands(board))
        strong_range += straight_hands
    elif hero_hand_name == "Flush":
        # (5) flush：只计算同花及以上，并且同花组合中只输出更强的
        strong_range += filter_significant_combination(find_straight_flush_hands(board))
        strong_range += filter_significant_combination(find_four_of_a_kind_hands(board))
        strong_range += filter_significant_combination(find_full_house_hands(board))
        # 同花需要比较强度
        flush_hands = filter_significant_combination(find_flush_hands(board))
        strong_range += flush_hands
    elif hero_hand_name == "Full house":
        # (6) full house：只计算葫芦及以上，并且葫芦组合中只输出更强的
        strong_range += filter_significant_combination(find_straight_flush_hands(board))
        strong_range += filter_significant_combination(find_four_of_a_kind_hands(board))
        # 葫芦需要比较强度
        full_house_hands = filter_significant_combination(find_full_house_hands(board))
        strong_range += full_house_hands
    elif hero_hand_name == "Four of a kind":
        # (7) four of a kind：只计算四条及以上，并且四条组合中只输出更强的
        strong_range += filter_significant_combination(find_straight_flush_hands(board))
        # 四条需要比较强度
        four_kind_hands = filter_significant_combination(find_four_of_a_kind_hands(board))
        strong_range += four_kind_hands
    else:
        # 其他情况（如Straight flush, Royal flush）：不计算或全部计算
        strong_range += filter_significant_combination(find_straight_flush_hands(board))
        strong_range += filter_significant_combination(find_four_of_a_kind_hands(board))
        strong_range += filter_significant_combination(find_full_house_hands(board))
        strong_range += filter_significant_combination(find_flush_hands(board))
        strong_range += filter_significant_combination(find_straight_hands(board))
        strong_range += filter_significant_combination(find_three_of_a_kind_hands(board))
        strong_range += filter_significant_combination(find_two_pair_hands(board))

    # 排除与公共牌/手牌冲突的手牌组合
    blocked_cards = set(board + hand)
    combo_results = []

    for hand_combo_str in strong_range:
        # 将字符串格式的手牌组合（如 'AsKh'）转换为两张牌
        if len(hand_combo_str) < 4:
            continue
        card1 = hand_combo_str[:2]  # 前两个字符（如 'As'）
        card2 = hand_combo_str[2:]  # 后两个字符（如 'Kh'）

        # 检查是否与公共牌/手牌冲突
        if card1 not in blocked_cards and card2 not in blocked_cards:
            combo_results.append(hand_combo_str)

    # 在输出结果之前，再次明确检查是否与输入参数hand中的两张手牌冲突
    hand_set = set(hand)
    final_results = []

    # 确定需要比较强度的牌型
    need_strength_check = False
    check_hand_type = None
    if hero_hand_name == "Two pair":
        need_strength_check = True
        check_hand_type = "Two pair"
    elif hero_hand_name == "Three of a kind":
        need_strength_check = True
        check_hand_type = "Three of a kind"
    elif hero_hand_name == "Straight":
        need_strength_check = True
        check_hand_type = "Straight"
    elif hero_hand_name == "Flush":
        need_strength_check = True
        check_hand_type = "Flush"
    elif hero_hand_name == "Full house":
        need_strength_check = True
        check_hand_type = "Full house"
    elif hero_hand_name == "Four of a kind":
        need_strength_check = True
        check_hand_type = "Four of a kind"

    for hand_combo_str in combo_results:
        if len(hand_combo_str) < 4:
            continue
        card1 = hand_combo_str[:2]
        card2 = hand_combo_str[2:]
        # 如果手牌组合中的任何一张牌与hand中的牌冲突，则移除
        if card1 not in hand_set and card2 not in hand_set:
            # 如果需要比较强度，检查该手牌组合的牌型
            if need_strength_check:
                candidate_hand = [card1, card2]
                candidate_hand_name = get_hand_name(board + candidate_hand)
                # 如果候选手牌的牌型与当前手牌相同，需要比较强度
                if candidate_hand_name == check_hand_type:
                    candidate_strength = get_hand_strength(board, candidate_hand)
                    # 只保留比当前手牌更强的组合（数值越大越强）
                    if candidate_strength > hero_strength:
                        final_results.append(hand_combo_str)
                else:
                    # 不同牌型，直接保留（因为已经是更高牌型）
                    final_results.append(hand_combo_str)
            else:
                # 不需要比较强度，直接保留
                final_results.append(hand_combo_str)

    return sorted(final_results)


# 01-78 获取所有手牌组合
def generate_all_hand_combinations():
    """
    生成德州扑克中所有不重复的手牌组合（共1326种）
    手牌规则：从52张标准扑克牌中选2张，不考虑顺序，按"等级降序+花色固定顺序"排列

    返回:
        list[list[str]]: 所有手牌组合列表，每个子列表含2张牌（如[['As','Ah'], ['As','Ac'], ...]）
    """
    # 定义标准扑克牌的等级（A最大→2最小）和花色（黑桃→红桃→草花→方片）
    ranks = ['A', 'K', 'Q', 'J', 'T', '9', '8', '7', '6', '5', '4', '3', '2']
    suits = ['s', 'h', 'c', 'd']

    # 生成完整52张牌库（按等级降序、同等级花色固定顺序排列）
    full_deck = [f"{rank}{suit}" for rank in ranks for suit in suits]

    # 生成所有2张牌的组合（itertools.combinations确保无重复、无顺序）
    all_hands = [list(hand) for hand in itertools.combinations(full_deck, 2)]

    return all_hands


# 01-79 获取手牌与公共牌组成牌型的标签（仅包含手牌标签，不包含牌面标签）
def get_pure_hand_tag(board, hand):
    hand_tag = []
    hand_name = get_hand_name(board + hand)

    # 坚果牌型处理映射
    nut_hand_checkers = {
        'Royal Flush': lambda: ['Royal flush'],
        'Straight Flush': lambda: [
            hand_name,
            *(['Nut straight Flush'] if is_hand_in_hands(hand, find_max_straight_flush_hands(board)) else [])
        ] if is_hand_in_hands(hand, find_max_straight_flush_hands(board)) else [hand_name, 'Straight Flush'],
        'Four of a kind': lambda: [
            hand_name,
            *(['Nut four of a kind'] if is_hand_in_hands(hand, find_max_four_of_a_kind_hands(board)) else [])
        ] if is_hand_in_hands(hand, find_max_four_of_a_kind_hands(board)) else [hand_name, 'Four of a kind'],
        'Full house': lambda: [
            hand_name,
            *(['Nut full house'] if is_hand_in_hands(hand, find_max_full_house_hands(board)) else [])
        ] if is_hand_in_hands(hand, find_max_full_house_hands(board)) else [hand_name, 'Full house'],
        'Flush': lambda: [
            hand_name,  # 合并同花基础名称添加
            *([classify_flush(board, hand)] if classify_flush(board, hand) else [])
        ] if classify_flush(board, hand) else [hand_name, 'Flush'],
        'Straight': lambda: [
            hand_name,  # 合并顺子基础名称添加
            *([classify_straight(board, hand)] if classify_straight(board, hand) else [])
        ] if classify_straight(board, hand) else [hand_name, 'Straight'],
        'Three of a kind': lambda: [
            hand_name,  # 合并三条基础名称添加
            # 先添加classify的细分类型（明三条/暗三条）
            *([classify_set_and_three_of_a_kind(board, hand)] if classify_set_and_three_of_a_kind(board, hand) else [])
        ]
    }

    # 扩展基础牌型标签
    if hand_name in nut_hand_checkers:
        hand_tag.extend(nut_hand_checkers[hand_name]())
    else:
        # 直接添加牌型名称
        hand_tag.append(hand_name)

        # 根据牌型添加对应标签，使用字典映射简化条件判断
        tag_handlers = {
            'One pair': [get_one_pair_type],
            'Two pair': [get_two_pair_type, get_hand_pair_level_in_two_pair]
        }

        # 若为目标牌型，调用对应函数并添加结果
        if hand_name in tag_handlers:
            for handler in tag_handlers[hand_name]:
                hand_tag.append(handler(board, hand))

    # 抽牌相关标签检查
    def check_draws():
        draws = (
            'Pocket pair' if is_pocket_pair(hand) else '',
            'Over pair' if is_overpair(board, hand) else '',
            'Flush draw' if find_flush_outs(board, hand) and len(board) < 5 else '',
            'Nut flush draw' if is_nut_flush_draw(board, hand) and len(board) < 5 else '',
            'Straight draw' if find_straight_outs(board, hand) and len(board) < 5 else '',
            'Nut straight draw' if is_nut_straight_draw(board, hand) and len(board) < 5 else '',
            'Open-ended straight draw' if len(find_straight_outs(board, hand)) == 8 and len(board) < 5 else '',
            'Gutshot straight draw' if has_gutshot_straight_draw(board) else '',
            'Backdoor flush draw' if is_backdoor_flush_draw(board, hand) and len(board) == 3 else '',
            'Backdoor straight draw' if is_backdoor_straight_draw(board, hand) and len(board) == 3 else '',
            'Nuts blocker' if has_nuts_blocker(board, hand) else '',
            'Nut straight blocker' if has_nut_straight_blocker(board, hand) else '',
            'Nut flush blocker' if has_nut_flush_blocker(board, hand) else ''
        )
        hand_tag.extend(tag for tag in draws if tag)

    # 执行标签检查
    if hand_name in {'Flush', 'Straight', 'Three of a kind', 'Two pair', 'One pair', 'High card'}:
        check_draws()

    hand_tag = [tag for tag in hand_tag if tag is not None]

    return hand_tag


def classify_hands_by_suit(hands):
    """
    将手牌组合分类：
    - 口袋对（如['As','Ah']）输出无后缀形式（如'AA'）
    - 非口袋对同花（如['Ks','Qs']）输出带's'后缀（如'KQs'）
    - 非口袋对非同花（如['Ks','Qh']）输出带'o'后缀（如'KQo'）
    不进行去重处理。
    """
    # 牌面优先级排序映射
    rank_order = {'A': 0, 'K': 1, 'Q': 2, 'J': 3, 'T': 4, '9': 5, '8': 6, '7': 7,
                  '6': 8, '5': 9, '4': 10, '3': 11, '2': 12}

    classified = []
    for hand in hands:
        # 提取等级和花色
        ranks = [card[0] for card in hand]
        suits = [card[1] for card in hand]

        # 按牌面大小排序等级
        sorted_ranks = sorted(ranks, key=lambda x: rank_order[x])
        rank_str = ''.join(sorted_ranks)

        # 核心修正：判断是否为口袋对（等级相同）
        if ranks[0] == ranks[1]:
            # 口袋对直接输出等级组合（无后缀）
            classified.append(rank_str)
        else:
            # 非口袋对判断同花并添加相应后缀
            suffix = 's' if suits[0] == suits[1] else 'o'
            classified.append(rank_str + suffix)

    return classified


def calculate_element_ratio(a, b):
    """
    处理包含不可哈希元素（如子列表）的列表比例计算
    """

    # 辅助函数：将元素转为可哈希的字符串表示
    def to_key(item):
        return str(item)

    # 统计a中各元素的出现次数（用字符串作为键）
    count_a = {}
    for item in a:
        key = to_key(item)
        count_a[key] = count_a.get(key, 0) + 1

    # 统计b中各元素的出现次数，并记录b中不重复元素的顺序和原始值
    count_b = {}
    unique_b = []  # 存储b中不重复的原始元素（保持顺序）
    key_to_item = {}  # 映射：字符串键 → 原始元素
    for item in b:
        key = to_key(item)
        if key not in count_b:
            unique_b.append(item)
            key_to_item[key] = item
        count_b[key] = count_b.get(key, 0) + 1

    # 计算比例并生成结果
    result = []
    for item in unique_b:
        key = to_key(item)
        # 获取a和b中该元素的数量（a中不存在则为0）
        total = count_a.get(key, 0) + count_b[key]
        # 计算比例
        ratio = total / count_b[key] if count_b[key] != 0 else 0
        # 保留一位小数并格式化（使用原始元素）
        result.append(f"{item}:{ratio:.1f}")

    return result


# 01-80 获取需要排除的范围组合
def get_excluded_range(board, flop_n_bet):
    all_hands = generate_all_hand_combinations()
    excluded_hands = []

    # 如果是无加注情况，则不需要排除任何范围
    if flop_n_bet == 'no bet':
        return []

    # 如果是单次加注，则保留中等牌力以上及对应的抽牌
    elif flop_n_bet == 'bet':

        two_kind, three_kind = len(get_n_of_a_kind_cards(board, 2)), len(get_n_of_a_kind_cards(board, 3))

        if three_kind == 1:
            made_hands = ['Royal Flush', 'Straight Flush', 'Four of a kind', 'Full house', 'Flush', 'Straight']
        elif two_kind == 1:
            made_hands = ['Royal Flush', 'Straight Flush', 'Four of a kind', 'Full house', 'Flush', 'Straight',
                          'Three of a kind', 'Two pair']
        else:
            made_hands = ['Royal Flush', 'Straight Flush', 'Four of a kind', 'Full house', 'Flush', 'Straight',
                          'Three of a kind', 'Two pair', 'One pair']

        draw_hands = ['Flush draw', 'Straight draw', 'Backdoor flush draw', 'Backdoor straight draw']

        for hand in all_hands:

            hand_tag = get_pure_hand_tag(board, hand)

            if not bool(set(made_hands) & set(hand_tag)) and not bool(set(draw_hands) & set(hand_tag)):
                excluded_hands.append(hand)

    # 如果是多次加注，则保留强牌及强抽牌
    elif flop_n_bet not in ['no bet', 'bet']:

        two_kind, three_kind = len(get_n_of_a_kind_cards(board, 2)), len(get_n_of_a_kind_cards(board, 3))

        if three_kind == 1:
            made_hands = ['Royal Flush', 'Straight Flush', 'Four of a kind', 'Full house', 'Flush', 'Straight']
        elif two_kind == 1:
            made_hands = ['Royal Flush', 'Straight Flush', 'Four of a kind', 'Full house', 'Flush', 'Straight',
                          'Three of a kind', 'Two pair']
        else:
            made_hands = ['Royal Flush', 'Straight Flush', 'Four of a kind', 'Full house', 'Flush', 'Straight',
                          'Three of a kind', 'Two pair', 'Top pair top kicker']

        draw_hands = ['Flush draw', 'Nut straight draw', 'Open-ended straight draw']

        for hand in all_hands:

            hand_tag = get_pure_hand_tag(board, hand)

            if not bool(set(made_hands) & set(hand_tag)) and not bool(set(draw_hands) & set(hand_tag)):
                excluded_hands.append(hand)

    included_hands = [item for item in all_hands if not any(item == b_item for b_item in excluded_hands)]

    print(classify_hands_by_suit(included_hands))
    print(classify_hands_by_suit(excluded_hands))
    print(calculate_element_ratio(classify_hands_by_suit(included_hands), classify_hands_by_suit(excluded_hands)))


# 01-78 获取手牌与公共牌组成牌型的标签
def get_hand_tag(board, hand):
    hand_tag = []
    hand_name = get_hand_name(board + hand)

    # 坚果牌型处理映射
    nut_hand_checkers = {
        'Royal Flush': lambda: ['Royal flush'],
        'Straight Flush': lambda: ['Nut straight flush'] if is_hand_in_hands(hand, find_max_straight_flush_hands(
            board)) else ['Straight flush'],
        'Four of a kind': lambda: ['Nut four of a kind'] if is_hand_in_hands(hand, find_max_four_of_a_kind_hands(
            board)) else ['Four of a kind'],
        'Full house': lambda: ['Nut full house'] if is_hand_in_hands(hand, find_max_full_house_hands(board)) else [
            'Full house'],
        'Flush': lambda: [
            hand_name,  # 合并同花基础名称添加
            *([classify_flush(board, hand)] if classify_flush(board, hand) else [])
        ] if classify_flush(board, hand) else [hand_name, 'Flush'],
        'Straight': lambda: [
            hand_name,  # 合并顺子基础名称添加
            *([classify_straight(board, hand)] if classify_straight(board, hand) else [])
        ] if classify_straight(board, hand) else [hand_name, 'Straight'],
        'Three of a kind': lambda: [
            hand_name,  # 合并三条基础名称添加
            # 先添加classify的细分类型（明三条/暗三条）
            *([classify_set_and_three_of_a_kind(board, hand)] if classify_set_and_three_of_a_kind(board, hand) else [])
        ]
    }

    # 扩展基础牌型标签
    if hand_name in nut_hand_checkers:
        hand_tag.extend(nut_hand_checkers[hand_name]())
    else:
        # 直接添加牌型名称
        hand_tag.append(hand_name)

        # 根据牌型添加对应标签，使用字典映射简化条件判断
        tag_handlers = {
            'One pair': [get_one_pair_type, get_one_pair_rank],
            'Two pair': [get_two_pair_type, get_hand_pair_level_in_two_pair]
        }

        # 若为目标牌型，调用对应函数并添加结果
        if hand_name in tag_handlers:
            for handler in tag_handlers[hand_name]:
                hand_tag.append(handler(board, hand))

    # 抽牌相关标签检查
    def check_draws():
        draws = (
            'Pocket pair' if is_pocket_pair(hand) else '',
            'Two high cards' if is_two_highcards(board, hand) else '',
            'Ace high card' if is_ace_high(board, hand) else '',
            'Over pair' if is_overpair(board, hand) else '',
            'Flush draw' if find_flush_outs(board, hand) and len(board) < 5 else '',
            'Nut flush draw' if is_nut_flush_draw(board, hand) and len(board) < 5 else '',
            'Straight draw' if find_straight_outs(board, hand) and len(board) < 5 else '',
            'Nut straight draw' if is_nut_straight_draw(board, hand) and len(board) < 5 else '',
            'Open-ended straight draw' if len(find_straight_outs(board, hand)) == 8 and len(board) < 5 else '',
            'Flop gutshot straight draw' if has_gutshot_straight_draw(board[:3]) else '',
            'Turn gutshot straight draw' if len(board) >= 4 and has_gutshot_straight_draw(board[:4]) else '',
            'Backdoor flush draw' if is_backdoor_flush_draw(board, hand) and len(board) == 3 else '',
            'Backdoor straight draw' if is_backdoor_straight_draw(board, hand) and len(board) == 3 else '',
            'Nuts blocker' if has_nuts_blocker(board, hand) else '',
            'Nut straight blocker' if has_nut_straight_blocker(board, hand) else '',
            'Nut flush blocker' if has_nut_flush_blocker(board, hand) else ''
        )
        hand_tag.extend(tag for tag in draws if tag)

    # 公共牌相关标签检查
    def check_board():
        board_len = len(board)
        if not board_len:
            return

        # 复用的组合检查函数
        flush_combo = lambda k: any(len(set(card_to_int(c) % 4 for c in combo)) == 1
                                    for combo in combinations(set(board), k))

        # 基础牌型计数
        two_kind, three_kind, four_kind = len(get_n_of_a_kind_cards(board, 2)), len(
            get_n_of_a_kind_cards(board, 3)), len(get_n_of_a_kind_cards(board, 4))
        one_straight = get_n_card_straight_missing_rank_values(board, 1)
        two_straight = get_n_card_straight_missing_rank_values(board, 2)

        # 同花相关标签
        if board_len == 3 and flush_combo(3):
            hand_tag.append('Two cards flush board')
        if board_len in (4, 5):
            if flush_combo(4):
                hand_tag.append('One card flush board')
            elif flush_combo(3):
                hand_tag.append('Two cards flush board')
        if flush_combo(3) or flush_combo(4):
            hand_tag.append('Flush board')

        # 分阶段同花牌面标签
        if board_len >= 3:
            flop_flush = any(len(set(card_to_int(c) % 4 for c in combo)) == 1
                             for combo in combinations(set(board[:3]), 3))
            if flop_flush:
                hand_tag.append('Flop flush board')

            if board_len >= 4 and not flop_flush:
                turn_flush = any(len(set(card_to_int(c) % 4 for c in combo)) == 1
                                 for combo in combinations(set(board[:4]), 3))
                if turn_flush:
                    hand_tag.append('Turn flush board')

            if board_len == 5 and not flop_flush and not turn_flush:
                river_flush = any(len(set(card_to_int(c) % 4 for c in combo)) == 1
                                  for combo in combinations(set(board), 3))
                if river_flush:
                    hand_tag.append('River flush board')

        # 顺子相关标签
        if one_straight:
            hand_tag.append('One card straight board')
        elif two_straight:
            hand_tag.append('Two cards straight board')
        if one_straight or two_straight:
            hand_tag.append('Straight board')

        if one_straight or (two_straight and has_significant_straight_combination(two_straight)):
            hand_tag.append('Significant straight board')

        # 分阶段顺子牌面标签
        if board_len >= 3:
            flop_straight = get_n_card_straight_missing_rank_values(board[:3],
                                                                    1) or get_n_card_straight_missing_rank_values(
                board[:3], 2)
            if flop_straight:
                hand_tag.append('Flop straight board')

            if board_len >= 4 and not flop_straight:
                turn_straight = get_n_card_straight_missing_rank_values(board[:4],
                                                                        1) or get_n_card_straight_missing_rank_values(
                    board[:4], 2)
                if turn_straight:
                    hand_tag.append('Turn straight board')

            if board_len == 5 and not flop_straight and not turn_straight:
                river_straight = get_n_card_straight_missing_rank_values(board,
                                                                         1) or get_n_card_straight_missing_rank_values(
                    board, 2)
                if river_straight:
                    hand_tag.append('River straight board')

        # 其他牌面标签
        if board_len == 5:
            hand_tag.append(f"{get_hand_name(board)} itself board")
        if two_kind in (1, 2):
            hand_tag.append(f"{'One pair' if two_kind == 1 else 'Two pair'} board")
        if three_kind == 1:
            hand_tag.append('Three of a kind board')
        if four_kind == 1:
            hand_tag.append('Four of a kind board')

        # 完成牌型标签
        for cond, tag in [
            (is_front_door_flush_draw_made(board), 'Front door flush made'),
            (is_front_door_straight_draw_made(board), 'Front door straight made'),
            (is_back_door_flush_draw_made(board), 'Back door flush made'),
            (is_back_door_straight_draw_made(board), 'Back door straight made'),
            (is_wet_board(board), 'Wet board'),
            (is_dry_board(board), 'Dry board'),
            (get_board_rank_type(board), get_board_rank_type(board)),
            (has_significant_two_pair_combination(board), 'Significant two pair board'),
            (get_board_connectivity(board), get_board_connectivity(board)),
            (has_flush_draw(board[:4]), 'Flush draw board'),
            (has_flush_draw(board[:3]), 'Flop flush draw board'),
            (has_open_ended_straight_draw(board[:4]), 'Open-ended straight draw board'),
            (has_open_ended_straight_draw(board[:3]), 'Flop open-ended straight draw board')
        ]:
            if cond:
                hand_tag.append(tag)

    # 执行标签检查
    if hand_name in {'Flush', 'Straight', 'Three of a kind', 'Two pair', 'One pair', 'High card'}:
        check_draws()
    check_board()

    hand_tag = [tag for tag in hand_tag if tag is not None]

    return hand_tag


##########          以上是工具函数（01）          ##########


##########          以下是判断不同牌型，并返回不同牌型的最大组合（02）          ##########

# 02-1 判断是否为皇家同花顺
def is_royal_flush(cards):
    # 生成所有可能的 5 张牌的组合
    for combo in combinations(cards, 5):
        ranks = [card_to_int(card) // 4 for card in combo]
        suits = [card_to_int(card) % 4 for card in combo]
        # 检查当前组合是否为皇家同花顺
        if len(set(suits)) == 1 and sorted(ranks) == [8, 9, 10, 11, 12]:
            return True
    return False


# 02-2 获取最大皇家同花顺牌型
def get_max_royal_flush_hands(cards):
    result = []
    # 生成所有可能的 5 张牌的组合
    for combo in combinations(cards, 5):
        ranks = [card_to_int(card) // 4 for card in combo]
        suits = [card_to_int(card) % 4 for card in combo]
        # 检查当前组合是否为皇家同花顺
        if len(set(suits)) == 1 and sorted(ranks) == [8, 9, 10, 11, 12]:
            result.append(list(combo))

    return get_max_value_hands(result)


# 02-3 判断是否为顺子，输入为牌值
def is_straight_ranks(ranks):
    sorted_ranks = sorted(ranks)
    # Check for straight from A to 5
    if sorted_ranks == [0, 1, 2, 3, 12]:
        return True
    return all(b - a == 1 for a, b in zip(sorted_ranks[:-1], sorted_ranks[1:]))


# 02-4 判断是否为同花顺 *****可能同时为皇家同花顺*****
def is_straight_flush(cards):
    # 生成所有可能的 5 张牌的组合
    for combo in combinations(cards, 5):
        ranks = [card_to_int(card) // 4 for card in combo]
        suits = [card_to_int(card) % 4 for card in combo]
        # 检查当前组合是否为同花顺
        if len(set(suits)) == 1 and is_straight_ranks(ranks):
            return True
    return False


# 02-5 获取最大同花顺牌型
def get_max_straight_flush_hands(cards):
    result = []

    # 排除已经组成更大牌型
    if is_not_higher_hand(cards, 'Straight flush'):
        # 生成所有可能的 5 张牌的组合
        for combo in combinations(cards, 5):
            ranks = [card_to_int(card) // 4 for card in combo]
            suits = [card_to_int(card) % 4 for card in combo]

            # 检查当前组合是否为同花顺
            if len(set(suits)) == 1 and is_straight_ranks(ranks):
                result.append(list(combo))

    return get_max_value_straight_hands(result)


# 02-6 判断是否为四条
def is_four_of_a_kind(cards):
    for combo in combinations(cards, 5):
        counts = Counter(card_to_int(card) // 4 for card in combo)
        if any(count == 4 for count in counts.values()):
            return True
    return False


# 02-7 获取最大四条牌型
def get_max_four_of_a_kind_hands(cards):
    result = []

    # 排除已经组成更大牌型
    if is_not_higher_hand(cards, 'Four of a kind'):
        for combo in combinations(cards, 5):
            counts = Counter(card_to_int(card) // 4 for card in combo)
            if any(count == 4 for count in counts.values()):
                result.append(list(combo))

    return get_max_value_hands(result)


# 02-8 判断是否为葫芦 *****可能同时为四条*****
def is_full_house(cards):
    for combo in combinations(cards, 5):
        counts = Counter(card_to_int(card) // 4 for card in combo)
        if any(count == 3 for count in counts.values()) and any(count == 2 for count in counts.values()):
            return True
    return False


# 02-9 获取最大葫芦牌型
def get_max_full_house_hands(cards):
    result = []

    # 排除已经组成更大牌型
    if is_not_higher_hand(cards, 'Full house'):
        for combo in combinations(cards, 5):
            counts = Counter(card_to_int(card) // 4 for card in combo)
            if any(count == 3 for count in counts.values()) and any(count == 2 for count in counts.values()):
                result.append(list(combo))

    return get_max_value_hands(result)


# 02-10 判断是否为同花 *****可能同时为皇家同花顺/同花顺*****
def is_flush(cards):
    for combo in combinations(cards, 5):
        suits = [card_to_int(card) % 4 for card in combo]
        if len(set(suits)) == 1:
            return True
    return False


# 02-11 获取最大同花牌型
def get_max_flush_hands(cards):
    result = []

    # 排除已经组成更大牌型
    if is_not_higher_hand(cards, 'Flush'):
        for combo in combinations(cards, 5):
            suits = [card_to_int(card) % 4 for card in combo]
            if len(set(suits)) == 1:
                result.append(list(combo))

    return get_max_value_hands(result)


# 02-12 判断是否为顺子，输入为牌 *****可能同时为皇家同花顺/同花顺/同花*****
def is_straight(cards):
    for combo in combinations(cards, 5):
        ranks = [card_to_int(card) // 4 for card in combo]
        if is_straight_ranks(ranks):
            return True
    return False


# 02-13 获取最大顺子牌型
def get_max_straight_hands(cards):
    result = []

    # 排除已经组成更大牌型
    if is_not_higher_hand(cards, 'Straight'):
        for combo in combinations(cards, 5):
            ranks = [card_to_int(card) // 4 for card in combo]
            if is_straight_ranks(ranks):
                result.append(list(combo))

    return get_max_value_straight_hands(result)


# 02-14 判断是否为三条 *****可能同时为皇家同花顺/同花顺/四条/葫芦/同花/顺子*****
def is_three_of_a_kind(cards):
    for combo in combinations(cards, 5):
        counts = Counter(card_to_int(card) // 4 for card in combo)
        if any(count == 3 for count in counts.values()):
            return True
    return False


# 02-15 获取最大三条牌型
def get_max_three_of_a_kind_hands(cards):
    result = []

    # 排除已经组成更大牌型
    if is_not_higher_hand(cards, 'Three of a kind'):
        for combo in combinations(cards, 5):
            counts = Counter(card_to_int(card) // 4 for card in combo)
            if any(count == 3 for count in counts.values()):
                result.append(list(combo))

    return get_max_value_hands(result)


# 02-16 判断是否为两对 *****可能同时为皇家同花顺/同花顺/四条/葫芦/同花/顺子/三条*****
def is_two_pair(cards):
    for combo in combinations(cards, 5):
        counts = Counter(card_to_int(card) // 4 for card in combo)
        pair_count = sum(count == 2 for count in counts.values())
        if pair_count >= 2:
            return True
    return False


# 02-17 获取最大两对牌型
def get_max_two_pair_hands(cards):
    result = []

    # 排除已经组成更大牌型
    if is_not_higher_hand(cards, 'Two pair'):
        for combo in combinations(cards, 5):
            counts = Counter(card_to_int(card) // 4 for card in combo)
            pair_count = sum(count == 2 for count in counts.values())
            if pair_count >= 2:
                result.append(list(combo))

    return get_max_value_hands(result)


# 02-18 判断是否为一对 *****可能同时为皇家同花顺/同花顺/四条/葫芦/同花/顺子/三条/两对*****
def is_one_pair(cards):
    for combo in combinations(cards, 5):
        counts = Counter(card_to_int(card) // 4 for card in combo)
        if any(count == 2 for count in counts.values()):
            return True
    return False


# 02-19 获取最大一对牌型
def get_max_one_pair_hands(cards):
    result = []

    # 排除已经组成更大牌型
    if is_not_higher_hand(cards, 'One pair'):
        for combo in combinations(cards, 5):
            counts = Counter(card_to_int(card) // 4 for card in combo)
            if any(count == 2 for count in counts.values()):
                result.append(list(combo))

    return get_max_value_hands(result)


# 02-20 判断是否为高牌
def is_high_card(cards):
    if not is_one_pair(cards) and not is_two_pair(cards) and not is_three_of_a_kind(cards) and not is_straight(
            cards) and not is_flush(cards) and not is_full_house(cards) and not is_four_of_a_kind(
            cards) and not is_straight_flush(cards) and not is_royal_flush(cards):
        return True
    return False


# 02-21 获取最大高牌牌型
def get_max_high_card_hands(cards):
    result = []

    # 排除已经组成更大牌型
    if is_not_higher_hand(cards, 'High card'):
        for combo in combinations(cards, 5):
            counts = Counter(card_to_int(card) // 4 for card in combo)
            if any(count == 1 for count in counts.values()):
                result.append(list(combo))

    return get_max_value_hands(result)


##########          以上是判断不同牌型，并返回不同牌型的最大组合（02）          ##########


##########          以下是基于给定公共牌，查找不同牌型的手牌组合（03）          ##########

# 03-1 基于给定公共牌，查找所有可以组成皇家同花顺的手牌组合
def find_royal_flush_hands(board):
    # 任选三张必须包含AKQJT中的三张不重复的牌，并且必须是同花
    qualified_combo = [list(combo) for combo in combinations(set(board), 3)
                       if len(set(card_to_int(card) % 4 for card in combo)) == 1 and
                       set(card_to_int(card) // 4 for card in combo).issubset(set([8, 9, 10, 11, 12]))]
    # 得到合格的候选公共牌
    qualified_board = list(set([card for combo in qualified_combo for card in combo]))

    qualified_hands = []
    if len(qualified_board) in (3, 4):
        qualified_suit = qualified_board[0][1]
        diff = set(get_royal_flush_hands_by_suit(qualified_suit)) - set(qualified_board)
        # 如果候选公共牌是三张，则手牌组合只有一组
        if len(diff) == 2:
            qualified_hands.append(list(diff))
        # 如果候选公共牌是四张，则手牌组合是皇家同花顺一张补牌+任意一张不在board中的牌的组合
        else:
            royal_flush_draw = list(diff)
            remaining_cards = get_remaining_cards(board + royal_flush_draw, [])
            qualified_hands.extend([[card] + royal_flush_draw for card in remaining_cards])
    # 已经是皇家同花顺，手牌组合是任意两张不在board中的牌的组合
    elif len(qualified_board) == 5:
        remaining_cards = get_remaining_cards(board, [])
        qualified_hands.extend(combinations(remaining_cards, 2))

    return get_deduplication_sorted_hands(qualified_hands)


# 03-2 基于给定公共牌，查找所有可以组成同花顺的手牌组合
def find_straight_flush_hands(board):
    qualified_hands = []
    hand_name = 'Straight flush'
    if is_not_higher_hand(board, hand_name):
        # 任选三张不重复的牌必须是同花
        qualified_combo = [list(combo) for combo in combinations(set(board), 3)
                           if len(set(card_to_int(card) % 4 for card in combo)) == 1]
        # 得到合格的候选公共牌
        qualified_board = list(set(itertools.chain(*qualified_combo)))
        if len(qualified_board) in (3, 4, 5):
            qualified_suit = qualified_board[0][1]
            diff = set(get_flush_hands_by_suit(qualified_suit)) - set(qualified_board)
            # 已经是同花顺
            if is_straight_flush(qualified_board):
                remaining_cards = get_remaining_cards(board, [])
                qualified_hands.extend(combinations(remaining_cards, 2))
            else:
                # 需要一张就能组成同花顺
                for single_card in combinations(diff, 1):
                    single_card = list(single_card)
                    if is_straight_flush(qualified_board + single_card):
                        remaining_cards = get_remaining_cards(board + single_card, [])
                        qualified_hands.extend([[card] + single_card for card in remaining_cards])
                # 需要两张才能组成同花顺
                for two_cards in combinations(diff, 2):
                    two_cards = list(two_cards)
                    if is_straight_flush(qualified_board + two_cards):
                        qualified_hands.append(two_cards)

    # 排除会组成更高等级牌型的手牌
    good_hands = get_no_higher_hands(board, qualified_hands, hand_name)
    # 结果去重排序
    return get_deduplication_sorted_hands(good_hands)


# 03-3 基于给定公共牌，查找所有可以组成最大同花顺的手牌组合
def find_max_straight_flush_hands(board):
    qualified_hands = []
    # 如果是更大牌型
    if not is_not_higher_hand(board, 'Straight flush'):
        return []
    straight_flush_hands = find_straight_flush_hands(board)
    # 如果只有一组同花顺组合
    if len(straight_flush_hands) == 1:
        return get_deduplication_sorted_hands(straight_flush_hands)
    # 如果没有同花顺组合
    if len(straight_flush_hands) == 0:
        return []
    # 返回前两组最大的同花顺组合（因为有坚果阻断牌的存在）
    hand_values = [get_max_straight_flush_value(board + hand) for hand in straight_flush_hands]
    sorted_values = sorted(hand_values)
    max_value, second_max_value = sorted_values[-1], sorted_values[-2]
    qualified_hands = [hand for hand_value, hand in zip(hand_values, straight_flush_hands)
                       if (len(hand_values) in (2, 3) and hand_value in (max_value, second_max_value))
                       or hand_value == max_value]
    return get_deduplication_sorted_hands(qualified_hands)


# 03-4 基于给定公共牌，查找所有可以组成四条的手牌组合
def find_four_of_a_kind_hands(board):
    qualified_hands = []
    if not is_not_higher_hand(board, 'Four of a kind'):
        return []
    four_of_a_kind = get_n_of_a_kind_cards(board, 4)
    three_of_a_kind = get_n_of_a_kind_cards(board, 3)
    two_of_a_kind = get_n_of_a_kind_cards(board, 2)

    # 如果board本身包含四条，则输出所有不在公共牌的手牌组合
    if len(four_of_a_kind) == 1:
        qualified_hands.extend(sorted(combo) for combo in combinations(get_remaining_cards(board, []), 2))
    # 如果board本身包含三条，则输出三条其他花色+任意不在board公共牌的组合
    elif len(three_of_a_kind) == 1:
        other_suits_three = get_other_suits_cards(three_of_a_kind)
        remaining = get_remaining_cards(board + other_suits_three, [])
        qualified_hands.extend([card1, card2] for card1 in other_suits_three for card2 in remaining)
        # 如果是3+2，则输出对子的另外两张牌
        if len(two_of_a_kind) == 1:
            qualified_hands.append(get_other_suits_cards(two_of_a_kind))
    # 如果board本身有一对或两对，则输出对子的另外两张牌
    elif len(three_of_a_kind) == 0 and len(two_of_a_kind) in (1, 2):
        other_suits_two = get_other_suits_cards(two_of_a_kind)
        pairs = get_n_of_a_kind_cards(other_suits_two, 2)
        qualified_hands.extend(sorted(combo) for combo in pairs)

    return get_deduplication_sorted_hands(qualified_hands)


# 03-5 基于给定公共牌，查找所有可以组成最大四条的手牌组合
def find_max_four_of_a_kind_hands(board):
    qualified_hands = []
    # 确保board本身没有组成更大牌型
    if not is_not_higher_hand(board, 'Four of a kind'):
        return []

    four_of_a_kind_hands = find_four_of_a_kind_hands(board)
    if not four_of_a_kind_hands:
        return []

    # 将board+hand拆解成四条+kicker，并计算四条和kicker的值
    four_of_a_kind_ranks, four_of_a_kind_kicker_ranks = [], []
    max_four_of_a_kind_rank = max_kicker_rank = 0

    for hand in four_of_a_kind_hands:
        combo = board + hand
        four = get_flat_cards(get_n_of_a_kind_cards(combo, 4))
        kicker = sum((get_flat_cards(get_n_of_a_kind_cards(combo, n)) for n in (3, 2, 1)), [])

        four_rank = get_max_rank(four)
        four_of_a_kind_ranks.append(four_rank)
        max_four_of_a_kind_rank = max(max_four_of_a_kind_rank, four_rank)

        kicker_rank = get_max_rank(kicker)
        four_of_a_kind_kicker_ranks.append(kicker_rank)
        max_kicker_rank = max(max_kicker_rank, kicker_rank)

    rank_set = set(four_of_a_kind_ranks)
    if len(rank_set) > 1:
        qualified_hands = [hand for rank, hand in zip(four_of_a_kind_ranks, four_of_a_kind_hands) if
                           rank == max_four_of_a_kind_rank]
    else:
        qualified_hands = [hand for rank, hand in zip(four_of_a_kind_kicker_ranks, four_of_a_kind_hands) if
                           rank == max_kicker_rank]

    return get_deduplication_sorted_hands(qualified_hands)


# 03-6 基于给定公共牌，查找所有可以组成葫芦的手牌组合
def find_full_house_hands(board):
    qualified_hands = []
    if not is_not_higher_hand(board, 'Full house'):
        return qualified_hands

    # 如果board本身就是葫芦，则输出所有不在公共牌的手牌组合，排除会组成四条的组合(3+1或2+2)
    if is_full_house(board) == 1:
        three_of_a_kind = get_n_of_a_kind_cards(board, 3)
        two_of_a_kind = get_n_of_a_kind_cards(board, 2)
        to_be_foured = to_be_foured = get_other_suits_cards(three_of_a_kind)
        remaining = get_remaining_cards(board + to_be_foured, [])
        to_be_paired = get_other_suits_cards(two_of_a_kind)
        qualified_hands.extend(
            [hand for hand in combinations(remaining, 2) if not is_hand_in_hands(hand, [to_be_paired])])
    else:
        three_of_a_kind = get_n_of_a_kind_cards(board, 3)
        two_of_a_kind = get_n_of_a_kind_cards(board, 2)
        one_of_a_kind = get_n_of_a_kind_cards(board, 1)
        remaining = get_remaining_cards(board, [])

        if len(three_of_a_kind) == 1:
            # 3+1或3+1+1或3+2，排除会组成四条的组合
            if len(one_of_a_kind) > 0:
                to_be_paired = [card for hand in one_of_a_kind for card in get_other_suits_cards(hand)]
                to_be_foured = get_other_suits_cards(three_of_a_kind)
                no_paired_remaining = get_remaining_cards(board + to_be_paired + to_be_foured, [])
                qualified_hands.extend(
                    [[card] + list(combo) for card in to_be_paired for combo in combinations(no_paired_remaining, 1)])
                qualified_hands.extend(get_pairs(remaining))
            # 3+2，排除会组成四条的组合
            else:
                to_be_foured = get_other_suits_cards(three_of_a_kind)
                no_foured_remaining = get_remaining_cards(board + to_be_foured, [])
                qualified_hands.extend(get_pairs(no_foured_remaining))
        elif len(two_of_a_kind) == 2:
            # 对子的一张另外花色+不在board和对子另外花色的一张剩余牌
            for hand in two_of_a_kind:
                to_be_tripled = [card for card in get_other_suits_cards(hand)]
                no_tripled_remaining = get_remaining_cards(board + to_be_tripled, [])
                qualified_hands.extend(
                    [[card] + list(combo) for card in to_be_tripled for combo in combinations(no_tripled_remaining, 1)])
            # 单牌的手对组合
            for hand in one_of_a_kind:
                other_suits = get_other_suits_cards(hand)
                qualified_hands.extend(get_pairs(other_suits))
        elif len(two_of_a_kind) == 1:
            to_be_tripled = [card for hand in two_of_a_kind for card in get_other_suits_cards(hand)]
            to_be_paired = [card for hand in one_of_a_kind for card in get_other_suits_cards(hand)]
            pairs_in_single = get_pairs(to_be_paired)
            qualified_hands.extend([[t_tripled, t_paired] for t_tripled in to_be_tripled for t_paired in to_be_paired])
            qualified_hands.extend(pairs_in_single)

    return get_deduplication_sorted_hands(qualified_hands)


# 03-7 基于给定公共牌，查找所有可以组成最大葫芦的手牌组合
def find_max_full_house_hands(board):
    qualified_hands = []
    if not is_not_higher_hand(board, 'Full house'):
        return qualified_hands

    full_house_hands = find_full_house_hands(board)
    if full_house_hands:
        # 计算三条的牌面数值
        three_of_a_kind_values = [
            max(get_max_rank(three_of_a_kind[0]), get_max_rank(three_of_a_kind[1]))
            if len(three_of_a_kind) == 2
            else get_max_rank(three_of_a_kind[0])
            for hand in full_house_hands
            for three_of_a_kind in [get_n_of_a_kind_cards(get_full_house_hand(board, hand), 3)]
        ]
        max_three_value = max(three_of_a_kind_values)
        max_three_hands = [hand for hand, value in zip(full_house_hands, three_of_a_kind_values) if
                           value == max_three_value]

        # 计算对子的牌面数值
        two_of_a_kind_values = [
            max(get_max_rank(two_of_a_kind[0]), get_max_rank(two_of_a_kind[1]))
            if len(two_of_a_kind) == 2
            else (get_max_rank(two_of_a_kind[0]) if len(two_of_a_kind) == 1 else 0)
            for hand in max_three_hands
            for two_of_a_kind in [get_n_of_a_kind_cards(get_full_house_hand(board, hand), 2)]
        ]
        max_two_value = max(two_of_a_kind_values)
        qualified_hands = [hand for hand, value in zip(max_three_hands, two_of_a_kind_values) if value == max_two_value]

    return get_deduplication_sorted_hands(qualified_hands)


# 03-8 基于给定公共牌，查找所有可以组成同花的手牌组合
def find_flush_hands(board):
    qualified_hands = []
    if not is_not_higher_hand(board, 'Flush'):
        return qualified_hands

    # 任选三张不重复的牌必须是同花
    qualified_combo = [list(combo) for combo in combinations(set(board), 3)
                       if len(set(card_to_int(card) % 4 for card in combo)) == 1]
    # 得到合格的候选公共牌
    qualified_board = list(set([card for combo in qualified_combo for card in combo]))

    if len(qualified_board) in (3, 4, 5):
        # 得到剩余的同花牌
        qualified_suit = qualified_board[0][1]
        set_a = set(get_flush_hands_by_suit(qualified_suit))
        set_b = set(qualified_board)
        set_c = set_a - set_b
        list_c = list(set_c)

        # 排除会组成同花顺的牌
        two_card_straight_ranks = get_n_card_straight_missing_rank_values(qualified_board, 2)
        two_card_straight_hands = get_cards_by_ranks_and_suit(two_card_straight_ranks, qualified_suit)
        one_card_straight_ranks = get_n_card_straight_missing_rank_values(qualified_board, 1)
        one_card_straight_hands = get_cards_by_ranks_and_suit(one_card_straight_ranks, qualified_suit)

        # 如果合格候选公共牌已经是同花，则在剩余牌中任选两张，但其中一张或两张组合不能组成同花顺
        if is_flush(qualified_board):
            remaining_cards = get_remaining_cards(board, [])
            if len(one_card_straight_hands) > 0:
                remaining_cards = [card for card in remaining_cards if
                                   card not in get_flat_cards(one_card_straight_hands)]
            combos = combinations(remaining_cards, 2)
            qualified_hands = [combo for combo in combos if (
                        len(two_card_straight_hands) == 0 or not is_hand_in_hands(list(combo),
                                                                                  two_card_straight_hands))]
        else:
            # 如果无法形成同花顺，则输出：1. 两张成花时，剩余同花牌的任意两两组合；2. 单张成花时，剩余同花牌和可用牌的任意两两组合；
            if len(two_card_straight_hands) == 0 and len(one_card_straight_hands) == 0:
                if len(qualified_board) == 3:
                    qualified_hands = [combo for combo in combinations(list_c, 2)]
                elif len(qualified_board) == 4:
                    remaining_cards = get_remaining_cards(board + list_c, [])
                    qualified_hands = get_combo_from_two_list(remaining_cards, list_c)
            # 如果单张成同花顺，则剩余同花牌排除会成顺的同花牌
            elif len(one_card_straight_hands) > 0:
                flat_one_card_straight_hands = [item for sublist in one_card_straight_hands for item in sublist]
                list_c = [card for card in list_c if card not in flat_one_card_straight_hands]
                for combo in combinations(list_c, 1):
                    flush_draw = list(combo)
                    remaining_cards = get_remaining_cards(board + flush_draw, [])
                    qualified_hands.extend([[card] + flush_draw for card in remaining_cards if
                                            not is_hand_in_hands(flush_draw,
                                                                 one_card_straight_hands) and not is_hand_in_hands(
                                                [card], one_card_straight_hands)])
            # 如果两张成同花顺，则剩余同花牌排除会成顺的同花牌
            elif len(two_card_straight_hands) > 0:
                if len(qualified_board) == 3:
                    qualified_hands = [combo for combo in combinations(list_c, 2) if
                                       not is_hand_in_hands(list(combo), two_card_straight_hands)]
                elif len(qualified_board) == 4:
                    remaining_cards = get_remaining_cards(board + list_c, [])
                    qualified_hands = get_combo_from_two_list(remaining_cards, list_c)

    return get_deduplication_sorted_hands(qualified_hands)


# 03-9 基于给定公共牌，查找所有可以组成最大同花的手牌组合
def find_max_flush_hands(board):
    qualified_hands = []
    flush_hands = find_flush_hands(board)
    if not flush_hands:
        return []

    flush_suit = get_most_common_suit(board)
    max_suit_card = get_max_rank_suit_card(flush_hands, flush_suit)

    qualified_hands = [hand for hand in flush_hands if max_suit_card in hand]
    return get_deduplication_sorted_hands(qualified_hands)


# 03-10 基于给定公共牌，查找所有可以组成顺子的手牌组合
def find_straight_hands(board):
    qualified_hands = []
    if not is_not_higher_hand(board, 'Straight'):
        return qualified_hands

    # 如果公共牌本身已经是顺子
    if is_straight(board):
        remaining_cards = get_remaining_cards(board, [])
        # 如果公共牌有四张同样花色，则排除该花色
        same_suit_4 = check_same_suit(board, 4)
        if same_suit_4:
            remaining_cards = get_cards_except_suit(remaining_cards, same_suit_4)
        # 如果公共牌有三张同样花色，则排除该花色的两张组合
        same_suit_3 = check_same_suit(board, 3)
        two_cards_to_flush_combo = []
        if same_suit_3:
            other_suits_cards = [card for card in remaining_cards if card[1] != same_suit_3]
            suited_cards = get_cards_by_suit(other_suits_cards, same_suit_3)
            other_suited_cards = get_missing_cards_by_suit(suited_cards, same_suit_3)
            two_cards_to_flush_combo = get_combo_from_two_list(suited_cards, other_suited_cards)
        qualified_hands = [sorted(combo) for combo in combinations(remaining_cards, 2)
                           if not is_hand_in_hands(sorted(combo), two_cards_to_flush_combo)]
    else:
        two_card_straight_ranks = get_n_card_straight_missing_rank_values(board, 2)
        two_card_straight_hands = get_cards_by_ranks(two_card_straight_ranks)
        one_card_straight_ranks = get_n_card_straight_missing_rank_values(board, 1)
        one_card_straight_hands = get_cards_by_ranks(one_card_straight_ranks)

        # 如果单张成顺
        if len(one_card_straight_hands) > 0:
            same_suit_4 = check_same_suit(board, 4)
            same_suit_3 = check_same_suit(board, 3)
            suited_missing_cards = []
            # 如果公共牌有四张同样花色，则排除该花色的单张成顺牌
            if same_suit_4:
                suited_missing_cards = get_missing_cards_by_suit(board, same_suit_4)
                for combo in combinations(one_card_straight_hands, 1):
                    flat_combo = [item for sublist in list(combo) for item in sublist]
                    same_suit_in_combo = check_same_suit(flat_combo, 1)
                    if same_suit_4 != same_suit_in_combo:
                        remaining_cards = get_remaining_cards(board + flat_combo + suited_missing_cards, [])
                        qualified_hands.extend([[card] + flat_combo for card in remaining_cards])
            # 如果公共牌有三张同样花色，则排除该花色的两张成顺组合
            elif same_suit_3:
                suited_missing_cards = get_missing_cards_by_suit(board, same_suit_3)
                for combo in combinations(one_card_straight_hands, 1):
                    flat_combo = [item for sublist in list(combo) for item in sublist]
                    remaining_cards = get_remaining_cards(board + flat_combo, [])
                    for card in remaining_cards:
                        same_suit_in_combo = check_same_suit(flat_combo, 1)
                        same_suit_in_card = check_same_suit([card], 1)
                        if not (same_suit_3 == same_suit_in_combo and same_suit_in_combo == same_suit_in_card):
                            qualified_hands.append([card] + flat_combo)
            # 如果公共牌彩虹面
            else:
                for combo in combinations(one_card_straight_hands, 1):
                    flat_combo = [item for sublist in list(combo) for item in sublist]
                    same_suit_in_combo = check_same_suit(flat_combo, 1)
                    remaining_cards = get_remaining_cards(board + flat_combo, [])
                    qualified_hands.extend([[card] + flat_combo for card in remaining_cards])

        # 如果两张成顺
        if len(two_card_straight_hands) > 0:
            same_suit_4 = check_same_suit(board, 4)
            same_suit_3 = check_same_suit(board, 3)
            suited_missing_cards = []
            # 如果公共牌有四张同样花色，则排除该花色出现在两张成顺组合中
            if same_suit_4:
                suited_missing_cards = get_missing_cards_by_suit(board, same_suit_4)
                qualified_hands.extend([hand for hand in two_card_straight_hands
                                        if not (hand[0] in suited_missing_cards or hand[1] in suited_missing_cards)])
            # 如果公共牌有三张同样花色，则排除该花色的两张成顺组合
            elif same_suit_3:
                suited_missing_cards = get_missing_cards_by_suit(board, same_suit_3)
                qualified_hands.extend([hand for hand in two_card_straight_hands
                                        if not (hand[0] in suited_missing_cards and hand[1] in suited_missing_cards)])
            else:
                qualified_hands.extend([hand for hand in two_card_straight_hands])

    return get_deduplication_sorted_hands(qualified_hands)


# 03-11 基于给定公共牌，查找所有可以组成最大顺子的手牌组合
def find_max_straight_hands(board):
    qualified_hands = []
    straight_hands = find_straight_hands(board)
    if is_max_straight(board):
        return get_deduplication_sorted_hands(straight_hands)

    if straight_hands:
        hand_values = [get_max_straight_value(board + hand) for hand in straight_hands]
        max_value = max(hand_values)
        qualified_hands = [hand for hand, value in zip(straight_hands, hand_values) if value == max_value]

    return get_deduplication_sorted_hands(qualified_hands)


# 03-12 基于给定公共牌，查找所有可以组成三条的手牌组合
def find_three_of_a_kind_hands(board):
    qualified_hands = []
    if not is_not_higher_hand(board, 'Three of a kind'):
        return qualified_hands

    three_of_a_kind_cards = get_n_of_a_kind_cards(board, 3)
    two_of_a_kind_cards = get_n_of_a_kind_cards(board, 2)
    one_of_a_kind_cards = get_n_of_a_kind_cards(board, 1)

    # 如果公共牌本身已经包含三条
    if len(three_of_a_kind_cards) == 1:
        remaining_cards = get_remaining_cards(board, [])
        # 排除会组成四条的手牌
        to_be_foured_cards = get_other_suits_cards(three_of_a_kind_cards)
        remaining_cards = [card for card in remaining_cards if card not in to_be_foured_cards]
        # 排除会形成葫芦的手牌
        if len(one_of_a_kind_cards) > 0:
            to_be_paired_cards = get_other_suits_cards(one_of_a_kind_cards)
            remaining_cards = [card for card in remaining_cards if card not in to_be_paired_cards]

        # 如果公共牌包含三张同样花色的牌，则需要排除两张会组成同花的组合
        same_suit_on_board = check_same_suit(board, 3)
        two_cards_to_flush_combo = []
        if same_suit_on_board:
            suited_cards = get_cards_by_suit(remaining_cards, same_suit_on_board)
            two_cards_to_flush_combo = get_combo_from_one_list(suited_cards)

        # 排除两张成顺
        two_card_straight_ranks = get_n_card_straight_missing_rank_values(board, 2)
        two_card_straight_hands = get_cards_by_ranks(two_card_straight_ranks)

        # 排除手对
        pairs_in_remaining_cards = get_pairs(remaining_cards)

        qualified_hands = [list(combo) for combo in combinations(remaining_cards, 2)
                           if not is_hand_in_hands(list(combo), two_cards_to_flush_combo)
                           and not is_hand_in_hands(list(combo), two_card_straight_hands)
                           and not is_hand_in_hands(list(combo), pairs_in_remaining_cards)]

    # 如果公共牌本身含有一对
    elif len(two_of_a_kind_cards) == 1:
        # 在剩余的牌中排除一对的其他花色
        other_suits_cards = get_other_suits_cards(two_of_a_kind_cards)
        remaining_cards = get_remaining_cards(board + other_suits_cards, [])

        # 如果牌面单张成花，则在剩余牌中排除该花色
        same_suit_on_board = check_same_suit(board, 4)
        if same_suit_on_board:
            remaining_cards = [card for card in remaining_cards if card[1] != same_suit_on_board]

        # 排除会组成葫芦的组合
        one_of_a_kind_cards = get_n_of_a_kind_cards(board, 1)
        to_be_paired_cards = get_other_suits_cards(one_of_a_kind_cards)
        full_house_draws = get_combo_from_two_list(other_suits_cards, to_be_paired_cards)

        # 如果公共牌包含三张同样花色的牌，则需要排除两张会组成同花的组合
        same_suit_on_board = check_same_suit(board, 3)
        two_cards_to_flush_combo = []
        if same_suit_on_board:
            suited_cards = get_cards_by_suit(remaining_cards, same_suit_on_board)
            two_cards_to_flush_combo = get_combo_from_one_list(suited_cards)

        # 排除两张成顺组合
        two_card_straight_ranks = get_n_card_straight_missing_rank_values(board, 2)
        two_card_straight_hands = get_cards_by_ranks(two_card_straight_ranks)

        # 排除单张成顺组合
        one_card_straight_ranks = get_n_card_straight_missing_rank_values(board, 1)
        one_card_straight_hands = get_cards_by_ranks(one_card_straight_ranks)

        qualified_hands = [[card1, card2] for card1 in other_suits_cards for card2 in remaining_cards
                           if not is_hand_in_hands([card1, card2], full_house_draws)
                           and not is_hand_in_hands([card1, card2], two_cards_to_flush_combo)
                           and not is_hand_in_hands([card1, card2], two_card_straight_hands)
                           and not is_hand_in_hands([card2], one_card_straight_hands)]

    # 如果公共牌既没有三条也没有对子，则输出所有暗三条组合
    elif len(three_of_a_kind_cards) == 0 and len(two_of_a_kind_cards) == 0:
        other_suits_cards = get_other_suits_cards(one_of_a_kind_cards)
        pairs_in_other_suits_cards = get_pairs(other_suits_cards)
        qualified_hands = [hand for hand in pairs_in_other_suits_cards]

    return get_deduplication_sorted_hands(qualified_hands)


# 03-13 基于给定公共牌，查找所有可以组成最大三条的手牌组合
def find_max_three_of_a_kind_hands(board):
    qualified_hands = []
    three_of_a_kind_hands = find_three_of_a_kind_hands(board)
    if not three_of_a_kind_hands:
        return []

    max_rank = 0
    for hand in three_of_a_kind_hands:
        total_rank = sum_of_rank_values(board + hand)
        if total_rank > max_rank:
            max_rank = total_rank
            qualified_hands = [hand]
        elif total_rank == max_rank:
            qualified_hands.append(hand)

    return get_deduplication_sorted_hands(qualified_hands)


# 03-14 基于给定公共牌，查找所有可以组成两对的手牌组合
def find_two_pair_hands(board):
    qualified_hands = []
    if not is_not_higher_hand(board, 'Two pair'):
        return qualified_hands

    two_of_a_kind_cards = get_n_of_a_kind_cards(board, 2)

    # 如果公共牌本身包含两对
    if len(two_of_a_kind_cards) == 2:
        # 排除公共牌两对的其他花色牌
        remaining_cards = get_remaining_cards(board, [])
        to_be_tripped_or_foured_cards = get_other_suits_cards(two_of_a_kind_cards)
        remaining_cards = [card for card in remaining_cards if card not in to_be_tripped_or_foured_cards]

        # 如果公共牌包含三张同样花色的牌，则需要排除两张会组成同花的组合
        same_suit_on_board = check_same_suit(board, 3)
        two_cards_to_flush_combo = []
        if same_suit_on_board:
            suited_cards = get_cards_by_suit(remaining_cards, same_suit_on_board)
            two_cards_to_flush_combo = get_combo_from_one_list(suited_cards)

        # 排除所有两张成顺的组合
        two_card_straight_ranks = get_n_card_straight_missing_rank_values(board, 2)
        two_card_straight_hands = get_cards_by_ranks(two_card_straight_ranks)

        qualified_hands = [list(combo) for combo in combinations(remaining_cards, 2)
                           if not is_hand_in_hands(list(combo), two_cards_to_flush_combo)
                           and not is_hand_in_hands(list(combo), two_card_straight_hands)]

    # 如果公共牌本身包含一对
    elif len(two_of_a_kind_cards) == 1:
        # 单牌的其他花色作为候选牌之一
        one_of_a_kind_cards = get_n_of_a_kind_cards(board, 1)
        other_suits_cards = get_other_suits_cards(one_of_a_kind_cards)

        # 排除会组成三条和四条的对子其他花色牌，以及单张候选牌
        to_be_tripped_or_foured_cards = get_other_suits_cards(two_of_a_kind_cards)
        remaining_cards = get_remaining_cards(board + other_suits_cards + to_be_tripped_or_foured_cards, [])

        # 排除单张成花牌
        same_suit_on_board = check_same_suit(board, 4)
        if same_suit_on_board:
            remaining_cards = [card for card in remaining_cards if card[1] != same_suit_on_board]

        # 排除手对会形成的葫芦组合
        full_house_draws = get_pairs(other_suits_cards)

        # 如果公共牌包含三张同样花色的牌，则需要排除两张会组成同花的组合
        same_suit_on_board = check_same_suit(board, 3)
        two_cards_to_flush_combo = []
        if same_suit_on_board:
            suited_cards = get_cards_by_suit(remaining_cards, same_suit_on_board)
            two_cards_to_flush_combo = get_combo_from_one_list(suited_cards)

        # 排除两张成顺
        two_card_straight_ranks = get_n_card_straight_missing_rank_values(board, 2)
        two_card_straight_hands = get_cards_by_ranks(two_card_straight_ranks)

        # 排除单张成顺
        one_card_straight_ranks = get_n_card_straight_missing_rank_values(board, 1)
        one_card_straight_hands = get_cards_by_ranks(one_card_straight_ranks)

        # 候选牌+剩余牌
        sub_hands = [[card1, card2] for card1 in other_suits_cards for card2 in remaining_cards
                     if not is_hand_in_hands([card1, card2], full_house_draws)
                     and not is_hand_in_hands([card1, card2], two_cards_to_flush_combo)
                     and not is_hand_in_hands([card1, card2], two_card_straight_hands)
                     and not is_hand_in_hands([card2], one_card_straight_hands)]

        # 补充剩余牌中的对子组合，排除单张顺
        pairs_in_remaining_cards = get_pairs(remaining_cards)

        qualified_hands = sub_hands + [hand for hand in pairs_in_remaining_cards
                                       if not is_hand_in_hands([hand[0]], one_card_straight_hands)
                                       and not is_hand_in_hands([hand[1]], one_card_straight_hands)]

    # 如果公共牌中没有对子
    elif len(two_of_a_kind_cards) == 0:
        # 单牌的其他花色作为候选牌
        one_of_a_kind_cards = get_n_of_a_kind_cards(board, 1)
        other_suits_cards = get_other_suits_cards(one_of_a_kind_cards)

        # 排除单张成花牌
        same_suit_on_board = check_same_suit(board, 4)
        if same_suit_on_board:
            suited_cards = get_cards_by_suit(other_suits_cards, same_suit_on_board)
            other_suits_cards = [card for card in other_suits_cards if card not in suited_cards]

        # 排除暗三条
        pairs_in_other_suits_cards = get_pairs(other_suits_cards)

        # 如果公共牌包含三张同样花色的牌，则需要排除两张会组成同花的组合
        same_suit_on_board = check_same_suit(board, 3)
        two_cards_to_flush_combo = []
        if same_suit_on_board:
            remaining_cards = get_remaining_cards(board, [])
            suited_cards = get_cards_by_suit(remaining_cards, same_suit_on_board)
            two_cards_to_flush_combo = get_combo_from_one_list(suited_cards)

        combo_in_other_suits_cards = get_combo_from_one_list(other_suits_cards)
        qualified_hands = [hand for hand in combo_in_other_suits_cards
                           if not is_hand_in_hands(hand, pairs_in_other_suits_cards)
                           and not is_hand_in_hands(hand, two_cards_to_flush_combo)]

    return get_deduplication_sorted_hands(qualified_hands)


# 03-15 基于给定公共牌，查找所有可以组成最大两对的手牌组合
def find_max_two_pair_hands(board):
    qualified_hands = []
    two_pair_hands = find_two_pair_hands(board)
    if not two_pair_hands:
        return []
    max_rank = 0
    for hand in two_pair_hands:
        total_rank = sum_of_rank_values(board + hand)
        qualified_hands = [hand] if total_rank > max_rank else qualified_hands + [
            hand] if total_rank == max_rank else qualified_hands
        max_rank = max(max_rank, total_rank)

    return get_deduplication_sorted_hands(qualified_hands)


# 03-16 基于给定公共牌，查找所有可以组成一对的手牌组合
def find_one_pair_hands(board):
    qualified_hands = []
    if not is_not_higher_hand(board, 'One pair'):
        return qualified_hands

    remaining_cards = get_remaining_cards(board, [])
    two_of_a_kind_cards = get_n_of_a_kind_cards(board, 2)
    three_of_a_kind_cards = get_n_of_a_kind_cards(board, 3)

    # 公共牌已经包含两对或者三条
    if len(three_of_a_kind_cards) == 1 or len(two_of_a_kind_cards) == 2:
        return []

    # 公共牌已经有一对
    if len(two_of_a_kind_cards) == 1:
        # 排除对子的其他花色
        other_suits_cards = get_other_suits_cards(two_of_a_kind_cards)
        remaining_cards = [card for card in remaining_cards if card not in other_suits_cards]

        # 排除单牌的其他花色
        one_of_a_kind_cards = get_n_of_a_kind_cards(board, 1)
        other_suits_cards = get_other_suits_cards(one_of_a_kind_cards)
        remaining_cards = [card for card in remaining_cards if card not in other_suits_cards]

        # 排除单张成花
        same_suit_4 = check_same_suit(board, 4)
        if same_suit_4:
            remaining_cards = [card for card in remaining_cards if card[1] != same_suit_4]

        # 排除单张成顺
        one_card_straight_ranks = get_n_card_straight_missing_rank_values(board, 1)
        one_card_straight_hands = get_cards_by_ranks(one_card_straight_ranks)
        if one_card_straight_hands:
            remaining_cards = [card for card in remaining_cards if card not in get_flat_cards(one_card_straight_hands)]

        # 如果公共牌包含三张同样花色的牌，则需要排除两张会组成同花的组合
        same_suit_3 = check_same_suit(board, 3)
        two_cards_to_flush_combo = []
        if same_suit_3:
            suited_cards = get_cards_by_suit(remaining_cards, same_suit_3)
            two_cards_to_flush_combo = get_combo_from_one_list(suited_cards)

        # 如果公共牌包含两张成顺的牌，则需要排除两张成顺的组合
        two_card_straight_ranks = get_n_card_straight_missing_rank_values(board, 2)
        two_card_straight_hands = get_cards_by_ranks(two_card_straight_ranks)

        # 排除剩余牌中的对子
        pairs_in_remaining_cards = get_pairs(remaining_cards)

        qualified_hands = [list(combo) for combo in combinations(remaining_cards, 2)
                           if not is_hand_in_hands(list(combo), two_cards_to_flush_combo)
                           and not is_hand_in_hands(list(combo), two_card_straight_hands)
                           and not is_hand_in_hands(list(combo), pairs_in_remaining_cards)]

    # 公共牌不包含对子
    elif len(two_of_a_kind_cards) == 0:

        # 排除单牌的其他花色
        one_of_a_kind_cards = get_n_of_a_kind_cards(board, 1)
        other_suits_cards = get_other_suits_cards(one_of_a_kind_cards)
        remaining_cards = [card for card in remaining_cards if card not in other_suits_cards]

        # 排除单张成花
        same_suit_4 = check_same_suit(board, 4)
        if same_suit_4:
            remaining_cards = [card for card in remaining_cards if card[1] != same_suit_4]

        # 排除单张成顺
        one_card_straight_ranks = get_n_card_straight_missing_rank_values(board, 1)
        one_card_straight_hands = get_cards_by_ranks(one_card_straight_ranks)
        if one_card_straight_hands:
            remaining_cards = [card for card in remaining_cards if card not in get_flat_cards(one_card_straight_hands)]

        # 如果公共牌包含三张同样花色的牌，则需要排除两张会组成同花的组合
        same_suit_3 = check_same_suit(board, 3)
        two_cards_to_flush_combo = []
        if same_suit_3:
            suited_cards = get_cards_by_suit(remaining_cards, same_suit_3)
            two_cards_to_flush_combo = get_combo_from_one_list(suited_cards)

        # 如果公共牌包含两张成顺的牌，则需要排除两张成顺的组合
        two_card_straight_ranks = get_n_card_straight_missing_rank_values(board, 2)
        two_card_straight_hands = get_cards_by_ranks(two_card_straight_ranks)

        sub_hands = [[card1, card2] for card1 in other_suits_cards for card2 in remaining_cards
                     if not is_hand_in_hands([card1, card2], two_cards_to_flush_combo)
                     and not is_hand_in_hands([card1, card2], two_card_straight_hands)]

        # 增加剩余牌中的对子
        pairs_in_remaining_cards = get_pairs(remaining_cards)

        qualified_hands = sub_hands + [list(combo) for combo in pairs_in_remaining_cards]

    return get_deduplication_sorted_hands(qualified_hands)


# 03-17 基于给定公共牌，查找所有可以组成最大一对的手牌组合
def find_max_one_pair_hands(board):
    qualified_hands = []
    one_pair_hands = find_one_pair_hands(board)

    # 处理没有一对的情况
    if not one_pair_hands:
        return []

    max_rank = 0
    for hand in one_pair_hands:
        # 关键修复：检查hand是否为空
        if not hand:
            continue

        total_rank = sum_of_rank_values(get_one_pair_hand(board, hand))
        if total_rank > max_rank:
            qualified_hands = [hand]
            max_rank = total_rank
        elif total_rank == max_rank:
            qualified_hands.append(hand)

    return get_deduplication_sorted_hands(qualified_hands)


# 03-18 基于给定公共牌，查找所有可以组成高牌的手牌组合
def find_high_card_hands(board):
    qualified_hands = []
    if not is_not_higher_hand(board, 'High card'):
        return qualified_hands

    remaining_cards = get_remaining_cards(board, [])

    # 排除单牌的其他花色
    one_of_a_kind_cards = get_n_of_a_kind_cards(board, 1)
    other_suits_cards = get_other_suits_cards(one_of_a_kind_cards)
    remaining_cards = [card for card in remaining_cards if card not in other_suits_cards]

    # 排除单张成花
    same_suit_4 = check_same_suit(board, 4)
    if same_suit_4:
        remaining_cards = [card for card in remaining_cards if card[1] != same_suit_4]

    # 排除单张成顺
    one_card_straight_ranks = get_n_card_straight_missing_rank_values(board, 1)
    one_card_straight_hands = get_cards_by_ranks(one_card_straight_ranks)
    if one_card_straight_hands:
        remaining_cards = [card for card in remaining_cards if card not in get_flat_cards(one_card_straight_hands)]

    # 如果公共牌包含三张同样花色的牌，则需要排除两张会组成同花的组合
    same_suit_3 = check_same_suit(board, 3)
    two_cards_to_flush_combo = []
    if same_suit_3:
        suited_cards = get_cards_by_suit(remaining_cards, same_suit_3)
        two_cards_to_flush_combo = get_combo_from_one_list(suited_cards)

    # 如果公共牌包含两张成顺的牌，则需要排除两张成顺的组合
    two_card_straight_ranks = get_n_card_straight_missing_rank_values(board, 2)
    two_card_straight_hands = get_cards_by_ranks(two_card_straight_ranks)

    # 排除剩余牌中的对子
    pairs_in_remaining_cards = get_pairs(remaining_cards)

    qualified_hands = [list(combo) for combo in combinations(remaining_cards, 2)
                       if not is_hand_in_hands(list(combo), two_cards_to_flush_combo)
                       and not is_hand_in_hands(list(combo), two_card_straight_hands)
                       and not is_hand_in_hands(list(combo), pairs_in_remaining_cards)]

    return get_deduplication_sorted_hands(qualified_hands)


# 03-19 基于给定公共牌，查找所有可以组成最大高牌的手牌组合
def find_max_high_card_hands(board):
    qualified_hands = []
    high_card_hands = find_high_card_hands(board)
    if not high_card_hands:
        return []

    max_rank = 0
    for hand in high_card_hands:
        total_rank = sum_of_rank_values(get_high_card_hand(board, hand))
        qualified_hands = [hand] if total_rank > max_rank else (
            qualified_hands + [hand] if total_rank == max_rank else qualified_hands)
        max_rank = max(max_rank, total_rank)

    return get_deduplication_sorted_hands(qualified_hands)


# 03-20 查找与公共牌组成最大牌型和组合；已知问题：牌面是坚果顺时，效率较低；顺子处理效率略低；
def find_nuts_hands(board):
    # 皇家同花顺
    royal_flush_hands = find_royal_flush_hands(board)

    if len(royal_flush_hands) > 0:
        return 'Royal flush', royal_flush_hands

    # 同花顺
    straight_flush_hands = find_max_straight_flush_hands(board)

    if len(straight_flush_hands) > 0:
        return 'Straight flush', straight_flush_hands

    # 四条
    four_of_a_kind_hands = find_max_four_of_a_kind_hands(board)

    if len(four_of_a_kind_hands) > 0:
        return 'Four of a kind', four_of_a_kind_hands

    # 葫芦，有公对的情况下，四条比葫芦大，因此葫芦代码在没有做范围限定时，不会被执行

    # 同花
    flush_hands = find_max_flush_hands(board)

    if len(flush_hands) > 0:
        return 'Flush', flush_hands

    # 顺子
    straight_hands = find_max_straight_hands(board)

    if len(straight_hands) > 0:
        return 'Straight', straight_hands

    # 三条
    three_of_a_kind_hands = find_max_three_of_a_kind_hands(board)

    if len(three_of_a_kind_hands) > 0:
        return 'Three of a kind', three_of_a_kind_hands

    # 两对，三条比两对大，因此两对代码在没有做范围限定时，不会被执行

    # 一对，三条比一对大，因此一对代码在没有做范围限定时，不会被执行

    # 高牌，三条比高牌大，因此高牌代码在没有做范围限定时，不会被执行


##########          以上是基于给定公共牌，查找不同牌型的手牌组合（03）          ##########


##########          以下是基于给定公共牌和手牌，查找不同牌型的补牌组合（04）          ##########

# 04-1 查找所有可以组成一对的补牌组合
def find_one_pair_outs(board, hand):
    qualified_outs = []
    good_outs = []
    hand_name = 'One pair'

    # 公共牌+手牌已经是更高等级牌型，或者公共牌已发完
    if not (is_not_higher_hand(board + hand, hand_name) and len(board) in (3, 4)):
        return []

    # 手牌的其他花色
    other_suits_cards = get_other_suits_cards(hand)

    # 合格的补牌需要大于公共牌的最大牌
    qualified_outs = [
        card for card in other_suits_cards
        if get_max_rank([card]) > get_max_rank(board)
    ]

    # 公共牌+手牌+补牌的牌型需要是一对
    good_outs = [
        outs for outs in qualified_outs
        if get_hand_name(board + hand + [outs]) == 'One pair'
    ]

    return get_deduplication_sorted_hand(good_outs)


# 04-2 查找所有可以组成两对的补牌组合
def find_two_pair_outs(board, hand):
    qualified_outs = []
    good_outs = []
    hand_name = 'Two pair'

    # 公共牌+手牌已经是更高等级牌型，或者公共牌已发完
    if not (is_not_higher_hand(board + hand, hand_name) and len(board) in (3, 4)):
        return []

    two_of_a_kind_cards = get_n_of_a_kind_cards(board, 2)

    # 如果公共牌本身已经是两对，手牌的其他花色牌要大于公共牌的第二大对子
    if len(two_of_a_kind_cards) == 2:
        pair_max_rank, pair_second_rank = sorted(
            [get_max_rank(two_of_a_kind_cards[0]), get_max_rank(two_of_a_kind_cards[1])], reverse=True)
        other_suits_cards_of_hand = get_other_suits_cards(hand)
        qualified_outs = [
            card for card in other_suits_cards_of_hand
            if get_max_rank([card]) > pair_second_rank
        ]

    # 如果公共牌本身有一对，手牌的其他花色牌要大于公共牌单牌的最大值->改为大于公共牌的最大值
    elif len(two_of_a_kind_cards) == 1:
        one_of_a_kind_cards = get_n_of_a_kind_cards(board, 1)
        # board_max_rank = max([get_max_rank(card) for card in one_of_a_kind_cards])
        board_max_rank = get_max_rank(board)
        other_suits_cards_of_hand = get_other_suits_cards(hand)
        qualified_outs = [
            card for card in other_suits_cards_of_hand
            if get_max_rank([card]) > board_max_rank
        ]

    # 如果公共牌没有对子
    else:
        combo = board + hand
        two_of_a_kind_cards = get_n_of_a_kind_cards(combo, 2)

        # 如果公共牌+手牌有一对
        if len(two_of_a_kind_cards) == 1:

            # 如果手牌有一对，并且是超对，公共牌单牌的其他花色都是补牌
            two_of_a_kind_cards_on_hand = get_n_of_a_kind_cards(hand, 2)
            if len(two_of_a_kind_cards_on_hand) == 1:
                one_of_a_kind_cards_on_board = get_n_of_a_kind_cards(board, 1)
                board_max_rank = max([get_max_rank(card) for card in one_of_a_kind_cards_on_board])
                other_suits_cards_of_board = get_other_suits_cards(board)
                hand_max_rank = get_max_rank(hand)
                if hand_max_rank > board_max_rank:
                    qualified_outs = [
                        card for card in other_suits_cards_of_board
                    ]
            # 如果公共牌+手牌组成一对，手牌的其他花色是补牌
            # 手牌的其他花色，要大于公共牌最大牌
            else:
                other_suits_cards_of_hand = get_other_suits_cards(hand)
                board_max_rank = get_max_rank(board)
                outs_max_rank = get_max_rank(other_suits_cards_of_hand)

                if outs_max_rank > board_max_rank:
                    qualified_outs = [
                        card for card in other_suits_cards_of_hand
                    ]

    # 确保公共牌+手牌+补牌不会组成更高等级的牌型
    good_outs = [
        outs for outs in qualified_outs
        if get_hand_name(board + hand + [outs]) == hand_name
    ]

    return get_deduplication_sorted_hand(good_outs)


# 04-3 查找所有可以组成三条的补牌组合
def find_three_of_a_kind_outs(board, hand):
    qualified_outs = []
    good_outs = []
    hand_name = 'Three of a kind'

    # 公共牌+手牌已经是更高等级牌型，或者公共牌已发完
    if not (is_not_higher_hand(board + hand, hand_name) and len(board) in (3, 4)):
        return []

    # 公共牌+手牌已经是三条，则没有补牌
    if is_three_of_a_kind(board + hand):
        return []

    # 公共牌+手牌有一对，手牌的另外单牌的其他花色是补牌；或者，手牌是对子，对子的其他花色是补牌；
    two_of_a_kind_cards_on_board = get_n_of_a_kind_cards(board, 2)
    qualified_outs = [
        other_suits_card
        for combo in combinations(board + hand, 4)
        for two_of_a_kind_cards in [get_n_of_a_kind_cards(combo, 2)]
        if len(two_of_a_kind_cards) == 1 and not len(two_of_a_kind_cards_on_board) == 1
        for other_suits_card in get_other_suits_cards(two_of_a_kind_cards)
    ]

    # 确保公共牌+手牌+补牌不会组成更高等级的牌型
    good_outs = [
        outs for outs in qualified_outs
        if get_hand_name(board + hand + [outs]) == hand_name
    ]

    return get_deduplication_sorted_hand(good_outs)


# 04-4 查找所有可以组成顺子的补牌组合
def find_straight_outs(board, hand):
    qualified_outs = []
    good_outs = []
    hand_name = 'Straight'

    # 公共牌+手牌已经是更高等级牌型，或者公共牌已发完
    if not (is_not_higher_hand(board + hand, hand_name) and len(board) in (3, 4)):
        return []

    # 如果公共牌+手牌已经是顺子，则获取顺子的最大值
    max_rank = 0
    if is_straight(board + hand):
        max_straight_hands = get_max_straight_hands(board + hand)
        for straight_hand in max_straight_hands:
            max_rank = get_max_straight_value(straight_hand)

    # 如果单张成顺大于已有顺子，则是补牌；但当公共牌+补牌顺子时，同时也要跟手牌组成更大的顺子，否则不是补牌；
    straight_missing_rank_values = get_n_card_straight_missing_rank_values(board + hand, 1)
    if straight_missing_rank_values:
        straight_missing_cards = get_flat_cards(get_cards_by_ranks(straight_missing_rank_values))
        qualified_outs = [
            card for card in straight_missing_cards
            if get_max_straight_value(board + hand + [card]) > max_rank
               and (not is_straight(board + [card]) or (is_straight(board + [card]) and get_max_straight_value(
                board + hand + [card]) > get_max_straight_value(board + [card])))
        ]

    # 确保公共牌+手牌+补牌不会组成更高等级的牌型
    good_outs = [
        outs for outs in qualified_outs
        if get_hand_name(board + hand + [outs]) == hand_name
    ]

    return get_deduplication_sorted_hand(good_outs)


# 04-5-0 单张成花时，判断是否同花补牌是坚果或第二大坚果
def is_nut_or_second_nut_flush(qualified_outs, board, hand):
    # 提取所有可能的花色
    all_cards = board + hand + qualified_outs
    possible_suits = set(card[-1] for card in all_cards)

    # 定义牌面等级顺序（降序）
    rank_order = 'AKQJT98765432'

    # 遍历每种花色
    for suit in possible_suits:
        # 提取该花色的所有牌
        flush_cards = [card for card in all_cards if card.endswith(suit)]

        # 无法形成5张同花，跳过
        if len(flush_cards) < 5:
            continue

        # 获取该花色的所有牌面等级（去重）
        flush_ranks = sorted(
            {card[0] for card in flush_cards},
            key=lambda x: rank_order.index(x)
        )

        # 提取所有可能的同花牌（按降序排列）
        all_possible_flush_ranks = [r for r in rank_order if r in flush_ranks]

        # 补牌中缺失的牌（即未在补牌中的牌）
        missing_in_outs = [
            r for r in all_possible_flush_ranks
            if f"{r}{suit}" not in board
        ]

        # 只关注最大的2张缺失牌
        top_two_missing = missing_in_outs[:2]

        # 检查这2张牌的分布
        if len(top_two_missing) != 2:
            continue

        # 计算在公共牌和手牌中的数量
        in_hand = [r for r in top_two_missing if f"{r}{suit}" in hand]

        # 判断是否满足条件：1张在手牌
        if len(in_hand) == 1:
            return True

    return False


# 04-5 查找所有可以组成同花的补牌组合
def find_flush_outs(board, hand):
    qualified_outs = []
    good_outs = []
    hand_name = 'Flush'

    # 公共牌+手牌已经是更高等级牌型，或者公共牌已发完
    if not (is_not_higher_hand(board + hand, hand_name) and len(board) in (3, 4)):
        return []

    # 公共牌+手牌已经是同花，则没有补牌
    if is_flush(board + hand):
        return []

    # 任选四张不重复的牌必须是同花，同花的其他牌如果不在公共牌+手牌中，则是补牌，但补牌+公共牌不能是同花
    qualified_outs = [
        rank + suit
        for combo in combinations(board + hand, 4)
        if len(set([card_to_int(card) % 4 for card in combo])) == 1
        for qualified_board in [list(combo)]
        for suit in [qualified_board[0][-1]]
        for rank in RANKS
        if is_flush(qualified_board + [rank + suit])
        and rank + suit not in board + hand
        and not is_flush(board + [rank + suit])
    ]

    # 确保公共牌+手牌+补牌不会组成更高等级的牌型；如果是单张成花的牌面，只买nuts和second nuts
    good_outs = [
        outs for outs in qualified_outs
        if get_hand_name(board + hand + [outs]) == hand_name and (
                    is_nut_or_second_nut_flush(qualified_outs, board, hand) or hand[0][1] == hand[1][1])
    ]

    return get_deduplication_sorted_hand(good_outs)


# 04-6 查找所有可以组成葫芦的补牌组合
def find_full_house_outs(board, hand):
    hand_name = 'Full house'
    if not (is_not_higher_hand(board + hand, hand_name) and len(board) in (3, 4)):
        return []

    max_sum_rank = max([sum([RANK_VALUES[card[:-1]] for card in full_house_hand])
                        for full_house_hand in get_max_full_house_hands(board + hand)]
                       if is_full_house(board + hand) else [0])

    one_of_a_kind_cards_on_hand = get_n_of_a_kind_cards(hand, 1)
    two_of_a_kind_cards_on_hand = get_n_of_a_kind_cards(hand, 2)
    other_suits_cards_on_hand = get_other_suits_cards(
        one_of_a_kind_cards_on_hand if one_of_a_kind_cards_on_hand else two_of_a_kind_cards_on_hand)

    qualified_outs = [
        other_suits_card
        for combo in combinations(board + hand, 4)
        for three_of_a_kind_cards in [get_n_of_a_kind_cards(combo, 3)]
        for two_of_a_kind_cards in [get_n_of_a_kind_cards(combo, 2)]
        for one_of_a_kind_cards in [get_n_of_a_kind_cards(combo, 1)]
        for other_suits_cards in [
            get_other_suits_cards(one_of_a_kind_cards) if len(three_of_a_kind_cards) == 1 and len(
                one_of_a_kind_cards) == 1
            else get_other_suits_cards(two_of_a_kind_cards) if len(two_of_a_kind_cards) == 2
            else []
        ]
        for other_suits_card in other_suits_cards
        if sum([RANK_VALUES[card[:-1]] for card in list(combo) + [other_suits_card]]) > max_sum_rank
           and other_suits_card in other_suits_cards_on_hand
    ]

    good_outs = [
        outs for outs in qualified_outs
        if get_hand_name(board + hand + [outs]) == hand_name
    ]

    return get_deduplication_sorted_hand(good_outs)


# 04-7 查找所有可以组成四条的补牌组合，*******board三条理论上不是补牌，除非Hero手牌有A高张*******
def find_four_of_a_kind_outs(board, hand):
    qualified_outs = []
    good_outs = []
    hand_name = 'Four of a kind'

    # 公共牌+手牌已经是更高等级牌型，或者公共牌已发完
    if not (is_not_higher_hand(board + hand, hand_name) and len(board) in (3, 4)):
        return []

    # 如果公共牌+手牌已经是四条，则没有补牌
    if is_four_of_a_kind(board + hand):
        return []

    # 任选四张不重复的牌必须包含三条，但公共牌三条的其他花色不是补牌
    three_of_a_kind_cards_on_board = get_n_of_a_kind_cards(board, 3)
    qualified_outs = [
        card
        for combo in combinations(board + hand, 4)
        for three_of_a_kind_cards in [get_n_of_a_kind_cards(combo, 3)]
        if len(three_of_a_kind_cards) == 1 and not len(three_of_a_kind_cards_on_board) == 1
        for card in get_other_suits_cards(three_of_a_kind_cards)
    ]

    # 确保公共牌+手牌+补牌不会组成更高等级的牌型
    good_outs = [
        outs for outs in qualified_outs
        if get_hand_name(board + hand + [outs]) == hand_name
    ]

    return get_deduplication_sorted_hand(good_outs)


# 04-8 查找所有可以组成同花顺的补牌组合
def find_straight_flush_outs(board, hand):
    qualified_outs = []
    good_outs = []
    hand_name = 'Straight flush'

    # 公共牌+手牌已经是更高等级牌型，或者公共牌已发完
    if not (is_not_higher_hand(board + hand, hand_name) and len(board) in (3, 4)):
        return []

    # 如果公共牌+手牌已经是同花顺，则获取最大同花顺值
    max_rank = 0
    if is_straight_flush(board + hand):
        max_rank = max([get_max_straight_value(hand) for hand in get_max_straight_flush_hands(board + hand)], default=0)

    # 任选四张不重复的牌必须是同花，补牌需要组成同花顺，并且大于已有同花顺，以及公共牌+补牌不能是同花顺（与手牌组成更大的同花顺除外）
    qualified_outs = [
        rank + suit
        for combo in combinations(board + hand, 4)
        if len(set([card_to_int(card) % 4 for card in combo])) == 1
        for suit in [list(combo)[0][-1]]
        for rank in RANKS
        if is_straight_flush(list(combo) + [rank + suit]) and rank + suit not in board + hand
        for new_max_rank in [get_max_straight_value(list(combo) + [rank + suit])]
        if new_max_rank > max_rank and (
                    not is_straight_flush(board + [rank + suit]) or new_max_rank > get_max_straight_value(
                board + [rank + suit]))
    ]

    # 确保公共牌+手牌+补牌不会组成更高等级的牌型
    good_outs = [
        outs for outs in qualified_outs
        if get_hand_name(board + hand + [outs]) == hand_name
    ]

    return get_deduplication_sorted_hand(good_outs)


# 04-9 查找所有可以组成皇家同花顺的补牌组合
def find_royal_flush_outs(board, hand):
    # 公共牌+手牌已经是皇家同花顺，或者公共牌已发完
    if is_royal_flush(board + hand) or len(board) not in (3, 4):
        return []

    # 任选四张必须包含AKQJT中的四张不重复的牌，并且必须是同花
    unique_hands = list(set(board + hand))
    qualified_combo = [
        list(combo)
        for combo in combinations(unique_hands, 4)
        if len(set([card_to_int(card) % 4 for card in combo])) == 1
           and set([card_to_int(card) // 4 for card in combo]).issubset(set([8, 9, 10, 11, 12]))
    ]

    # 得到合格的候选公共牌，单张成同花顺时是补牌
    qualified_board = list(set(itertools.chain(*qualified_combo)))
    if len(qualified_board) == 4:
        qualified_suit = qualified_board[0][1]
        set_a = set(get_royal_flush_hands_by_suit(qualified_suit))
        set_b = set(qualified_board)
        royal_flush_draw = list(set_a - set_b)
        return get_deduplication_sorted_hand(royal_flush_draw)

    return []


# 04-10 查找所有补牌组合
def find_hero_outs(board, hand):
    outs_name = []
    hero_outs = []

    hero_hand_name = get_hand_name(board + hand)

    if hero_hand_name == 'High card':

        one_pair_outs = find_one_pair_outs(board, hand)

        if len(one_pair_outs) > 0:
            outs_name.append('One pair')
            hero_outs.append(one_pair_outs)

        straight_outs = find_straight_outs(board, hand)

        if len(straight_outs) > 0:
            outs_name.append('Straight')
            hero_outs.append(straight_outs)

        flush_outs = find_flush_outs(board, hand)

        if len(flush_outs) > 0:
            outs_name.append('Flush')
            hero_outs.append(flush_outs)

        straight_flush_outs = find_straight_flush_outs(board, hand)

        if len(straight_flush_outs) > 0:
            outs_name.append('Straight flush')
            hero_outs.append(straight_flush_outs)

        royal_flush_outs = find_royal_flush_outs(board, hand)

        if len(royal_flush_outs) > 0:
            outs_name.append('Royal flush')
            hero_outs.append(royal_flush_outs)

    elif hero_hand_name == 'One pair':

        two_pair_outs = find_two_pair_outs(board, hand)

        if len(two_pair_outs) > 0:
            outs_name.append('Two pair')
            hero_outs.append(two_pair_outs)

        three_of_a_kind_outs = find_three_of_a_kind_outs(board, hand)

        if len(three_of_a_kind_outs) > 0:
            outs_name.append('Three of a kind')
            hero_outs.append(three_of_a_kind_outs)

        straight_outs = find_straight_outs(board, hand)

        if len(straight_outs) > 0:
            outs_name.append('Straight')
            hero_outs.append(straight_outs)

        flush_outs = find_flush_outs(board, hand)

        if len(flush_outs) > 0:
            outs_name.append('Flush')
            hero_outs.append(flush_outs)

        straight_flush_outs = find_straight_flush_outs(board, hand)

        if len(straight_flush_outs) > 0:
            outs_name.append('Straight flush')
            hero_outs.append(straight_flush_outs)

        royal_flush_outs = find_royal_flush_outs(board, hand)

        if len(royal_flush_outs) > 0:
            outs_name.append('Royal flush')
            hero_outs.append(royal_flush_outs)

    elif hero_hand_name == 'Two pair':

        straight_outs = find_straight_outs(board, hand)

        if len(straight_outs) > 0:
            outs_name.append('Straight')
            hero_outs.append(straight_outs)

        flush_outs = find_flush_outs(board, hand)

        if len(flush_outs) > 0:
            outs_name.append('Flush')
            hero_outs.append(flush_outs)

        full_house_outs = find_full_house_outs(board, hand)

        if len(full_house_outs) > 0:
            outs_name.append('Full house')
            hero_outs.append(full_house_outs)

        straight_flush_outs = find_straight_flush_outs(board, hand)

        if len(straight_flush_outs) > 0:
            outs_name.append('Straight flush')
            hero_outs.append(straight_flush_outs)

        royal_flush_outs = find_royal_flush_outs(board, hand)

        if len(royal_flush_outs) > 0:
            outs_name.append('Royal flush')
            hero_outs.append(royal_flush_outs)

    elif hero_hand_name == 'Three of a kind':

        straight_outs = find_straight_outs(board, hand)

        if len(straight_outs) > 0:
            outs_name.append('Straight')
            hero_outs.append(straight_outs)

        flush_outs = find_flush_outs(board, hand)

        if len(flush_outs) > 0:
            outs_name.append('Flush')
            hero_outs.append(flush_outs)

        full_house_outs = find_full_house_outs(board, hand)

        if len(full_house_outs) > 0:
            outs_name.append('Full house')
            hero_outs.append(full_house_outs)

        four_of_a_kind_outs = find_four_of_a_kind_outs(board, hand)

        if len(four_of_a_kind_outs) > 0:
            outs_name.append('Four of a kind')
            hero_outs.append(four_of_a_kind_outs)

        straight_flush_outs = find_straight_flush_outs(board, hand)

        if len(straight_flush_outs) > 0:
            outs_name.append('Straight flush')
            hero_outs.append(straight_flush_outs)

        royal_flush_outs = find_royal_flush_outs(board, hand)

        if len(royal_flush_outs) > 0:
            outs_name.append('Royal flush')
            hero_outs.append(royal_flush_outs)

    elif hero_hand_name == 'Straight':

        flush_outs = find_flush_outs(board, hand)

        if len(flush_outs) > 0:
            outs_name.append('Flush')
            hero_outs.append(flush_outs)

        straight_flush_outs = find_straight_flush_outs(board, hand)

        if len(straight_flush_outs) > 0:
            outs_name.append('Straight flush')
            hero_outs.append(straight_flush_outs)

        royal_flush_outs = find_royal_flush_outs(board, hand)

        if len(royal_flush_outs) > 0:
            outs_name.append('Royal flush')
            hero_outs.append(royal_flush_outs)

    elif hero_hand_name == 'Flush':

        straight_flush_outs = find_straight_flush_outs(board, hand)

        if len(straight_flush_outs) > 0:
            outs_name.append('Straight flush')
            hero_outs.append(straight_flush_outs)

        royal_flush_outs = find_royal_flush_outs(board, hand)

        if len(royal_flush_outs) > 0:
            outs_name.append('Royal flush')
            hero_outs.append(royal_flush_outs)

    elif hero_hand_name == 'Full house':

        four_of_a_kind_outs = find_four_of_a_kind_outs(board, hand)

        if len(four_of_a_kind_outs) > 0:
            outs_name.append('Four of a kind')
            hero_outs.append(four_of_a_kind_outs)

    elif hero_hand_name == 'Straight flush':

        royal_flush_outs = find_royal_flush_outs(board, hand)

        if len(royal_flush_outs) > 0:
            outs_name.append('Royal flush')
            hero_outs.append(royal_flush_outs)

    return outs_name, hero_outs


##########          以上是基于给定公共牌和手牌，查找不同牌型的补牌组合（04）          ##########

##########          以下是一些高级概念函数（05）          ##########

# 05-1 查找坚果阻挡牌
def find_nuts_blocker(board):
    nuts_blockers = []

    nuts_name, nuts_hands = find_nuts_hands(board)
    flush_common_element = get_common_element_in_flush_hands(nuts_hands)
    straight_common_element = find_common_element_in_straight_hands(nuts_hands)

    if nuts_name in ('Flush', 'Straight flush',
                     'Royal flush') and flush_common_element != 'No common element in flush hands':
        nuts_blockers.append(flush_common_element)
    elif nuts_name in ('Straight') and straight_common_element != 'No common element in straight hands':
        for suit in SUITS:
            nuts_blockers.append([straight_common_element[0] + suit])
    else:
        # 初始化一个空集合用于存储去重后的元素
        unique_elements = set()

        # 遍历列表 a 中的每个子列表
        for sublist in nuts_hands:
            # 遍历子列表中的每个元素
            for element in sublist:
                # 将元素添加到集合中，集合会自动去重
                unique_elements.add(element)

        # 将集合转换为列表，方便后续操作和输出
        nuts_blockers = list(unique_elements)

    # 对结果列表进行排序，让输出更有序
    nuts_blockers.sort()

    return nuts_name, nuts_blockers


# 05-2 查找坚果牌范围优势
def find_nuts_advantage(hero_hand, hero_range, villain_hand, villain_range, board):
    nuts_name, nuts_hands = get_nuts_hands(board)
    hero_nuts_equity = 0
    villain_nuts_equity = 0

    hero_hand = [sorted(sublist) for sublist in hero_hand]
    villain_hand = [sorted(sublist) for sublist in villain_hand]

    for hand in nuts_hands:

        hand = sorted(hand)

        try:
            index = hero_hand.index(hand)
            hero_nuts_equity += hero_range[index]
        except ValueError:
            error_message = 'Nuts hand is not in the range of hero'

        try:
            index = villain_hand.index(hand)
            villain_nuts_equity += villain_range[index]
        except ValueError:
            error_message = 'Nuts hand is not in the range of villain'

    total_equity = hero_nuts_equity + villain_nuts_equity

    if total_equity > 0:
        return round(hero_nuts_equity / total_equity, 4), round(villain_nuts_equity / total_equity, 4)
    else:
        return 0, 0


# 05-3 查找范围优势
def find_advantage(hero_hand, hero_range, villain_hand, villain_range, board):
    hero_nuts_equity = 0
    villain_nuts_equity = 0

    hero_hand = [sorted(sublist) for sublist in hero_hand]
    villain_hand = [sorted(sublist) for sublist in villain_hand]

    # 顶对以上的范围组合
    good_hands = []

    max_one_pair_hands = find_max_one_pair_hands(board)

    if isinstance(max_one_pair_hands, list):
        good_hands += max_one_pair_hands

    two_pair_hands = find_two_pair_hands(board)

    if isinstance(two_pair_hands, list):
        good_hands += two_pair_hands

    three_of_a_kind_hands = find_three_of_a_kind_hands(board)

    if isinstance(three_of_a_kind_hands, list):
        good_hands += three_of_a_kind_hands

    straight_hands = find_straight_hands(board)

    if isinstance(straight_hands, list):
        good_hands += straight_hands

    flush_hands = find_flush_hands(board)

    if isinstance(flush_hands, list):
        good_hands += flush_hands

    full_house_hands = find_full_house_hands(board)

    if isinstance(full_house_hands, list):
        good_hands += full_house_hands

    four_of_a_kind_hands = find_four_of_a_kind_hands(board)

    if isinstance(four_of_a_kind_hands, list):
        good_hands += four_of_a_kind_hands

    straight_flush_hands = find_straight_flush_hands(board)

    if isinstance(straight_flush_hands, list):
        good_hands += straight_flush_hands

    royal_flush_hands = find_royal_flush_hands(board)

    if isinstance(royal_flush_hands, list):
        good_hands += royal_flush_hands

    good_hands = [sorted(sublist) for sublist in good_hands]

    for hand in good_hands:

        hand = sorted(hand)

        try:
            index = hero_hand.index(hand)
            hero_nuts_equity += hero_range[index]
        except ValueError:
            error_message = 'Nuts hand is not in the range of hero'

        try:
            index = villain_hand.index(hand)
            villain_nuts_equity += villain_range[index]
        except ValueError:
            error_message = 'Nuts hand is not in the range of villain'

    total_equity = hero_nuts_equity + villain_nuts_equity

    if total_equity > 0:
        return round(hero_nuts_equity / total_equity, 4), round(villain_nuts_equity / total_equity, 4)
    else:
        return 0, 0


##########          以上是一些高级概念函数（05）          ##########


def main():
    # print(test_find_straight_flush_outs())
    # aaa

    board = ['Ks', '9h', '6h', 'Th']
    hand = ['Kc', '9s']

    # start_time = time.time()
    # get_excluded_range(board[:3], '3-bet')
    # end_time = time.time()
    # print(f"耗时：{(end_time - start_time) * 1000:.2f} 毫秒")

    print(get_strong_range(board, hand))

    aaa

    # print(find_straight_hands(board))
    # print(get_max_value_straight_hands(board+hand))

    # print(find_max_one_pair_hands(board))
    # print(get_hand_strength(board, hand))
    # print(find_hero_outs(board, hand))
    # print(find_nuts_hands(board))
    print(get_hand_tag(board, hand))
    bbb

    #
    # start_time = time.time()
    # print(board, hand)
    # print(find_four_of_a_kind_outs(board, hand))
    # end_time = time.time()
    # print(f"耗时：{(end_time - start_time) * 1000:.2f} 毫秒")

    #     for board in generate_community_cards(10):
    #         for hand in generate_hand_cards(10, board):
    #             start_time = time.time()
    #             hero_outs = find_hero_outs(board, hand)
    #             if len(hero_outs) > 0:
    #                 print(board, hand, hero_outs)
    #             end_time = time.time()
    #             print(f"耗时：{(end_time - start_time) * 1000:.2f} 毫秒")

    for board in generate_community_cards(100):
        start_time = time.time()
        nuts_hands = find_nuts_hands(board)
        if len(nuts_hands) > 0:
            print(board, nuts_hands)
        end_time = time.time()
        print(f"耗时：{(end_time - start_time) * 1000:.2f} 毫秒")
