# -*- coding: utf-8 -*-
"""
6人桌位置配置

从左下开始顺时针排列：L1(左下)→L2(左上)→L3(上中)→L4(右上)→L5(右下)→L6(下中)
位置格式: ((x, y, width, height), 'L位置编号')
"""


class SIX_MAX_TABLE:
    # 手机6人桌 - 有效玩家位置：从左下开始顺时针排列
    has_hands = [
        ((35, 543, 15, 15), 'L1'),  # 左下
        ((39, 274, 15, 15), 'L2'),  # 左中
        ((200, 152, 15, 15), 'L3'),  # 左上
        ((356, 275, 15, 15), 'L4'),  # 上中
        ((360, 540, 15, 15), 'L5'),  # 右上
        ((46, 678, 15, 15), 'L6'),  # 右中
    ]

    # 手机6人桌 - 按钮位置：从左下开始顺时针排列
    button_positions = [
        ((51, 499, 25, 25), 'L1'),  # 左下
        ((70, 367, 25, 25), 'L2'),  # 左中
        ((163, 198, 25, 25), 'L3'),  # 左上
        ((385, 367, 25, 25), 'L4'),  # 上中
        ((404, 499, 25, 25), 'L5'),  # 右上
        ((161, 727, 25, 25), 'L6'),  # 右中
    ]

    # 玩家筹码位置
    # 手机6人桌 - 筹码位置：从左下开始顺时针排列
    player_stacks = [
        ((49, 608, 57, 15), 'L1'),  # 左下
        ((51, 342, 58, 16), 'L2'),  # 左中
        ((213, 215, 57, 15), 'L3'),  # 左上
        ((371, 342, 56, 16), 'L4'),  # 上中
        ((372, 607, 60, 17), 'L5'),  # 右上
        ((65, 774, 74, 21), 'L6'),  # 右中
    ]

    # 手机6人桌 - 下注位置：从左下开始顺时针排列
    # 手机6人桌 - 下注位置：从左下开始顺时针排列
    player_bets = [
        ((118, 540, 46, 21), 'L1'),  # 左下
        ((119, 356, 46, 21), 'L2'),  # 左中
        ((248, 256, 46, 21), 'L3'),  # 左上
        ((317, 358, 46, 21), 'L4'),  # 上中
        ((315, 540, 46, 21), 'L5'),  # 右上
        ((147, 671, 48, 21), 'L6'),  # 右中
    ]

    # 获胜玩家位置
    winners = [
        ((25, 420, 15, 25), 'L1'),  # 左下
        ((55, 171, 15, 25), 'L2'),  # 左上
        ((481, 107, 15, 25), 'L3'),  # 上中
        ((786, 170, 15, 25), 'L4'),  # 右上
        ((810, 415, 15, 25), 'L5'),  # 右下
        ((488, 518, 15, 25), 'L6')  # 下中
    ]

    # OCR获胜位置
    ocr_winners = [
        ((36, 390, 116, 45), 'L1'),  # 左下
        ((64, 143, 116, 45), 'L2'),  # 左中
        ((370, 87, 116, 45), 'L3'),  # 左上
        ((678, 144, 116, 45), 'L4'),  # 上中
        ((700, 392, 116, 45), 'L5'),  # 右上
        ((370, 494, 116, 45), 'L6'),  # 右中
    ]

    # 玩家名字位置
    # 手机6人桌 - 玩家名字位置：从左下开始顺时针排列
    player_names = [
        ((36, 591, 80, 15), 'L1'),  # 左下
        ((43, 326, 80, 15), 'L2'),  # 左中
        ((199, 200, 80, 15), 'L3'),  # 左上
        ((356, 325, 80, 15), 'L4'),  # 上中
        ((360, 592, 80, 15), 'L5'),  # 右上
        ((54, 756, 100, 15), 'L6'),  # 右中
    ]

    # 玩家标记位置
    player_marks = [
        ((33, 433, 8, 8), 'L1'),    # 左下
        ((60, 186, 8, 8), 'L2'),    # 左上
        ((364, 125, 8, 8), 'L3'),   # 上中
        ((670, 186, 8, 8), 'L4'),   # 右上
        ((696, 433, 8, 8), 'L5'),   # 右下
        ((364, 537, 8, 8), 'L6')    # 下中
    ]
    #

    # 底池大小位置
    pot_size_position = (206, 378, 70, 18)

    # 窗口标题位置
    window_title_position = (24, 5, 177, 21)

    # Hero行动按钮位置
    hero_action_position = (633, 544, 40, 5)

    # 我回来了按钮位置
    has_i_back_position = (265, 571, 133, 31)

    # Hero保险按钮位置
    hero_insurance_position_1 = (528, 397, 44, 23)
    hero_insurance_position_2 = (528, 365, 44, 23)

    # 公共牌检查点位置
    card_2_checkpoint = (246, 408, 10, 10)
    card_3_checkpoint = (306, 408, 10, 10)
    card_4_checkpoint = (366, 408, 10, 10)

    # 兔子检查点
    card_3_rabbit_checkpoint = (518, 254, 8, 8)
    card_4_rabbit_checkpoint = (590, 254, 8, 8)

    # 其他功能点位
    wait_change_table_checkpoint = (706, 570, 106, 26)
    leave_all_cash_tables_checkpoint = (18, 535, 14, 14)
    no_empty_seat_confirm_button_position = (570, 430, 60, 30)

    # 关闭窗口位置
    close_window_position = (823, 8, 16, 16)

    # 关闭窗口确认位置
    close_window_confirm_position = (281, 403, 130, 40)

    # 发牌按钮位置
    deal_card_button_position = (290, 829, 109, 34)


    # 重新连接按钮位置
    reconnect_button_position = (448, 506, 127, 35)

    # 登录按钮位置
    login_button_in_main_window_position = (1113, 311, 60, 35)

    # 登录弹窗登录按钮位置
    login_button_in_login_popup_position = (564, 413, 60, 35)

    # 忽略今日通知位置
    dismiss_today_notification_position = (64, 852, 110, 27)

    # App 启动检查文字区域位置
    app_startup_check_position = (218, 834, 44, 46)

    ## 收银台按钮位置
    cashier_button_position = (1114, 341, 60, 30)

    # 保持连接按钮位置
    keep_connection_button_position = (486, 506, 60, 30)

    # 无空座位确认按钮位置
    no_empty_seat_confirm_button_position = (570, 430, 60, 30)

    # 网络重试按钮位置
    network_retry_button_position = (448, 474, 127, 35)

    # 账户余额位置
    account_balance_position = (1135, 156, 50, 19)
    account_balance_position_2 = (321, 274, 127, 32) # 余额
    account_balance_position_3 = (512, 275, 127, 32) # 基金
    buy_in_limit_exceeded_confirm_position = (538, 426, 123, 38)

    # 玩家行为标志位置（下注、弃牌、跟注等）
    # 6人桌 - 玩家行为标志位置：从左下开始顺时针排列（L6为Hero位置，不需要检测）
    player_action_labels = [
        ((78, 411, 30, 20), 'L1'),     # 左下
        ((103, 163, 30, 20), 'L2'),    # 左上
        ((410, 103, 30, 20), 'L3'),    # 上中
        ((716, 163, 30, 20), 'L4'),    # 右上
        ((743, 409, 30, 20), 'L5'),    # 右下
    ]
    # 6人桌-游戏级别-$10/$20
    game_level_six_10_20 = (280, 342, 245, 35)
    # 6人桌-游戏级别-$5/$10
    game_level_six_5_10 = (280, 469, 245, 35)
    # 6人桌-游戏级别-$2/$5
    game_level_six_2_5 = (280, 597, 245, 35)
    # 6人桌-游戏级别-$1/$2
    game_level_six_1_2 = (280, 657, 245, 35)
    # 6人桌-游戏级别-$0.50/$1
    game_level_six_05_1 = (280, 657, 245, 35)
    # 6人桌-游戏级别-$0.25/$0.50
    game_level_six_025_05 = (280, 657, 245, 35)
    # 6人桌-游戏级别-$0.10/$0.25
    game_level_six_01_025 = (280, 657, 245, 35)
    # 6人桌-游戏级别-$0.05/$0.10
    game_level_six_005_01 = (280, 657, 245, 35)
    # 6人桌-游戏级别-$0.02/$0.05
    game_level_six_002_005 = (280, 657, 245, 35)
    # 6人桌-游戏级别-$0.01/$0.02
    game_level_six_001_002 = (280, 657, 245, 35)

    # 手机6人桌 - Hero手牌位置：从左下开始顺时针排列
    # 手机6人桌 - Hero手牌位置
    left_hand_ranks = (55, 681, 23, 28)
    left_hand_suits = (55, 705, 18, 18)
    right_hand_ranks = (91, 677, 23, 28)
    right_hand_suits = (90, 703, 18, 18)

    hero_hands = [
        (left_hand_suits, 'left_suit'),  # left_suit
        (left_hand_ranks, 'left_rank'),  # left_rank
        (right_hand_suits, 'right_suit'),  # right_suit
        (right_hand_ranks, 'right_rank'),  # right_rank
    ]

    # 公共牌位置
    community_card_ranks = [
        ((93, 413, 18, 25), 'flop1'),
        ((154, 413, 18, 25), 'flop2'),
        ((214, 413, 18, 25), 'flop3'),
        ((274, 413, 18, 25), 'turn'),
        ((335, 413, 18, 25), 'river'),
    ]
    community_card_suits = [
        ((92, 437, 20, 18), 'flop1'),
        ((153, 437, 20, 18), 'flop2'),
        ((213, 437, 20, 18), 'flop3'),
        ((274, 437, 20, 18), 'turn'),
        ((334, 437, 20, 18), 'river'),
    ]

    mask_close_button = (443, 112, 21, 25)  ## 遮罩关闭按钮
    # 等待盲注
    waiting_blinds = (323, 843, 67, 24)

    #协商-是


    hero_negotiation_position = (397, 791, 33, 22)
    hero_negotiation_confirm_position = (397, 791, 33, 22)
    hero_negotiation_choice_position = (197, 811, 43, 31)

    # Hero保险按钮位置
    hero_insurance_position_0 = (546, 565, 35, 22)  # 位置1 10s

    # Hero raise
    hero_raise_check_button = (200,754,21,22)

    gg_care_close_button = (195,679,89,30)

