from typing import Dict, List, Optional, Any

def is_empty_position(player: Dict, is_new_game: bool = False) -> bool:
    """
    Check if a player position is empty (R position)
    
    Args:
        player (Dict): Player data dictionary
        is_new_game (bool): Whether this is a new game
        
    Returns:
        bool: True if position is empty, False otherwise
    """
    ## is_dealer = true 时，return false
    if player.get('is_dealer', False):
        return False

    if is_new_game:
        # For new games, positions without hands are considered empty
        return not player.get('has_hands', False)
    
    # For ongoing games, use the original logic
    return (
        # not bool(player.get('name')) and
        not player.get('has_hands', False) and
        (not player.get('chips') or player.get('chips') == '0') and
        not player.get('has_bet', False)
    )

def mark_empty_positions(players: List[Dict], is_new_game: bool = False) -> List[Dict]:
    """
    Mark empty positions in players list
    
    Args:
        players (List[Dict]): List of player data
        is_new_game (bool): Whether this is a new game
        
    Returns:
        List[Dict]: Updated players list with is_r flag
    """
    for player in players:
        player['is_r'] = is_empty_position(player, is_new_game)
    return players

def get_active_player_count(players: List[Dict]) -> int:
    """
    Get count of active (non-empty) player positions
    
    Args:
        players (List[Dict]): List of player data
        
    Returns:
        int: Count of active players
    """
    return sum(1 for player in players if not player.get('is_r', False))

def get_next_active_position(players: List[Dict], current_index: int) -> Optional[int]:
    """
    Get next non-empty player position index
    
    Args:
        players (List[Dict]): List of player data
        current_index (int): Current position index
        
    Returns:
        Optional[int]: Next active position index or None if not found
    """
    sorted_players = sorted(players, key=lambda x: x['player_index'])
    for i in range(current_index + 1, len(sorted_players)):
        if not sorted_players[i].get('is_r', False):
            return i
    return None

def get_pre_active_position(players: List[Dict], current_index: int, require_total_bet: bool = False) -> Optional[int]:
    """
    获取前一个活跃玩家的位置索引
    
    Args:
        players (List[Dict]): 玩家列表数据
        current_index (int): 当前位置索引
        require_total_bet (bool, optional): 是否要求玩家必须有下注总额(total_bet不为None且大于0)，默认为False
        
    Returns:
        Optional[int]: 前一个活跃玩家的位置索引，如果没找到则返回 None
        
    Example:
        如果玩家位置是 [0(空), 1(活跃), 2(空), 3(空), 4(空), 5(活跃)]
        get_pre_active_position(players, 0) 返回 5
        get_pre_active_position(players, 3) 返回 1
    """
    # 过滤掉 player_index 为 None 的数据
    valid_players = [p for p in players if p.get('player_index') is not None]
    sorted_players = sorted(valid_players, key=lambda x: x['player_index'])
    
    # 首先检查当前位置到开始位置
    for i in range(current_index - 1, -1, -1):
        if (not sorted_players[i].get('is_r', False) and 
            sorted_players[i].get('has_hands', False) and
            (not require_total_bet or (sorted_players[i].get('total_bet') is not None and sorted_players[i].get('total_bet', 0) > 0))):
            return i
            
    # 如果没找到，则从最后一个位置向后检查
    for i in range(len(sorted_players) - 1, current_index, -1):
        if (not sorted_players[i].get('is_r', False) and 
            sorted_players[i].get('has_hands', False) and
            (not require_total_bet or (sorted_players[i].get('total_bet') is not None and sorted_players[i].get('total_bet', 0) > 0))):
            return i
            
    return None

def find_player_by_attribute(players: List[Dict], key: str, value: Any) -> Dict:
    """
    Find a player in the players list by matching a specific attribute.
    
    Args:
        players: List of player dictionaries
        key: The attribute key to match
        value: The value to match
        
    Returns:
        Dict: Matching player or None if not found
        
    Example:
        player = find_player_by_attribute(players, 'player_index', 2)
        player = find_player_by_attribute(players, 'position', 'player-bottom-center')
    """
    return next((player for player in players if player.get(key) == value), None)

def find_player_by_index(players: List[Dict], index: int) -> Dict:
    """
    Find a player in the players list by their player_index.
    
    Args:
        players: List of player dictionaries
        index: The player_index to find
        
    Returns:
        Dict: Matching player or None if not found
    """
    return find_player_by_attribute(players, 'player_index', index)
