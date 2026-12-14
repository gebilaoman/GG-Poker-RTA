from collections import Counter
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

# 定义评估手牌的函数
def evaluate_hand(cards):
    """
    评估给定的牌组成的最佳牌型。
    返回一个元组：(hand_rank, high_cards)
    hand_rank 是牌型的等级（数值越大牌型越高）
    high_cards 是用于决胜的高牌列表
    """
    # 统计牌面的数量和花色
    ranks_in_hand = [card[0] for card in cards]
    suits_in_hand = [card[1] for card in cards]
    rank_counts = Counter(ranks_in_hand)
    suit_counts = Counter(suits_in_hand)

    # 将牌面转换为数值，并排序
    rank_nums = sorted([rank_values[r] for r in ranks_in_hand], reverse=True)
    unique_rank_nums = sorted(set(rank_nums), reverse=True)

    # 定义检测顺子的函数
    def is_straight(ranks):
        if len(set(ranks)) < 5:
            return False, None
        ranks_set = set(ranks)
        for i in range(len(ranks) - 4):
            high = ranks[i]
            seq = set(range(high, high - 5, -1))
            if seq <= ranks_set:
                return True, high
        # 特殊情况：A-2-3-4-5
        if set([14, 2, 3, 4, 5]) <= ranks_set:
            return True, 5
        return False, None

    # 检查同花
    flush_suit = None
    for suit, count in suit_counts.items():
        if count >= 5:
            flush_suit = suit
            break

    # 检查同花顺和皇家同花顺
    if flush_suit:
        flush_cards = [card for card in cards if card[1] == flush_suit]
        flush_rank_nums = sorted([rank_values[card[0]] for card in flush_cards], reverse=True)
        is_sf, sf_high = is_straight(flush_rank_nums)
        if is_sf:
            if sf_high == 14:
                return (10, [14])  # 皇家同花顺
            else:
                return (9, [sf_high])  # 同花顺

    # 检查四条
    for rank, count in rank_counts.items():
        if count == 4:
            rank_num = rank_values[rank]
            remaining = [rank_values[r] for r in ranks_in_hand if rank_values[r] != rank_num]
            remaining.sort(reverse=True)
            return (8, [rank_num] + remaining)

    # 检查葫芦
    three_of_kind = None
    pair = None
    for rank, count in rank_counts.most_common():
        if count >= 3 and not three_of_kind:
            three_of_kind = rank_values[rank]
        elif count >= 2 and not pair:
            pair = rank_values[rank]
        if three_of_kind and pair:
            return (7, [three_of_kind, pair])

    # 检查同花
    if flush_suit:
        flush_cards = [card for card in cards if card[1] == flush_suit]
        flush_rank_nums = sorted([rank_values[card[0]] for card in flush_cards], reverse=True)
        return (6, flush_rank_nums[:5])

    # 检查顺子
    is_s, s_high = is_straight(rank_nums)
    if is_s:
        return (5, [s_high])

    # 检查三条
    for rank, count in rank_counts.items():
        if count == 3:
            rank_num = rank_values[rank]
            kickers = [r for r in rank_nums if r != rank_num][:2]
            return (4, [rank_num] + kickers)

    # 检查两对
    pairs = [rank_values[r] for r, c in rank_counts.items() if c == 2]
    if len(pairs) >= 2:
        pairs.sort(reverse=True)
        kickers = [r for r in rank_nums if r not in pairs][:1]
        return (3, pairs[:2] + kickers)

    # 检查一对
    if len(pairs) == 1:
        pair_rank = pairs[0]
        kickers = [r for r in rank_nums if r != pair_rank][:3]
        return (2, [pair_rank] + kickers)

    # 高牌
    return (1, rank_nums[:5])


def calculate_outs(hero_str, community_str):
    """
    计算补牌机会
    
    Args:
        hero_str: Hero手牌字符串，如 'As7h'
        community_str: 公共牌字符串，如 '2c3h4h'
        
    Returns:
        dict: 包含所有可能牌型及其补牌的字典
    """
    # 解析输入的牌
    hero_hand = parse_cards(hero_str)
    community_cards = parse_cards(community_str)

    # 判断当前是翻牌圈还是转牌圈
    if len(community_cards) == 3:
        street = '翻牌圈'
    else:
        street = '转牌圈'

    # 剩余的待发牌数，无论是翻牌圈还是转牌圈，都设为1
    cards_to_come = 1

    # 已知的牌（Hero的手牌 + 公共牌）
    known_cards = set(hero_hand + community_cards)

    # 剩余的牌
    remaining_cards = set(deck) - known_cards

    # 分别存储已知牌的牌面和花色
    known_ranks = [card[0] for card in known_cards]
    known_suits = [card[1] for card in known_cards]
    known_rank_values = [rank_values[rank] for rank in known_ranks]

    # 统计每个花色的数量
    suit_counts = Counter(known_suits)

    # 统计每个牌面的数量
    rank_counts = Counter(known_ranks)

    # 记录各个牌型的补牌
    possible_hands = []

    # 创建一个集合来存储已被高级别牌型使用的补牌
    used_cards = set()

    # 储存Hero手牌的牌面和花色
    hero_ranks = [card[0] for card in hero_hand]
    hero_suits = [card[1] for card in hero_hand]
    hero_rank_values = [rank_values[rank] for rank in hero_ranks]

    # 评估当前手牌的牌型
    current_hand = hero_hand + community_cards
    current_rank, _ = evaluate_hand(current_hand)

    # 定义各个牌型的等级
    hand_rankings = {
        '皇家同花顺（Royal Flush）': 10,
        '同花顺（Straight Flush）': 9,
        '四条（Four of a Kind）': 8,
        '葫芦（Full House）': 7,
        '同花（Flush）': 6,
        '顺子（Straight）': 5,
        '三条（Three of a Kind）': 4,
        '两对（Two Pair）': 3,
        '一对（One Pair）': 2,
        '高牌（High Card）': 1,
    }

    # 计算每个可能的牌型，并记录对应的补牌

    # 1. 皇家同花顺（Royal Flush）
    if current_rank < hand_rankings['皇家同花顺（Royal Flush）'] and cards_to_come >= 1:
        royal_flush_outs = []
        for suit in suits:
            required_cards = {f'{rank}{suit}' for rank in 'TJQKA'}
            have_cards = required_cards & known_cards
            missing_cards = required_cards - known_cards
            # **确保Hero手牌在需要的牌中**
            if len(have_cards) >= 2 and set(hero_hand) & required_cards:
                if len(have_cards) == 4 and len(missing_cards) == 1:
                    needed_card = missing_cards.pop()
                    if needed_card in remaining_cards:
                        royal_flush_outs.append(needed_card)
        if royal_flush_outs:
            possible_hands.append(('皇家同花顺（Royal Flush）', royal_flush_outs))
            used_cards.update(royal_flush_outs)

    # 2. 同花顺（Straight Flush）
    if current_rank <= hand_rankings['同花顺（Straight Flush）'] and cards_to_come >= 1:
        straight_flush_outs = []
        for suit in suits:
            suit_cards = [card for card in known_cards if card[1] == suit]
            suit_rank_values = sorted(set(rank_values[card[0]] for card in suit_cards))
            hero_suit_cards = [card for card in hero_hand if card[1] == suit]
            if not hero_suit_cards:
                continue  # Hero手牌不含该花色，跳过
            possible_sequences = []
            for i in range(2, 11):
                sequence = list(range(i, i + 5))
                possible_sequences.append(sequence)
            # 特殊情况：A2345
            possible_sequences.append([2, 3, 4, 5, 14])
            for seq in possible_sequences:
                have_cards = [rv for rv in seq if rv in suit_rank_values]
                missing_cards = [rv for rv in seq if rv not in suit_rank_values]
                if len(have_cards) >= 3 and any(rv in hero_rank_values for rv in have_cards):
                    if len(have_cards) == 4 and len(missing_cards) == 1:
                        rv = missing_cards[0]
                        rank = value_ranks[rv]
                        card = rank + suit
                        if card in remaining_cards and card not in used_cards:
                            straight_flush_outs.append(card)
        if straight_flush_outs:
            possible_hands.append(('同花顺（Straight Flush）', straight_flush_outs))
            used_cards.update(straight_flush_outs)

    # 3. 四条（Four of a Kind）
    if current_rank < hand_rankings['四条（Four of a Kind）'] and cards_to_come >= 1:
        four_of_a_kind_outs = []
        for rank, count in rank_counts.items():
            if count == 3 and rank in hero_ranks:
                # 需要再一张相同牌面的牌，且Hero手牌包含该牌面
                for suit in suits:
                    card = rank + suit
                    if (card not in known_cards) and (card not in used_cards):
                        four_of_a_kind_outs.append(card)
        if four_of_a_kind_outs:
            possible_hands.append(('四条（Four of a Kind）', four_of_a_kind_outs))
            used_cards.update(four_of_a_kind_outs)

    # 4. 葫芦（Full House）
    if current_rank <= hand_rankings['葫芦（Full House）'] and cards_to_come >= 1:
        full_house_outs = []
        # 检查是否有三条或两对
        three_of_a_kind_ranks = [rank for rank, count in rank_counts.items() if count == 3]
        pair_ranks = [rank for rank, count in rank_counts.items() if count == 2]

        # 由于只有一张待发的牌，如果没有已有的三条或对子，则无法形成葫芦
        if three_of_a_kind_ranks and pair_ranks:
            three_rank = three_of_a_kind_ranks[0]
            pair_rank = pair_ranks[0]  # 葫芦中只会有一个对子

            # 情况1：对子rank比三条rank高时，补对子rank的剩余牌形成更高葫芦
            if pair_rank > three_rank:
                for suit in suits:
                    card = pair_rank + suit
                    if (card not in known_cards) and (card not in used_cards):
                        full_house_outs.append(card)

            # 情况2：寻找比当前三条rank更高且已有两张的rank（补一张形成新三条）
            for rank in rank_counts:
                if rank > three_rank and rank != pair_rank:
                    if rank_counts[rank] == 2:  # 该rank已有两张时
                        for suit in suits:
                            card = rank + suit
                            if (card not in known_cards) and (card not in used_cards):
                                full_house_outs.append(card)

        elif three_of_a_kind_ranks:
            # 已有三条，需要再补一张牌形成一对
            for rank in rank_counts:
                if rank != three_of_a_kind_ranks[0] and rank_counts[rank] == 1:
                    for suit in suits:
                        card = rank + suit
                        if (card not in known_cards) and (card not in used_cards):
                            full_house_outs.append(card)

        elif len(pair_ranks) >= 2:
            # 已有两对，需要再补一张牌形成三条
            for rank in pair_ranks:
                for suit in suits:
                    card = rank + suit
                    if (card not in known_cards) and (card not in used_cards):
                        full_house_outs.append(card)

        if full_house_outs:
            possible_hands.append(('葫芦（Full House）', full_house_outs))
            used_cards.update(full_house_outs)

    # 5. 同花 (Flush)
    if current_rank < hand_rankings['同花（Flush）'] and cards_to_come >= 1:
        flush_outs = []
        for suit in suits:
            suit_cards = [card for card in known_cards if card[1] == suit]
            suit_count = len(suit_cards)
            hero_suit_cards = [card for card in hero_hand if card[1] == suit]
            if suit_count >= 4 and hero_suit_cards:
                # Hero手牌包含该花色，且已有4张该花色的牌
                for card in remaining_cards:
                    if card[1] == suit and card not in used_cards:
                        flush_outs.append(card)
                if flush_outs:
                    possible_hands.append(('同花（Flush）', flush_outs))
                    used_cards.update(flush_outs)
                break  # 已找到可能的同花，不需要继续检查其他花色

    # 6. 顺子 (Straight)
    if current_rank <= hand_rankings['顺子（Straight）'] and cards_to_come >= 1:
        straight_outs = []
        all_ranks = set(known_rank_values)
        possible_sequences = []
        for i in range(2, 11):
            sequence = set(range(i, i + 5))
            possible_sequences.append(sequence)
        # 特殊情况：A2345
        possible_sequences.append({2, 3, 4, 5, 14})

        for seq in possible_sequences:
            have_cards = seq & all_ranks
            missing_cards = seq - all_ranks
            # 检查Hero手牌是否在顺子中
            if len(have_cards) >= 4 and any(rv in hero_rank_values for rv in have_cards):
                if len(have_cards) == 4 and len(missing_cards) == 1:
                    rv = missing_cards.pop()
                    rank = value_ranks[rv]
                    for suit in suits:
                        card = rank + suit
                        if (card not in known_cards) and (card not in used_cards):
                            straight_outs.append(card)
        if straight_outs:
            possible_hands.append(('顺子（Straight）', straight_outs))
            used_cards.update(straight_outs)

    # 7. 三条（Three of a Kind）
    if current_rank < hand_rankings['三条（Three of a Kind）'] and cards_to_come >= 1:
        three_of_a_kind_outs = []
        for rank, count in rank_counts.items():
            if count == 2 and rank in hero_ranks:
                # 需要再一张相同牌面的牌，且Hero手牌包含该牌面
                for suit in suits:
                    card = rank + suit
                    if (card not in known_cards) and (card not in used_cards):
                        three_of_a_kind_outs.append(card)
        if three_of_a_kind_outs:
            possible_hands.append(('三条（Three of a Kind）', three_of_a_kind_outs))
            used_cards.update(three_of_a_kind_outs)

    # 8. 两对（Two Pair）
    if current_rank <= hand_rankings['两对（Two Pair）'] and cards_to_come >= 1:
        two_pair_outs = []

        # 检查Hero手牌是否有对子或单牌
        hero_single_ranks = [rank for rank in hero_ranks if hero_ranks.count(rank) == 1]
        hero_pair_ranks = [rank for rank in hero_ranks if hero_ranks.count(rank) == 2]
        single_ranks = [rank for rank, count in rank_counts.items() if count == 1]
        pairs = [rank for rank, count in rank_counts.items() if count == 2]

        # 找到公共牌中最高的牌面值
        community_rank_values = [rank_values[card[0]] for card in community_cards]
        max_community_rank_value = max(community_rank_values)

        # 比较Hero手牌与公共牌
        higher_hole_cards = []
        for card in hero_hand:
            hero_rank_value = rank_values[card[0]]
            if hero_rank_value > max_community_rank_value:
                higher_hole_cards.append(card[0])

        # 根据higher_hole_cards的数量，决定计算哪些牌面的补牌
        ranks_to_consider = set()
        if len(higher_hole_cards) == 2:
            ranks_to_consider = set(higher_hole_cards)
        elif len(higher_hole_cards) == 1:
            ranks_to_consider = set(higher_hole_cards)

        # 如果Hero手牌无对子，且公共牌中已经有一对或两对
        if len(hero_pair_ranks) == 0 and len(pairs) >= 1:
            # 检查Hero手牌的单牌是否可以形成更大的两对
            for rank in ranks_to_consider:
                for suit in suits:
                    card = rank + suit
                    if (card not in known_cards) and (card not in used_cards):
                        # 如果Hero的单牌与公共牌的对子不同，则可以形成更大的两对
                        if rank not in pairs:
                            two_pair_outs.append(card)

        # 新增条件：Hero手牌有一对且公共牌无对子时，计算公共牌中较小单牌的补牌
        elif len(hero_pair_ranks) == 2 and len(pairs) == 1:
            hero_pair_rank = hero_pair_ranks[0]  # Hero对子的牌面
            hero_pair_value = rank_values[hero_pair_rank]
            # 遍历公共牌中的单牌，仅考虑小于Hero对子的牌面
            for rank in single_ranks:
                if rank_values[rank] < hero_pair_value:
                    for suit in suits:
                        card = rank + suit
                        if (card not in known_cards) and (card not in used_cards):
                            two_pair_outs.append(card)

        # 如果有可能的补牌，添加到可能的牌型中
        if two_pair_outs:
            possible_hands.append(('两对（Two Pair）', two_pair_outs))
            used_cards.update(two_pair_outs)

    # 9. 一对 (One Pair)
    if current_rank < hand_rankings['一对（One Pair）'] and cards_to_come >= 1:
        # 根据要求，比较Hero手牌和公共牌，决定是否计算一对的补牌
        one_pair_outs = []
        # 找到公共牌中最高的牌面值
        community_rank_values = [rank_values[card[0]] for card in community_cards]
        max_community_rank_value = max(community_rank_values)

        # 比较Hero手牌与公共牌
        higher_hole_cards = []
        for card in hero_hand:
            hero_rank_value = rank_values[card[0]]
            if hero_rank_value > max_community_rank_value:
                higher_hole_cards.append(card[0])

        # 根据higher_hole_cards的数量，决定计算哪些牌面的补牌
        ranks_to_consider = set()
        if len(higher_hole_cards) == 2:
            ranks_to_consider = set(higher_hole_cards)
        elif len(higher_hole_cards) == 1:
            ranks_to_consider = set(higher_hole_cards)

        # **仅当Hero手牌中有高于公共牌的牌面时，才计算一对的补牌**
        for rank in ranks_to_consider:
            count = rank_counts[rank]
            if count == 1:
                # 需要再一张相同牌面的牌
                for suit in suits:
                    card = rank + suit
                    if (card not in known_cards) and (card not in used_cards):
                        one_pair_outs.append(card)

        if one_pair_outs:
            possible_hands.append(('一对（One Pair）', one_pair_outs))
            used_cards.update(one_pair_outs)

    # 格式化输出结果
    result = {
        'street': street,
        'possible_hands': []
    }
    
    if not possible_hands:
        result['message'] = '无补牌'
        return result
        
    for hand_name, outs in possible_hands:
        unique_outs = sorted(set(outs))
        result['possible_hands'].append({
            'name': hand_name,
            'outs_count': len(unique_outs),
            'outs': unique_outs
        })
        
    return result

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

# 示例使用
