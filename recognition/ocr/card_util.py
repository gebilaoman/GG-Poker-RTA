from typing import List


def is_valid_card(card: str) -> bool:
    """
    验证牌的有效性

    Args:
        card: 牌面字符串，例如 "AS", "2H" 等

    Returns:
        bool: 是否是有效的牌
    """
    if not card or len(card) != 2:
        return False

    # 使用已有的函数来验证点数和花色
    return is_valid_rank(card) and is_valid_suit(card)


def is_valid_rank(card: str) -> bool:
    """
    验证牌的点数是否有效，忽略花色

    Args:
        card: 牌面字符串，例如 "AS", "2H", "Jeg" 等

    Returns:
        bool: 牌的点数是否有效
    """
    if not card or len(card) < 2:
        return False

    rank = card[0]  # 第一个字符作为点数（简化处理）
    valid_ranks = ['A', '2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K']

    return rank in valid_ranks


def is_valid_suit(card: str) -> bool:
    """
    验证牌的花色是否有效，忽略点数

    Args:
        card: 牌面字符串，例如 "AS", "2H", "Xc" 等

    Returns:
        bool: 牌的花色是否有效
    """
    if not card or len(card) < 1:
        return False

    suit = card[-1]  # 最后一个字符作为花色
    valid_suits = ['H', 'S', 'C', 'D']

    return suit in valid_suits


def check_invalid_suits(cards: List[str]) -> bool:
    """
    检查是否存在点数合法但花色不合法的牌，或者花色合法但牌面不合法的牌

    Args:
        cards: 牌面字符串列表

    Returns:
        bool: 如果存在点数合法但花色不合法的牌，或者花色合法但牌面不合法的牌，返回True
    """
    if not cards:
        return False

    for card in cards:
        # 如果点数合法但整个牌不合法，说明花色有问题
        if is_valid_rank(card) and not is_valid_card(card):
            return True
        # 如果花色合法但整个牌不合法，说明点数有问题
        if is_valid_suit(card) and not is_valid_card(card):
            return True

    return False
