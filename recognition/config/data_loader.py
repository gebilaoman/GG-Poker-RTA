# 换桌条件默认值（还没有接入换桌设置时使用）
DEFAULT_TABLE_SWITCH_CONDITIONS = {
    'stack_conditions': [
        {'threshold': 300, 'min_count': 1, 'description': '大于等于300BB'},
        {'threshold': 200, 'min_count': 2, 'description': '大于等于200BB'},
        {'threshold': 150, 'min_count': 3, 'description': '大于等于150BB'}
    ],
    'min_opponent_count': 1,
    'exclude_stack_threshold': 1000,
    'self_stack_threshold': 10000,
    'switch_on_straddle': True,
    'excluded_users': [],
    "max_loss_bb": 50,  # 最大损失BB数
    "max_table_time_minutes": 120,  # 最大游戏时长（分钟）
    "max_games_per_table": 100,  # 最大游戏局数
    "max_games_per_table_without_partner": 20,  # 无同伴最大游戏局数
    "avoid_player_colors": [],
    "partner_usernames": [],  ## 队友玩家
    "partner_player_colors": ['cyan', 'orange', 'blue', 'yellow', 'green', 'purple', 'dark_green', 'gold']
}
