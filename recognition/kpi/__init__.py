from recognition.kpi.calculate_best import get_best_hands, get_best_handsV2
from recognition.kpi.calculate_outs import get_possible_hands, get_possible_handsV2
from recognition.kpi.calculate_equity import analyze_ranges, parse_card
from recognition.kpi.calculate_good_hands import get_good_hands
from recognition.kpi.kpi_util import normalize_card
from recognition.kpi.v2.poker_basic import get_hand_tag, get_one_pair_rank


def calculate_poker_kpi(current_round_flag, result):
    """
    整合所有扑克相关的KPI计算

    Args:
        result: API响应的result字典，包含公共牌和玩家手牌等信息

    Returns:
        dict: 包含所有扑克相关KPI的字典
    """
    poker_kpi = {}

    # 获取必要的数据
    public_cards = result.get('community_cards', [])
    # next_player_hand_cards = result.get('hand_cards')
    community_cards_json = result.get('community_cards_json')
    next_player_hand_cards_json = result.get('hands_json')
    opponent_range = result.get('opponent_range')  # 对手范围，可选

    hand_cards = []
    for position in ['left', 'right']:
        hand = next_player_hand_cards_json.get(position, {})
        if hand and hand.get('rank') and hand.get('suit'):
            hand_cards.append(f"{hand['rank']}{hand['suit']}")
    next_player_hand_cards = hand_cards

    # 验证hands_json数据完整性
    def is_valid_hands_json():
        if not next_player_hand_cards_json:
            return False
        if not all(key in next_player_hand_cards_json for key in ['left', 'right']):
            return False
        # 如果left或right为None，返回False
        if next_player_hand_cards_json['left'] is None or next_player_hand_cards_json['right'] is None:
            return False
        for hand in ['left', 'right']:
            if not all(key in next_player_hand_cards_json[hand] for key in ['rank', 'suit']):
                return False
        return True

    # 验证community_cards_json数据完整性
    def is_valid_community_cards_json():
        if not community_cards_json:
            return False
        for i in range(len(public_cards)):
            card_key = f'card-{i}'
            # 检查card-i是否存在
            if card_key not in community_cards_json:
                return False
            # 检查card-i是否为None
            if community_cards_json[card_key] is None:
                return False
            # 检查rank和suit是否存在且不为None
            if not all(key in community_cards_json[card_key] for key in ['rank', 'suit']):
                return False
            if community_cards_json[card_key]['rank'] is None or community_cards_json[card_key]['suit'] is None:
                return False
            # 检查rank和suit是否为空字符串
            if not community_cards_json[card_key]['rank'] or not community_cards_json[card_key]['suit']:
                return False
        return True

    # 只在翻牌圈及之后的轮次计算KPI
    if current_round_flag not in ['flop', 'turn', 'river']:
        return poker_kpi

    # 1. 计算最佳手牌组合
    if public_cards and is_valid_community_cards_json():
        # 过滤掉占位符'??'
        valid_public_cards = [card for card in public_cards if card != '??']
        if valid_public_cards:
            best_hand_name, best_hand_combinations = get_best_handsV2(valid_public_cards)
            if best_hand_name:
                # 打印
                print(f"最佳手牌组合：{best_hand_name}，{best_hand_combinations}")
                poker_kpi.update({
                    'best_hand_name': best_hand_name,
                    'best_hand_combinations': best_hand_combinations,
                    'current_round_flag': current_round_flag
                })


    # 2. 计算可能的牌型和补牌
    if (public_cards and next_player_hand_cards and
            is_valid_hands_json() and is_valid_community_cards_json()) and current_round_flag in ['flop', 'turn']:
        # 过滤掉占位符'??'
        valid_public_cards = [card for card in public_cards if card != '??']

        if valid_public_cards:
            possible_hands, total_outs_count = get_possible_handsV2(valid_public_cards, next_player_hand_cards)
            # 打印
            print(f"【{valid_public_cards}】[{next_player_hand_cards}]-->可能的牌型和补牌：{possible_hands}，总共补牌数：{total_outs_count}")
            poker_kpi.update({
                'possible_hands': possible_hands,
                'total_outs_count': total_outs_count
            })

    # 3. 计算手牌对比
    if (public_cards and next_player_hand_cards and
            is_valid_hands_json() and is_valid_community_cards_json()):
        # 转换Hero手牌格式
        hero_hand = [
            parse_card(next_player_hand_cards_json['left']['rank'] + next_player_hand_cards_json['left']['suit']),
            parse_card(next_player_hand_cards_json['right']['rank'] + next_player_hand_cards_json['right']['suit'])]

        # 转换公共牌格式
        valid_public_cards = [parse_card(card) for card in public_cards if card != '??']

        if valid_public_cards:
            # 调用analyze_ranges函数
            hero_rank_name, stage, better_hands, tied_hands, worse_hands = analyze_ranges(
                hero_hand,
                valid_public_cards,
                opponent_range
            )

            # 整理手牌组合数据
            hands_combination = {
                'better': better_hands,
                'tied': tied_hands,
                'worse': worse_hands
            }

            poker_kpi.update({
                'hero_rank_name': hero_rank_name,
                'hands_combination': hands_combination
            })
            
    ## 增加good_hands
    if public_cards and is_valid_community_cards_json():
        # 过滤掉占位符'??'
        valid_public_cards = [card for card in public_cards if card != '??']
        if valid_public_cards:
            good_hands = get_good_hands(valid_public_cards)
            poker_kpi.update({
                'good_hands': good_hands
            })
    ## 增加hand_tag和flop_board_tag
    if public_cards and is_valid_community_cards_json():
        # 过滤掉占位符'??'
        valid_public_cards = [card for card in public_cards if card != '??']
        if valid_public_cards and is_valid_hands_json():
            # 先格式化所有牌
            normalized_public_cards = [normalize_card(card) for card in valid_public_cards]
            hand = [normalize_card(card) for card in next_player_hand_cards]
            
            # 计算完整牌面的hand_tag
            hand_tag = get_hand_tag(normalized_public_cards, hand)
            poker_kpi.update({
                'hand_tag': hand_tag,
                'one_pair_rank': get_one_pair_rank(normalized_public_cards, hand)
            })
            
            # 计算翻牌圈的board_tag（只取前三张公共牌）
            if len(normalized_public_cards) >= 3:
                flop_board = normalized_public_cards[:3]
                flop_hand_tag = get_hand_tag(flop_board, hand)
                # 只保留带_board后缀的列表并排序
                flop_board_tag = [tag for tag in flop_hand_tag if tag.endswith('board')]
                flop_board_tag.sort()
                poker_kpi.update({
                    'flop_board_tag': flop_board_tag
                })

    return poker_kpi
