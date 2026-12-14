from recognition.util.global_var_manager import get_global_var_manager
from typing import Dict

def get_use_solver_suggestion() -> bool:
    """
    获取gto_setting中useSolverSuggestion的值，如果不存在则返回False。
    """
    global_var_manager = get_global_var_manager()
    gto_setting = global_var_manager.get_value('gto_setting')
    if gto_setting and isinstance(gto_setting, dict):
        return gto_setting.get('useSolverSuggestion', False)
    return False

def is_real_time_compute_all_enabled() -> bool:
    """
    如果"ALL_IN_MEMORY"在solverMode列表中，则返回True，启用实时计算。
    """
    global_var_manager = get_global_var_manager()
    gto_setting = global_var_manager.get_value('gto_setting')
    if gto_setting and isinstance(gto_setting, dict):
        solver_mode = gto_setting.get('solverMode')
        if isinstance(solver_mode, list):
            return "ALL_IN_MEMORY" in solver_mode
    return False

## solverMode : ["ALL_IN_MEMORY","FLOP_JSON"]

def get_solver_mode() -> list:
    """
    获取gto_setting中的solverMode列表，如果不存在则返回空列表。
    """
    global_var_manager = get_global_var_manager()
    gto_setting = global_var_manager.get_value('gto_setting')
    if gto_setting and isinstance(gto_setting, dict):
        return gto_setting.get('solverMode', [])
    return []

#

def get_game_stake_level() -> str:
    """
    获取gto_setting中gameConfig.gameStakeLevel的值，如果不存在则返回"0.01/0.02"。
    """
    global_var_manager = get_global_var_manager()
    gto_setting = global_var_manager.get_value('gto_setting')
    if gto_setting and isinstance(gto_setting, dict):
        game_config = gto_setting.get('gameConfig')
        if game_config and isinstance(game_config, dict):
            return game_config.get('gameStakeLevel', "0.01/0.02")
    return "0.01/0.02"


def get_is_auto_service() -> bool:
    """
    获取gto_setting中gameConfig.isAutoService的值，如果不存在则返回False。
    """
    global_var_manager = get_global_var_manager()
    gto_setting = global_var_manager.get_value('gto_setting')
    if gto_setting and isinstance(gto_setting, dict):
        game_config = gto_setting.get('gameConfig')
        if game_config and isinstance(game_config, dict):
            return game_config.get('isAutoService', False)
    return False

def get_gto_setting() -> dict:
    """
    获取gto_setting的全部内容，如果不存在则返回空字典。
    """
    global_var_manager = get_global_var_manager()
    gto_setting = global_var_manager.get_value('gto_setting')
    if gto_setting and isinstance(gto_setting, dict):
        return gto_setting
    return {}

def get_game_config() -> dict:
    """
    获取gto_setting中gameConfig的值，如果不存在则返回空字典。
    """
    global_var_manager = get_global_var_manager()
    gto_setting = global_var_manager.get_value('gto_setting')
    if gto_setting and isinstance(gto_setting, dict):
        return gto_setting.get('gameConfig', {})
    return {}

def get_work_time_settings() -> dict:
    """
    获取gto_setting中workTimeSettings的值，如果不存在则返回空字典。
    """
    global_var_manager = get_global_var_manager()
    gto_setting = global_var_manager.get_value('gto_setting')
    if gto_setting and isinstance(gto_setting, dict):
        return gto_setting.get('workTimeSettings', {})
    return {}

def get_gg_coordinates() -> dict:
    """
    获取gto_setting中gameConfig.ggCoordinates的值，如果不存在则返回空字典。
    """
    global_var_manager = get_global_var_manager()
    gto_setting = global_var_manager.get_value('gto_setting')
    if gto_setting and isinstance(gto_setting, dict):
        game_config = gto_setting.get('gameConfig', {})
        if isinstance(game_config, dict):
            return game_config.get('ggCoordinates', {})
    return {}

def get_auto_switch_level_enabled() -> bool:
    """
    获取gto_setting中gameConfig.autoSwitchLevelEnabled的值，如果不存在则返回False。
    """
    global_var_manager = get_global_var_manager()
    gto_setting = global_var_manager.get_value('gto_setting')
    if gto_setting and isinstance(gto_setting, dict):
        game_config = gto_setting.get('gameConfig', {})
        if isinstance(game_config, dict):
            return game_config.get('autoSwitchLevelEnabled', False)
    return False

def get_auto_switch_level_rules() -> list:
    """
    获取gto_setting中gameConfig.autoSwitchLevelRules的值，如果不存在则返回空列表。
    规则格式: [{"minBalance": 0, "maxBalance": 400, "stakeLevel": "6max_001_002"}, ...]
    """
    global_var_manager = get_global_var_manager()
    gto_setting = global_var_manager.get_value('gto_setting')
    if gto_setting and isinstance(gto_setting, dict):
        game_config = gto_setting.get('gameConfig', {})
        if isinstance(game_config, dict):
            return game_config.get('autoSwitchLevelRules', [])
    return []