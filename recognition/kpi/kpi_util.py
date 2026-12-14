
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
