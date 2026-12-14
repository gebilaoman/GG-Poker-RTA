from recognition.kpi.kpi_util import normalize_card
from recognition.kpi.v2.poker_basic import (
    find_max_one_pair_hands,
    find_two_pair_hands,
    find_three_of_a_kind_hands,
    find_straight_hands,
    find_flush_hands,
    find_full_house_hands,
    find_four_of_a_kind_hands,
    find_straight_flush_hands,
    find_royal_flush_hands
)


def get_good_hands(community_cards_list):
    """
    计算所有可能的好牌型组合。

    Args:
        board: 公共牌列表

    Returns:
        dict: 包含各种好牌型组合的字典
    """
    board = [normalize_card(card) for card in community_cards_list]

    good_hands = {
        "max_one_pair_hands": find_max_one_pair_hands(board),
        "two_pair_hands": find_two_pair_hands(board),
        "three_of_a_kind_hands": find_three_of_a_kind_hands(board),
        "straight_hands": find_straight_hands(board),
        "flush_hands": find_flush_hands(board),
        "full_house_hands": find_full_house_hands(board),
        "four_of_a_kind_hands": find_four_of_a_kind_hands(board),
        "royal_flush_hands": find_royal_flush_hands(board)
    }
    
    # 只在公共牌数量不大于4时计算同花顺
    if len(board) <= 4:
        good_hands["straight_flush_hands"] = find_straight_flush_hands(board)
    else:
        good_hands["straight_flush_hands"] = []

    return good_hands
