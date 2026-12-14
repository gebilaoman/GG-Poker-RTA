from typing import List

from recognition.common.enum_common import RoundFlag


def determine_round_flag(community_cards: List[str]) -> str:
    """
    Determine round flag based on game state
    """
    if not community_cards:
        return RoundFlag.PRE_FLOP.value
    elif len(community_cards) == 3:
        return RoundFlag.FLOP.value
    elif len(community_cards) == 4:
        return RoundFlag.TURN.value
    elif len(community_cards) == 5:
        return RoundFlag.RIVER.value
    else:
        return RoundFlag.PRE_FLOP.value


def process_hero_card_data(hero_hands):
    """
    将hero_hands格式的牌转换成hand_cards和hands_json格式
    
    Args:
        hero_hands: 列表，包含两张牌，格式如 ["4d", "4h"]，每张牌必须是2个字符
                   点数必须是 A、2-9、T、J、Q、K
                   花色必须是 d、h、s、c 其中之一
        
    Returns:
        tuple: (hand_cards, hands_json)
            - hand_cards: 列表，大写格式的牌 ["4D", "4H"]
            - hands_json: 字典，包含left和right两张牌的详细信息
            如果输入数据格式错误，返回空列表和空的hands_json
    """
    empty_result = [], {}

    if not hero_hands or len(hero_hands) != 2:
        return empty_result

    # 定义有效的点数和花色
    valid_ranks = set('A23456789TJQK')
    valid_suits = set('dhsc')

    # 检查每张牌是否符合格式要求
    for card in hero_hands:
        # 检查长度必须是2
        if len(card) != 2:
            return empty_result

        # 分离点数和花色
        rank = card[0].upper()
        suit = card[1].lower()

        # 验证点数和花色
        if rank not in valid_ranks or suit not in valid_suits:
            return empty_result

    # 转换成hand_cards格式（大写）
    hand_cards = []
    hands_json = {"left": {}, "right": {}}

    for i, card in enumerate(hero_hands):
        # 分离点数和花色
        rank = card[0].upper()
        suit = card[1].upper()

        # 添加到hand_cards
        hand_cards.append(f"{rank}{suit}")

        # 构建hands_json
        position = "left" if i == 0 else "right"
        hands_json[position] = {
            "rank": rank,
            "suit": suit
        }

    return hand_cards, hands_json
