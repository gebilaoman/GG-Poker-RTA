from enum import Enum
import random
from recognition.util.gto_setting_util import get_gg_coordinates

class ButtonType(Enum):
    """按钮类型枚举"""
    FOLD = "fold"                 # 弃牌按钮
    CHECK_CALL = "check_call"     # 过牌/跟注按钮
    # RAISE = "raise"               # 加注按钮
    VMOS_ALL_IN = "vmos_all_in"     # Vmos 移动端 all in
    RAISE_CONFIRM = "raise_confirm"  # 加注确认按钮
    SELECT_BB_1 = "select_bb_1"   # 选择2BB/33% pot
    SELECT_BB_2 = "select_bb_2"   # 选择3BB/50% pot
    SELECT_BB_3 = "select_bb_3"   # 选择4BB/75% pot
    SELECT_BB_4 = "select_bb_4"   # 选择Pot/100% pot
    RAISE_ALLIN = "allin"         # 全下按钮
    RAISE_INPUT_AREA = "raise_input_area"  # 加注输入框区域
    WAIT_AREA = "wait_area"       # 等待区域
    WAIT_AREA_2 = "wait_area_2"       # 等待区域2
    I_BACK = "i_back"             # 我回来了按钮
    I_BACK_LEAVE = "i_back_leave"  # 我回来了弹窗中的"离开牌桌"按钮
    HERO_REJECT_NEGOTIATION = "hero_reject_negotiation"  # hero拒绝协商按钮
    HERO_AGREE_NEGOTIATION = "hero_agree_negotiation"  # hero同意协商按钮
    HERO_NEGOTIATE_ONE_HAND = "hero_negotiate_one_hand"  # Hero协商选择发一次牌按钮
    HERO_NEGOTIATE_TWO_HANDS = "hero_negotiate_two_hands"  # Hero协商选择发两次牌按钮
    HERO_REJECT_INSURANCE = "hero_reject_insurance"  # Hero拒绝购买保险按钮（位置1）
    HERO_REJECT_INSURANCE_2 = "hero_reject_insurance_2"  # Hero拒绝购买保险按钮（位置2）
    SWITCH_TABLE = "switch_table"  # 切换牌桌按钮
    LEAVE_ALL_CASH_TABLES = "leave_all_cash_tables"  # 从所有现金桌离开按钮
    WAIT_BLINDS = "wait_blinds"  # 等待盲注按钮
    HERO_SWITCH_UNIT = "hero_switch_unit"  # hero切换单位按钮
    WAIT_CHANGE_TABLE_CHECKPOINT = "wait_change_table_checkpoint"  # 等待换桌检查点
    
    OPEN_LOGIN = "open_login"     # 打开登录页面的按钮
    SUBMIT_LOGIN = "submit_login" # 提交登录的按钮
    TEXAS_HOLDEM_MENU = "texas_holdem_menu"  # 德州扑克菜单按钮
    JOIN_6MAX_001_002 = "join_6max_001_002"  # 6人桌0.01/0.02的加入按钮
    JOIN_6MAX_002_005 = "join_6max_002_005"  # 6人桌0.02/0.05的加入按钮
    JOIN_6MAX_005_010 = "join_6max_005_010"  # 6人桌0.05/0.10的加入按钮
    JOIN_6MAX_010_025 = "join_6max_010_025"  # 6人桌0.10/0.25的加入按钮
    JOIN_6MAX_025_050 = "join_6max_025_050"  # 6人桌0.25/0.50的加入按钮
    JOIN_6MAX_050_100 = "join_6max_050_100"  # 6人桌0.50/1.00的加入按钮
    JOIN_6MAX_1_2 = "join_6max_1_2"          # 6人桌1/2的加入按钮
    JOIN_6MAX_2_5 = "join_6max_2_5"          # 6人桌2/5的加入按钮
    JOIN_6MAX_5_10 = "join_6max_5_10"        # 6人桌5/10的加入按钮
    JOIN_6MAX_10_20 = "join_6max_10_20"      # 6人桌10/20的加入按钮
    JOIN_DEMO_100_200 = "join_demo_100_200"  # 体验局100-200的加入按钮
    TABLE_COUNT_PLUS = "table_count_plus"    # 选择牌桌数量+1按钮
    TABLE_COUNT_MINUS = "table_count_minus"  # 选择牌桌数量-1按钮
    CONFIRM_JOIN_TABLE = "confirm_join_table"  # 选择加入牌桌确认按钮
    CANCEL_JOIN_TABLE = "cancel_join_table"  # 取消加入牌桌按钮
    APP_TITLE_AREA = "app_title_area"     # 标题区域
    CLOSE_WINDOW_POSITION = "close_window_position"  # 关闭窗口确认按钮
    CLOSE_WINDOW_CONFIRM_POSITION = "close_window_confirm_position" # 关闭窗口确认按钮

    ## 发牌按钮点位
    DEAL_CARDS_POSITION = "deal_cards_position"

    ## 断开连接---重连按钮
    RECONNECT_BUTTON_POSITION = "reconnect_button_position"

    ## 保持连接--重连按钮
    KEEP_CONNECT_BUTTON_POSITION = "keep_connect_button_position"

    ## 今日不再提醒
    DISMISS_TODAY_NOTIFICATION = "dismiss_today_notification"

    ## 暂无空位确认
    NO_EMPTY_SEAT_CONFIRM_BUTTON_POSITION = "no_empty_seat_confirm_button_position"

    ## 网络不稳定--重试按钮
    NETWORK_RETRY_BUTTON_POSITION = "network_retry_button_position"

    ## 买入次数超限确认按钮
    BUY_IN_LIMIT_EXCEEDED_CONFIRM = "buy_in_limit_exceeded_confirm"

    ## Boxing表情相关按钮
    BOXING_SELECT = "boxing_select"    # Boxing表情选择按钮
    SMOKE_SELECT = "smoke_select"      # 烟雾表情选择按钮
    EGG_SELECT = "egg_select"          # 鸡蛋表情选择按钮
    BOXING_TRIGGER = "boxing_trigger"  # Boxing表情触发确认按钮
    LEAVE_TIMEOUT_CONFIRM = "leave_timeout_confirm"  # 离桌超时确定按钮
    TRIGGER_WALLET = "trigger_wallet"  # 触发钱包按钮
    MASK_ANIMATION_CLOSE = "mask_animation_close"  # 遮罩动画关闭按钮
    GG_CARE_CLOSE = "gg_care_close"  # GG Care 弹窗关闭按钮
    
    # VMOS 加入游戏特制坐标点
    VMOS_JOIN_SELECT_LEVEL = "vmos_join_select_level"  # VMOS 选中级别
    VMOS_JOIN_TABLE_BTN = "vmos_join_table_btn"        # VMOS 点击加入牌桌
    VMOS_JOIN_CONFIRM_BTN = "vmos_join_confirm_btn"    # VMOS 确定加入
    VMOS_DEAL_CARD_BTN = "vmos_deal_card_btn"          # VMOS 点击发牌
    # VMOS_DAILY_POPUP_CLOSE = "vmos_daily_popup_close"  # VMOS 每日弹窗关闭按钮
    VMOS_CLARITY = "vmos_clarity"
    VMOS_ULTRA_HD = "vmos_ultra_hd"

class ButtonPosition:
    """按钮位置配置
    所有坐标都是相对坐标（0-1之间的小数），表示在窗口中的相对位置
    x, y: 按钮左上角的相对坐标
    w, h: 按钮的相对宽度和高度
    """
    
    # 基础按钮位置配置
    BUTTON_POSITIONS = {
        ButtonType.FOLD: {
            'x': 0.1769,
            'y': 0.8971,
            'w': 0.0538,
            'h': 0.0429
        },
        ButtonType.CHECK_CALL: {
            'x': 0.4346,
            'y': 0.8960,
            'w': 0.0538,
            'h': 0.0429
        },

        ButtonType.VMOS_ALL_IN: {
            "x": 0.6231,
            "y": 0.7653,
            "w": 0.1923,
            "h": 0.0386
        },
        # ButtonType.RAISE: {
        #     "x": 0.8429,
        #     "y": 0.9057,
        #     "w": 0.0553,
        #     "h": 0.0431
        # },
        ButtonType.RAISE_CONFIRM: {
            'x': 0.8994,
            'y': 0.9081,
            'w': 0.0553,
            'h': 0.0431
        },
        # 加注按钮组
        ButtonType.SELECT_BB_1: {
            'x': 0.6124,
            'y': 0.8317,
            'w': 0.0424,
            'h': 0.0341
        },
        ButtonType.SELECT_BB_2: {
            'x': 0.6624,
            'y': 0.8317,
            'w': 0.0424,
            'h': 0.0341
        },
        ButtonType.SELECT_BB_3: {
            "x": 0.7135,
            'y': 0.8317,
            'w': 0.0424,
            'h': 0.0341
        },
        ButtonType.SELECT_BB_4: {
            "x": 0.7624,
            'y': 0.8317,
            'w': 0.0424,
            'h': 0.0341
        },
        ButtonType.RAISE_INPUT_AREA: {
            'x': 0.8141, 
            'y': 0.8293, 
            'w': 0.0682, 
            'h': 0.0455 
        },
        ButtonType.RAISE_ALLIN: {
            'x': 0.7700,
            'y': 0.9065,
            'w': 0.0553,
            'h': 0.0431
        },
        ButtonType.WAIT_AREA: {
            'x': 0.9500,
            'y': 0.7943,
            'w': 0.0424,
            'h': 0.0333
        },
        ButtonType.WAIT_AREA_2: {
            'x': 0.0082,
            'y': 0.1431,
            'w': 0.0424,
            'h': 0.0333
        },
        ButtonType.I_BACK: {
            "x": 0.5462,
            "y": 0.612,
            "w": 0.175,
            "h": 0.0332
        },
        ButtonType.I_BACK_LEAVE: {
            "x": 0.2038,
            "y": 0.6109,
            "w": 0.175,
            "h": 0.0332
        },
        ButtonType.HERO_REJECT_NEGOTIATION: {
            "x": 0.8247,
            "y": 0.8650,
            "w": 0.1247,
            "h": 0.0504
        },
        ButtonType.HERO_AGREE_NEGOTIATION: {
            "x": 0.7635,
            "y": 0.8478,
            "w": 0.0635,
            "h": 0.0236
        },
        ButtonType.HERO_NEGOTIATE_ONE_HAND: {
            "x": 0.1077,
            "y": 0.8703,
            "w": 0.0827,
            "h": 0.0332
        },
        ButtonType.HERO_NEGOTIATE_TWO_HANDS: {
            "x": 0.3788,
            "y": 0.8692,
            "w": 0.0827,
            "h": 0.0332
        },
        ButtonType.HERO_REJECT_INSURANCE: {
            "x": 0.8365,
            "y": 0.6977,
            "w": 0.0077,
            "h": 0.0054
        },
        ButtonType.HERO_REJECT_INSURANCE_2:{
            'x': 0.9659,
            'y': 0.5984,
            'w': 0.0224,
            'h': 0.0276
        },
        ButtonType.SWITCH_TABLE: {
            'x': 0.0388,
            'y': 0.8033,
            'w': 0.0624,
            'h': 0.0260
        },
        ButtonType.LEAVE_ALL_CASH_TABLES: {
            'x': 0.0412, 
            'y': 0.8699, 
            'w': 0.1176, 
            'h': 0.0228 
        },
        ButtonType.WAIT_BLINDS: {
            'x': 0.6129, 
            'y': 0.8911, 
            'w': 0.1306, 
            'h': 0.0488 
        },
        ButtonType.HERO_SWITCH_UNIT: {
            'x': 0.4588, 
            'y': 0.9122, 
            'w': 0.0812, 
            'h': 0.0244 
        },
        ButtonType.WAIT_CHANGE_TABLE_CHECKPOINT: {
            'x': 0.835,
            'y': 0.935,
            'w': 0.125,
            'h': 0.035
        },
        ButtonType.OPEN_LOGIN: {
            'x': 0.9125, 
            'y': 0.4108, 
            'w': 0.0783, 
            'h': 0.0649 
        },
        ButtonType.SUBMIT_LOGIN: {
            'x': 0.3700, 
            'y': 0.5554, 
            'w': 0.2550, 
            'h': 0.0527 
        },
        ButtonType.TEXAS_HOLDEM_MENU: {
            'x': 0.3092,
            'y': 0.1541,
            'w': 0.0517,
            'h': 0.0392
        },
        ButtonType.JOIN_6MAX_001_002: {
            'x': 0.6033,
            'y': 0.8931,
            'w': 0.0442,
            'h': 0.0306
        },
        ButtonType.JOIN_6MAX_002_005: {
        'x': 0.5775,
        'y': 0.8736,
        'w': 0.1000,
        'h': 0.0542
        },
        ButtonType.JOIN_DEMO_100_200: {
            'x': 0.5808, 
            'y': 0.8770, 
            'w': 0.1000, 
            'h': 0.0554 
        },
        ButtonType.TABLE_COUNT_PLUS: {
            'x': 0.5258, 
            'y': 0.4838, 
            'w': 0.0267, 
            'h': 0.0324 
        },
        ButtonType.TABLE_COUNT_MINUS: {
            'x': 0.4442, 
            'y': 0.4824, 
            'w': 0.0267, 
            'h': 0.0324 
        },
        ButtonType.CONFIRM_JOIN_TABLE: {
            'x': 0.4200,
            'y': 0.6703,
            'w': 0.0417,
            'h': 0.0284
        },
        ButtonType.CANCEL_JOIN_TABLE: {
            'x': 0.5058, 
            'y': 0.6527, 
            'w': 0.1025, 
            'h': 0.0500 
        },
        ButtonType.APP_TITLE_AREA: {
            'x': 0.0341, 
            'y': 0.0049, 
            'w': 0.6035, 
            'h': 0.0423 
        },
        ButtonType.CLOSE_WINDOW_POSITION: {
            'x': 0.9694,
            'y': 0.0130,
            'w': 0.0188,
            'h': 0.0244
        },
        ButtonType.CLOSE_WINDOW_CONFIRM_POSITION: {
            'x': 0.3318,
            'y': 0.6553,
            'w': 0.1541,
            'h': 0.0618
        },
        ButtonType.DEAL_CARDS_POSITION: {
            'x': 0.8365,
            'y': 0.9138,
            'w': 0.1412,
            'h': 0.0472
        },
        ButtonType.RECONNECT_BUTTON_POSITION: {
            'x': 0.3658, 
            'y': 0.6824, 
            'w': 0.1208, 
            'h': 0.0473 
        },
        ButtonType.KEEP_CONNECT_BUTTON_POSITION: {
            'x': 0.3658,
            'y': 0.6824,
            'w': 0.1208,
            'h': 0.0473
        },
        ButtonType.DISMISS_TODAY_NOTIFICATION: {
            "x": 0.7942,
            "y": 0.9153,
            "w": 0.0615,
            "h": 0.0279
        },
        ButtonType.NO_EMPTY_SEAT_CONFIRM_BUTTON_POSITION: { # 暂无位置确认按钮
            'x': 0.4508,
            'y': 0.5797,
            'w': 0.0992,
            'h': 0.0419
        },
        ButtonType.NETWORK_RETRY_BUTTON_POSITION: {
            'x': 0.3658, 
            'y': 0.6459, 
            'w': 0.1200, 
            'h': 0.0473 
        },
        ButtonType.BUY_IN_LIMIT_EXCEEDED_CONFIRM: {
            'x': 0.4483,
            'y': 0.5757,
            'w': 0.1025,
            'h': 0.0514
        },
        # Boxing表情相关按钮
        ButtonType.BOXING_SELECT: {
            "x": 0.3442,
            "y": 0.7546,
            "w": 0.0404,
            "h": 0.0279
        },
        ButtonType.SMOKE_SELECT: {
            'x': 0.4346, 
            'y': 0.7642, 
            'w': 0.0712, 
            'h': 0.0139 
        },
        ButtonType.EGG_SELECT: {
            'x': 0.5481, 
            'y': 0.7578, 
            'w': 0.0231, 
            'h': 0.0268 
        },
        ButtonType.BOXING_TRIGGER: {
            'x': 0.3981, 
            'y': 0.5927, 
            'w': 0.1288, 
            'h': 0.0579 
        },
        # 离桌超时确定按钮 - 绝对坐标 (399, 371, 55, 21) 转换为相对坐标
        ButtonType.LEAVE_TIMEOUT_CONFIRM: {
            'x': 0.4694,  # 399 / 850
            'y': 0.6033,  # 371 / 615
            'w': 0.0647,  # 55 / 850
            'h': 0.0341   # 21 / 615
        },
        ButtonType.TRIGGER_WALLET: {
            'x': 0.9150,
            'y': 0.2486,
            'w': 0.0767,
            'h': 0.0784
        },
        ButtonType.MASK_ANIMATION_CLOSE: {
            "x": 0.875,
            "y": 0.12,
            "w": 0.0154,
            "h": 0.0257
        },
        ButtonType.VMOS_JOIN_SELECT_LEVEL: {
            "x": 0.2385,
            "y": 0.6795,
            "w": 0.3404,
            "h": 0.0472
        },
        ButtonType.VMOS_JOIN_TABLE_BTN: {
            "x": 0.5692,
            "y": 0.5573,
            "w": 0.1846,
            "h": 0.0364
        },
        ButtonType.VMOS_JOIN_CONFIRM_BTN: {
            "x": 0.5731,
            "y": 0.8917,
            "w": 0.1712,
            "h": -0.0247
        },
        ButtonType.VMOS_DEAL_CARD_BTN: {
            "x": 0.5577,
            "y": 0.8885,
            "w": 0.2096,
            "h": 0.0364
        },
        ButtonType.GG_CARE_CLOSE: {
            "x": 0.3750,
            "y": 0.7288,
            "w": 0.1712,
            "h": 0.0322
        },
        ButtonType.VMOS_CLARITY: {
            "x": 0.6,
            "y": 0.0118,
            "w": 0.0865,
            "h": 0.0193
        },
        ButtonType.VMOS_ULTRA_HD: {
            "x": 0.5827,
            "y": 0.0493,
            "w": 0.0962,
            "h": 0.0236
        }
    }

    @staticmethod
    def get_button_position(button_type: ButtonType):
        """获取按钮位置信息

        优先从 gto_settings 的 ggCoordinates 获取，回退到本地默认值。

        Args:
            button_type: ButtonType枚举值，表示按钮类型

        Returns:
            dict: 包含按钮位置信息的字典，格式为：
                {
                    "x": float,  # 按钮左上角的相对X坐标（0-1）
                    "y": float,  # 按钮左上角的相对Y坐标（0-1）
                    "w": float,  # 按钮的相对宽度（0-1）
                    "h": float   # 按钮的相对高度（0-1）
                }
        """
        try:
            gg_coordinates = get_gg_coordinates()
            if gg_coordinates and button_type.value in gg_coordinates:
                remote_pos = gg_coordinates[button_type.value]
                if isinstance(remote_pos, dict):
                    return remote_pos
        except Exception:
            pass

        return ButtonPosition.BUTTON_POSITIONS.get(button_type)

    @staticmethod
    def get_button_center(button_type: ButtonType, window_width: int, window_height: int, random_offset: bool = True, edge_padding: float = 0.1):
        """获取按钮在窗口中的点击坐标
        
        Args:
            button_type: ButtonType枚举值，表示按钮类型
            window_width: 窗口宽度（像素）
            window_height: 窗口高度（像素）
            random_offset: 是否在按钮区域内随机生成点击位置，默认为True
            edge_padding: 边缘保护区域的比例，范围为0-0.5，默认为0.1（即按钮的10%边缘区域不会被点击）
            
        Returns:
            tuple: (x, y) 按钮点击位置的绝对坐标
        """
        pos = ButtonPosition.get_button_position(button_type)
        if not pos :
            return None
        # 注释：可以通过参数控制是否启用随机偏移
        random_offset = False  # 如果需要强制禁用随机偏移，取消这行注释
        if random_offset:
            # 限制edge_padding在有效范围内
            edge_padding = max(0.0, min(0.5, edge_padding))
            
            # 在按钮内部区域随机生成一个点，避开边缘
            # 计算内部安全区域
            safe_x = pos["x"] + pos["w"] * edge_padding
            safe_y = pos["y"] + pos["h"] * edge_padding
            safe_w = pos["w"] * (1 - 2 * edge_padding)
            safe_h = pos["h"] * (1 - 2 * edge_padding)
            
            # 在安全区域内随机生成点击位置
            x = int((safe_x + random.random() * safe_w) * window_width)
            y = int((safe_y + random.random() * safe_h) * window_height)
            return (x, y)
        else:
            # 计算按钮中心点的绝对坐标
            center_x = int((pos["x"] + pos["w"] / 2) * window_width)
            center_y = int((pos["y"] + pos["h"] / 2) * window_height)
            return (center_x, center_y)

    @staticmethod
    def get_button_rect(button_type: ButtonType, window_width: int, window_height: int):
        """获取按钮在窗口中的矩形区域绝对坐标
        
        Args:
            button_type: ButtonType枚举值，表示按钮类型
            window_width: 窗口宽度（像素）
            window_height: 窗口高度（像素）
            
        Returns:
            tuple: (x, y, width, height) 按钮矩形区域的绝对坐标和尺寸
        """
        pos = ButtonPosition.get_button_position(button_type)
        if not pos:
            return None
            
        # 计算按钮矩形区域的绝对坐标和尺寸
        x = int(pos["x"] * window_width)
        y = int(pos["y"] * window_height)
        width = int(pos["w"] * window_width)
        height = int(pos["h"] * window_height)
        
        return (x, y, width, height)
