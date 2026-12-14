import os
import time

from recognition.common.exception import UnitException
from recognition.context.context import context
from recognition.gg.holem.community_cards_util import get_hero_hands, get_button_position, get_active_players, is_hero_action, \
    get_active_player_stacks, get_active_player_bets, is_waiting_blinds, \
    get_window_title, \
    get_all_players_marks, is_table_change_checked, get_ocr_winners, is_raise_button_available
from recognition.gg.holem.community_cards_util import get_pot_size
from recognition.gg.holem.game import GGGame
from recognition.ocr.has_bet_area_util import match_bet_area_img
from recognition.ocr.has_bet_util import match_has_bet_img_white_ratio
from recognition.ocr.match_my_turn_util import check_red_channel
from recognition.ocr.public_card_util import get_community_cards, convert_cards_to_json
from recognition.util.card_util import process_hero_card_data
from recognition.util.file_util import read_json
from recognition.util.global_var_manager import get_global_var_manager
from recognition.util.logger import setup_logger
from recognition.util.position_util import get_player_position_by_L

logger = setup_logger(__name__)  # 使用新的日志配置


def is_valid_standard_card(hero_hands: list) -> bool:
    """
    校验手牌格式是否合法（长度2，合法rank+suit）
    """
    valid_ranks = set('A23456789TJQK')
    valid_suits = set('dhsc')
    if len(hero_hands) != 2:
        return False
    for card in hero_hands:
        if not isinstance(card, str) or len(card) != 2:
            return False
        if card[0].upper() not in valid_ranks or card[1].lower() not in valid_suits:
            return False
    return True

def is_at_least_one_valid_card(hero_hands: list) -> bool:
    """
    校验手牌中是否至少有一张完整有效的手牌
    """
    valid_ranks = set('A23456789TJQK')
    valid_suits = set('dhsc')
    if len(hero_hands) != 2:
        return False
    for card in hero_hands:
        if isinstance(card, str) and len(card) == 2:
            if card[0].upper() in valid_ranks and card[1].lower() in valid_suits:
                return True
    return False

def is_hero_hands_ocr_valid(hero_hands: list) -> bool:
    """
    判断hero手牌OCR识别是否有效
    为什么不处理带e的，因为很多时候牌都带着e

    Args:
        hero_hands: hero手牌列表，例如['As', 'Kd']
        
    Returns:
        bool: True表示OCR识别有效，False表示OCR识别错误
        
    Examples:
        >>> is_hero_hands_ocr_valid(['As', 'Kd'])
        True
        >>> is_hero_hands_ocr_valid(['As', 'wd'])
        False
        >>> is_hero_hands_ocr_valid(['w2', 'Kd'])
        False
    """
    # 检查每张牌是否以'w'开头
    for card in hero_hands:
        if isinstance(card, str) and card.lower().startswith('w'):
            logger.warning(f"检测到OCR识别错误的手牌: {card}")
            return False
    
    return True


# def crop_full_image_serial(full_image_file_path, output_dir, file_binary=None):
#     """
#     切分完整图片为多个区域图片
#     Args:
#         full_image_file_path: 完整图片路径
#         output_dir: 输出目录
#         file_binary: 图片二进制数据
#
#     Returns:
#         dict: 包含各个区域的图片路径列表
#     """
#     print(f"[{get_current_time()}]Start cropping full image: {full_image_file_path}")
#     base_name = os.path.splitext(os.path.basename(full_image_file_path))[0]
#
#     start_time = time.time()
#
#     resolution_ratio = context.ggconf.resolution_ratio
#     base_resources_dir = context.ggconf.base_resources_dir
#     region_path = os.path.join(base_resources_dir, 'region', resolution_ratio, f'{context.ggconf.players}.json')
#     regions_json = read_json(region_path)
#
#     # regions_cards = regions_json['cards']
#     # regions_d = regions_json['d']
#     # regions_hands = regions_json['hands']
#     # regions_players = regions_json['players_chips']
#     # regions_pot = regions_json['pot']
#     # regions_has_hands = regions_json['has_hands']
#     regions_has_bet = regions_json['has_bet']
#     # regions_i_back = regions_json['i_back']
#     # regions_my_turn = regions_json['my_turn']
#     regions_bet_area = regions_json['bet-area']
#     # regions_blind = regions_json['blind']  ## 识别下盲注区域
#     # regions_win = regions_json['win']  ## 识别下盲注区域
#
#     regions = (
#         # regions_cards + regions_d + regions_players + regions_pot +
#         #    regions_hands + regions_has_hands +
#             regions_has_bet +
#             #    regions_i_back +
#             #    regions_my_turn +
#             regions_bet_area
#             # + regions_blind
#             # + regions_win
#     )
#
#     crop_start_time = time.time()
#     target_width = None
#     target_height = None
#     crop_image_regions(full_image_file_path, file_binary, output_dir=output_dir, regions=regions,
#                        target_width=target_width,
#                        target_height=target_height, need_base_name=False, cvt_color_gray=True, half_size=True)
#     crop_end_time = time.time()
#     print(f"\033[32m【耗时】crop_image_time 耗时：{(crop_end_time - crop_start_time) * 1000:.3f} 毫秒\033[0m")
#
#     # 返回各个区域的图片路径列表
#     return {
#         # 'card_files': list(Path(output_dir).glob('card-*.png')),
#         # 'd_files': list(Path(output_dir).glob('d-*.png')),
#         # 'player_files': list(Path(output_dir).glob('player-*-chips.png')),
#         # 'pot_files': list(Path(output_dir).glob('pot.png')),
#         # 'hands_card_files': list(Path(output_dir).glob('hands*.png')),
#         # 'has_hands_files': list(Path(output_dir).glob('has-hands*.png')),
#         'has_bet_files': list(Path(output_dir).glob('has-bet-*.png')),
#         # 'win_files': list(Path(output_dir).glob('win-player*.png')),
#         # 'i_back_files': list(Path(output_dir).glob('i-back*.png')),
#         'bet_area_files': list(Path(output_dir).glob('bet-*.png')),
#         # 'my_turn_files': list(Path(output_dir).glob('my_turn*.png')),
#         # 'blind_files': list(Path(output_dir).glob('blind-*.png')),
#     }


def convert_player_labels_to_status_dict(active_players: list[str]):
    # active_players= ['L1', 'L2', 'L3', 'L4', 'L5', 'L6']
    position_map = {
        'L1': 'player-bottom-left',
        'L2': 'player-top-left',
        'L3': 'player-top-center',
        'L4': 'player-top-right',
        'L5': 'player-bottom-right',
        'L6': 'player-bottom-center',
    }
    status_results = {
        "player-bottom-center": False,
        "player-bottom-left": False,
        "player-bottom-right": False,
        "player-top-center": False,
        "player-top-left": False,
        "player-top-right": False
    }
    for player in active_players:
        status_results[position_map[player]] = True
    return status_results

def ocr_decompose_full_image_serial(game: GGGame, full_image_file_path, file_binary=None):
    start_time = time.time()

    global_var_manager = get_global_var_manager()
    ocr = global_var_manager.get_cn_ocr()  # 中英文ocr
    # cn_ocr_lite_fc = global_var_manager.get_cn_ocr_lite_fc()  #
    cn_ocr_doc_136 = global_var_manager.get_cn_ocr_doc_136()
    cn_ocr_doc_246 = global_var_manager.get_cn_ocr_doc_246()
    # en_ocr = global_var_manager.get_cn_ocr_en()  # 中英文ocr
    # templates_cache = global_var_manager.get_value('player_names_templates')

    base_resources_dir = context.ggconf.base_resources_dir
    resolution_ratio = context.ggconf.resolution_ratio
    base_name = os.path.splitext(os.path.basename(full_image_file_path))[0]
    suits_and_ranks_path = os.path.join(base_resources_dir, 'suits_and_ranks')
    
    # 获取regions配置用于内存裁剪
    region_path = os.path.join(base_resources_dir, 'region', resolution_ratio, f'{context.ggconf.players}.json')
    regions_json = read_json(region_path)
    regions_has_bet = regions_json.get('has_bet', [])
    regions_bet_area = regions_json.get('bet-area', [])

    # 读取完整图像以备后用
    import cv2
    import numpy as np
    if file_binary is None:
        img = cv2.imread(full_image_file_path)
    else:
        nparr = np.frombuffer(memoryview(file_binary), np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_UNCHANGED)

    # 基础数据准备
    need_waiting_blinds = False


    # 根据识别开关决定是否检测盲注等待
    if game.need_ocr_waiting_blinds:  # and (game.switch_table or (not game.game_id or game.game_id == '')):
        ## 监控是否出现盲注等待区域按钮
        logger.info(f"【监控盲注等待】switch_table：{game.switch_table}, game_id：{game.game_id}")
        need_waiting_blinds = is_waiting_blinds(ocr, full_image_file_path)
        if need_waiting_blinds:
            logger.info(f"【检测到盲注等待】需要取消等待")


    window_title = None

    # 根据识别开关决定是否获取窗口标题
    # if game.need_ocr_window_title :  # and (game.switch_table or (not game.game_id or game.game_id == '')):
    #     player_names = get_active_player_names(full_image_file_path, ['L1', 'L2', 'L3', 'L4', 'L5', 'L6'])

    window_title = get_window_title(ocr, full_image_file_path)
    ## window_title去除空格
    # if window_title:
    #     window_title = window_title.replace(' ', '')
    #     ## 白色德扑37-$0.01/$0.02，只保留横杠前面的数字序号
    #     import re
    #     # 提取第一个数字作为桌号
    #     match = re.search(r'\d+', window_title)
    #     if match:
    #         window_title = match.group()
        # 如果没有数字，保持原始标题（已去除空格）


    # 1、 获取按钮位置
    button_position_l = get_button_position(full_image_file_path, suits_and_ranks_path)
    
    # 5、获取英雄的手牌 (提前获取以用于判断新局)
    hero_hands = get_hero_hands(full_image_file_path, suits_and_ranks_path)
    # 验证hero手牌OCR识别是否有效
    hero_hands_ocr_valid = is_hero_hands_ocr_valid(hero_hands)
    hero_hands_one_valid = is_at_least_one_valid_card(hero_hands)
    if not hero_hands_ocr_valid: ## 后面会：将hero_hands格式的牌转换成hand_cards和hands_json格式，会自己处理合法性
        hero_hands_standard_valid = False
        # logger.warning(f"Hero手牌OCR识别无效，以w开头: {hero_hands}")
    else:
        hero_hands_standard_valid = is_valid_standard_card(hero_hands)
        if not hero_hands_standard_valid and hero_hands_one_valid:
            logger.warning(f"Hero手牌部分有效，至少有一张完整手牌: {hero_hands}")

    # 通过手牌是否更换来判断是否新局
    is_new_game_started = game.check_hand_changed(hero_hands)
    if is_new_game_started:
        logger.info(f"【新局检测】检测到手牌变化，判定为新局: {game.complete_hero_hands_cards} -> {hero_hands}")

    # 检查是否需要等待更换牌桌
    need_waiting_change_table = False
    if not button_position_l:  # 如果没有检测到按钮位置
        from recognition.gg.holem.community_cards_util import is_waiting_change_table
        need_waiting_change_table = is_waiting_change_table(ocr, full_image_file_path)
        if need_waiting_change_table:
            logger.info(f"【检测到等待更换牌桌】需要等待更换牌桌")

    # 2、 获取底池
    pot = get_pot_size(cn_ocr_doc_136, full_image_file_path)
    if isinstance(pot, str) and (pot.startswith('$') or pot.startswith(':$')):
        raise UnitException("Pot value is in dollars, expected in BB")
    # 3、 获取有效玩家
    # active_players_l = game.active_players_L
    # if len(active_players_l) == 0 or is_new_game_started:
    active_players_l = get_active_players(full_image_file_path, suits_and_ranks_path)  ## 获取有效玩家

    # 4、获取当前玩家是否在行动
    my_turn = is_hero_action(full_image_file_path, suits_and_ranks_path)
    # if not my_turn:
    #     my_turn = check_red_channel(full_image_file_path, (521, 547, 10, 10))

    # 6、获取有效玩家后手筹码量
    active_player_stacks = get_active_player_stacks(cn_ocr_doc_246, full_image_file_path, active_players_l)

    # 7、获取有效玩家下注筹码量
    active_player_bets = get_active_player_bets(cn_ocr_doc_136, full_image_file_path, active_players_l)  # [None, 7, 10, None]

    # --- 新增逻辑：如果找不到 button，且是新局，尝试通过大小盲反推 ---
    if not button_position_l and is_new_game_started and active_player_bets:
        sb_amount = game.small_blind
        bb_amount = game.big_blind
            
        sb_index = -1
        bb_index = -1
        
        # 在识别到的下注中寻找大小盲
        for i, bet in enumerate(active_player_bets):
            if bet == sb_amount:
                sb_index = i
            elif bet == bb_amount:
                bb_index = i
        
        inferred_btn_index = -1
        player_count = len(active_players_l)
        
        if player_count >= 2:
            if player_count == 2:
                # 2人桌：BTN 是 SB，BB 是另一个
                if sb_index != -1:
                    inferred_btn_index = sb_index
                elif bb_index != -1:
                    inferred_btn_index = (bb_index - 1) % player_count
            else:
                # 3人及以上桌：BTN -> SB -> BB
                if sb_index != -1:
                    inferred_btn_index = (sb_index - 1) % player_count
                elif bb_index != -1:
                    inferred_btn_index = (bb_index - 2) % player_count
        
        if inferred_btn_index != -1:
            button_position_l = active_players_l[inferred_btn_index]
            logger.info(f"【Button反推成功】通过下注识别反推 Button 位置: {button_position_l} (SB_idx:{sb_index}, BB_idx:{bb_index})")

    # 8、获取公共牌
    ## 如果新局开始 ，那么不需要获取，直接返回三个空就行
    has_invalid_cards = False
    is_rabbit_card = False
    community_cards_position_valid = True  # 新增：标记公共牌位置是否正确


    if is_new_game_started:
        flop_cards = []
        turn_card = []
        river_card = []
        community_cards = []
        original_ocr_cards = []
    else:
        flop_cards, turn_card, river_card, has_invalid_cards, original_ocr_cards, is_rabbit_card = get_community_cards(game,
                                                                                                       full_image_file_path,
                                                                                                       base_resources_dir)
        community_cards = flop_cards + turn_card + river_card
        
        # 验证公共牌位置
        from recognition.gg.holem.community_cards_util import (
            verify_flop_card_position,
            verify_turn_card_position,
            verify_river_card_position
        )
        
        # 根据当前牌局阶段验证最新的一张牌
        if not is_rabbit_card:
            if len(river_card) > 0 :  # 河牌圈
                community_cards_position_valid = verify_river_card_position(full_image_file_path)
            elif len(turn_card) > 0:  # 转牌圈
                community_cards_position_valid = verify_turn_card_position(full_image_file_path)
            elif len(flop_cards) > 0:  # 翻牌圈
                community_cards_position_valid = verify_flop_card_position(full_image_file_path)

    ## has_i_back 已由 capture_service 在区域检测层处理，此处不再需要 OCR 识别

    # 9、其他：获取玩家标记颜色
    player_color_marks = {}
    player_names = []

    hand_cards, hands_json = process_hero_card_data(hero_hands)

    # if len(hand_cards) != 0 and is_new_game_started:
    #     player_color_marks = get_all_players_marks(full_image_file_path, active_players_l)
    #     player_names = []##match_active_player_names(full_image_file_path, ['L1', 'L2', 'L3', 'L4', 'L5'], templates_cache)
    #     logger.info(f"【获取牌桌信息】玩家名称：{player_names}, 窗口标题：{window_title}")

    # 10、其他：获取winner
    has_win_results = {}
    win_details = {}
    if pot == 12:
        pass
    if not is_new_game_started:  ## 只要新局没有开始，才需要获取winner
        has_win_l, win_details = get_ocr_winners(ocr,full_image_file_path, active_players_l)
        ## 转换成has_hands_results参考 process_has_hands_data(active_players_l)
        has_win_results = convert_player_labels_to_status_dict(has_win_l)

    # 11、识别是否勾选了更换牌桌
    table_change_checked = is_table_change_checked(full_image_file_path)

    ## 协商和保险已由 capture_service 在区域检测层处理，此处不再需要 OCR 识别

    # 11、TODO 其他：获取下注区域内容，会识别需要下注筹码大小，后面应该可以移除掉了
    bet_area_results = match_bet_area_img(img, regions_bet_area, my_turn)

    # 12、TODO 其他：获取是否在行动，后面应该可以移除掉了
    has_bet_results, has_bet_progress_ratio = match_has_bet_img_white_ratio(img, regions_has_bet, 0.5)  ## 待移除

    ## 做一些符合前端使用的转换
    has_hands_results = convert_player_labels_to_status_dict(active_players_l)

    current_dealer = get_player_position_by_L(button_position_l,6)

    end_time = time.time()
    elapsed_time = end_time - start_time
    print(f'\033[32m总执行解析总耗时: {elapsed_time * 1000:.3f} 毫秒\033[0m')

    if my_turn:
        has_bet_results['player-bottom-center'] = True

    ## 处理hand_json的情况
    if hands_json and 'left' in hands_json and 'right' in hands_json:
        has_hands_results['player-bottom-center'] = (
                hands_json['left'] is not None and
                hands_json['right'] is not None
        )

    return {
        'current_dealer': current_dealer,
        'button_position_L': button_position_l,  # L1
        'community_cards_json': convert_cards_to_json(community_cards),
        'community_cards': community_cards,
        'active_players_L': active_players_l,  ## ['L2', 'L3']
        'active_player_stacks': active_player_stacks,  ## [71, 73, None, 101.5]
        'active_player_bets': active_player_bets,  ## [None, 0.5, 1, None]
        # 'active_players_position_flag': get_relative_positions(game.active_players_L if len(game.active_players_L) else active_players_l, button_position_l),
        'flop_cards': flop_cards,
        'turn_card': turn_card,
        'river_card': river_card,
        'original_ocr_cards': original_ocr_cards,
        'hands_json': hands_json,
        'hand_cards': hand_cards,
        'hero_hands': hero_hands,
        'pot': pot,
        'my_turn': my_turn,
        'need_waiting_blinds': need_waiting_blinds,  ## 是否出现等待盲注按钮
        'player_names': player_names,  ## 玩家姓名
        'window_title': window_title,  ## 窗口标题
        'player_color_marks': player_color_marks,  ## 玩家标记颜色
        'is_table_change_checked': table_change_checked,  ## 是否勾选了更换牌桌
        'need_waiting_change_table': need_waiting_change_table,  ## 是否需要等待更换牌桌
        'community_cards_position_valid': community_cards_position_valid,  ## 新增：公共牌位置是否正确
        'hero_hands_ocr_valid': hero_hands_ocr_valid,  ## 新增：Hero手牌OCR识别是否有效,判断是否w开头
        'hero_hands_standard_valid': hero_hands_standard_valid,  ## 新增：Hero手牌OCR识别是否有效且标准，A-K等完整的手牌
        'hero_hands_one_valid': hero_hands_one_valid,  ## 新增：Hero手牌是否至少有一张完整手牌
        'is_rabbit_card': is_rabbit_card,  ## 新增:is_rabbit_card
        'is_raise_button_available': is_raise_button_available(img),  ## 新增：加注按钮是否可用


        # 'players': players,
        'has_win_results': has_win_results,
        'win_details': win_details,


        # 后面的可以去掉
        'elapsed_time': elapsed_time,
        'base_name': base_name,
        'public_hands_json': {},
        'public_hand_cards': {},
        'has_hands_results': has_hands_results,
        'has_bet_results': has_bet_results,
        'hero_position': 'player-bottom-center',
        'has_bet_progress_ratio': has_bet_progress_ratio,
        'bet_button_results': bet_area_results,
        'has_invalid_cards': has_invalid_cards,
        'is_new_game_started': is_new_game_started,
    }


def get_active_player_bets_from_image(full_image_file_path: str, active_players_l: list[str]) -> list:
    """
    从图片中获取有效玩家的下注筹码量（独立封装函数）

    Args:
        full_image_file_path: 完整图片路径
        active_players_l: 有效玩家列表，例如 ['L1', 'L2', 'L3', 'L4', 'L5', 'L6']

    Returns:
        list: 对应玩家的下注筹码量列表，例如 [0.5, 1, None, None]

    Examples:
        >>> result = get_active_player_bets_from_image('/path/to/image.png', ['L1', 'L6'])
        >>> print(result)
        [0.5, 2]
    """
    global_var_manager = get_global_var_manager()
    ocr = global_var_manager.get_cn_ocr_doc_136()

    # 获取有效玩家下注筹码量
    return get_active_player_bets(ocr, full_image_file_path, active_players_l)
