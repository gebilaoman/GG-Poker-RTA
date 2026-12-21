import json
import os
import time
from datetime import datetime

from recognition.common.exception import CommunityCardsException, UnitException, \
    WaitingChangeTableException
from recognition.context.context import context
from recognition.db.services.poker_flow_service import PokerFlowService
from recognition.error.error_response_util import build_normal_error_response
from recognition.gg.holem.base_gg_process_util import save_file, auto_fix_result_json, build_flow_game_result
from recognition.gg.holem.community_cards_util import get_active_player_stacks
from recognition.gg.holem.console_handler import console_handler_instance as console_handler
from recognition.gg.holem.game import GGGame
from recognition.gg.holem.gg_ocr_util import ocr_decompose_full_image_serial
from recognition.gg.holem.gg_result_util import build_gg_result
from recognition.gg.holem.response_util import ResponseUtil
from recognition.util.global_var_manager import get_global_var_manager
from recognition.util.logger import setup_logger

logger = setup_logger(__name__)

# 伙伴玩家颜色列表（与config/data_loader.py中的DEFAULT_TABLE_SWITCH_CONDITIONS保持一致）
PARTNER_PLAYER_COLORS = ['cyan', 'orange', 'blue', 'yellow', 'green', 'purple', 'dark_green']

# 位置L到索引的映射
POSITION_L_TO_INDEX = {'L1': 0, 'L2': 1, 'L3': 2, 'L4': 3, 'L5': 4}
INDEX_TO_POSITION_L = {0: 'L1', 1: 'L2', 2: 'L3', 3: 'L4', 4: 'L5'}

#
# def _assign_partner_color_by_username(result_json: dict, player_names: list, player_color_marks: dict):
#     """
#     检查玩家名称是否为队友名字，如果是且没有伙伴颜色标记，则赋值gold颜色
#
#     Args:
#         result_json: OCR结果字典，会被修改
#         player_names: 玩家名称列表 [\"name1\", \"name2\", ...]，索引0对应L1，索引1对应L2...
#         player_color_marks: 玩家标记字典 {L1: \"purple\", L2: \"cyan\", ...}，会被修改
#     """
#     from util.global_var_manager import get_global_var_manager
#     from config.data_loader import DEFAULT_TABLE_SWITCH_CONDITIONS
#
#     # 获取队友名字配置
#     table_switch_conditions = get_global_var_manager().get_value("table_switch_conditions")
#     if not table_switch_conditions:
#         table_switch_conditions = DEFAULT_TABLE_SWITCH_CONDITIONS
#
#     partner_usernames = table_switch_conditions.get('partner_usernames', [])
#     if not partner_usernames:
#         return
#
#     # 获取伙伴颜色列表
#     partner_colors = table_switch_conditions.get('partner_player_colors', DEFAULT_TABLE_SWITCH_CONDITIONS.get("partner_player_colors"))
#
#     # 遍历玩家名称，检查是否为队友
#     for index, player_name in enumerate(player_names):
#         # 只检查L1-L5
#         if index not in INDEX_TO_POSITION_L:
#             continue
#
#         position_l = INDEX_TO_POSITION_L[index]
#
#         # 检查玩家名称是否有效
#         if not _is_valid_player_name(player_name):
#             continue
#
#         # 检查是否为队友名字
#         if player_name not in partner_usernames:
#             continue
#
#         # 获取当前位置的颜色标记
#         current_color = player_color_marks.get(position_l)
#
#         # 如果已经有伙伴颜色标记，跳过
#         if current_color in partner_colors:
#             logger.info(f"玩家 {player_name} 在位置 {position_l} 已有伙伴颜色 {current_color}，跳过赋值")
#             continue
#
#         # 赋值gold颜色
#         player_color_marks[position_l] = 'gold'
#         logger.info(f"玩家 {player_name} 在位置 {position_l} 是队友，赋值gold颜色")
#
#     # 更新result_json中的player_color_marks
#     result_json['player_color_marks'] = player_color_marks


def _is_valid_player_name(name) -> bool:
    """检查玩家名称是否有效"""
    return name is not None and name != '' and name != 'None'

#
# def validate_player_names_and_marks(game, player_names: list, player_color_marks: dict):
#     """
#     验证player_names和player_color_marks是否匹配（双向检查伙伴玩家）
#
#     规则：
#     1. 如果某个位置有伙伴玩家颜色标记(PARTNER_PLAYER_COLORS)，则该位置应该有有效的玩家名称
#     2. 如果某个位置有有效的玩家名称，则该位置应该有伙伴玩家颜色标记
#     - 如果不匹配，发送飞书通知
#
#     Args:
#         game: 游戏对象
#         player_names: 玩家名称列表 ["name1", "name2", ...]，索引0对应L1，索引1对应L2...
#         player_color_marks: 玩家标记字典 {L1: "purple", L2: "cyan", ...}
#     """
#     if not player_color_marks and not player_names:
#         return
#
#     mismatches = []
#
#     # 方向1: 检查player_color_marks中有伙伴颜色但player_names中没有有效名称的情况
#     for position_l, color in player_color_marks.items():
#         # 只检查伙伴玩家颜色
#         if color not in PARTNER_PLAYER_COLORS:
#             continue
#
#         # 跳过L6（hero位置）
#         if position_l == 'L6':
#             continue
#
#         # 获取对应的玩家名称索引
#         if position_l not in POSITION_L_TO_INDEX:
#             continue
#
#         index = POSITION_L_TO_INDEX[position_l]
#
#         # 检查player_names是否有足够的元素
#         if index >= len(player_names):
#             mismatches.append({
#                 'position': position_l,
#                 'color': color,
#                 'name': None,
#                 'reason': '有伙伴标记但名称列表索引超出范围'
#             })
#             continue
#
#         player_name = player_names[index]
#
#         # 检查玩家名称是否有效
#         if not _is_valid_player_name(player_name):
#             mismatches.append({
#                 'position': position_l,
#                 'color': color,
#                 'name': player_name,
#                 'reason': '有伙伴标记但缺少有效名称'
#             })
#
#     # 方向2: 检查player_names中有有效名称但player_color_marks中没有伙伴颜色的情况
#     for index, player_name in enumerate(player_names):
#         # 只检查L1-L5
#         if index not in INDEX_TO_POSITION_L:
#             continue
#
#         position_l = INDEX_TO_POSITION_L[index]
#
#         # 检查玩家名称是否有效
#         if not _is_valid_player_name(player_name):
#             continue
#
#         # 获取对应位置的颜色标记
#         color = player_color_marks.get(position_l)
#
#         # 检查是否有伙伴颜色标记
#         if color not in PARTNER_PLAYER_COLORS:
#             mismatches.append({
#                 'position': position_l,
#                 'color': color,
#                 'name': player_name,
#                 'reason': '有有效名称但缺少伙伴标记'
#             })
#
#     # 如果有不匹配的情况，发送飞书通知
#     if mismatches:
#         _send_player_mismatch_notification(game, player_names, player_color_marks, mismatches)



def _check_chip_deviation(game: GGGame, result_json: dict, file_path: str = None) -> tuple:
    """
    检查筹码偏差 - 筹码只能减少不能增加
    
    Args:
        game: GGGame实例
        result_json: OCR结果字典，包含active_players_L和active_player_stacks
        file_path: 图片路径，用于备用模型重新识别
        
    Returns:
        tuple: (is_invalid, invalid_reason)
    """

    is_new_game_started = result_json.get('is_new_game_started', False)
    new_active_players_l = result_json.get('active_players_L', [])
    new_stacks = result_json.get('active_player_stacks', [])

    if is_new_game_started:
        return (False, None)

    # 新局检测：参考 is_new_game 的逻辑，但使用 result_json 中的原始数据
    # 因为此函数在 update_game_ocr_result 之前调用，game 数据尚未更新
    if not game.game_id or game.game_id == '':
        # game_id 为空说明是第一局，跳过筹码偏差检查
        logger.debug("筹码偏差检查跳过: game_id 为空（首局）")
        return (False, None)

    # 通过手牌变化判断新局
    new_hand_cards = result_json.get('hand_cards', [])
    if new_hand_cards and len(new_hand_cards) == 2:
        if game.check_hand_changed(new_hand_cards):
            logger.debug(f"筹码偏差检查跳过: 检测到手牌变化（新局），{game.complete_hero_hands_cards} -> {new_hand_cards}")
            return (False, None)

    # 通过按钮位置变化判断新局（需要当前图片有完整手牌）
    new_button_position_L = result_json.get('button_position_L')
    new_hands_json = result_json.get('hands_json')
    has_complete_hands = (
        new_hands_json
        and new_hands_json.get('left') and new_hands_json.get('right')
        and new_hands_json['left'].get('rank') is not None
        and new_hands_json['right'].get('rank') is not None
        and new_hands_json['left'].get('suit') is not None
        and new_hands_json['right'].get('suit') is not None
    )
    if new_button_position_L and has_complete_hands:
        if game.is_button_changed(new_button_position_L):
            logger.debug(f"筹码偏差检查跳过: 检测到按钮位置变化（新局），{game.button_position_L} -> {new_button_position_L}")
            return (False, None)
    
    if not new_active_players_l or not new_stacks:
        return (False, None)
    
    if not game.active_players_L or not game.state.active_player_stacks:
        return (False, None)
    
    old_active_players_l = game.active_players_L
    old_stacks = game.state.active_player_stacks
    
    abnormal_positions = []
    for i, position_l in enumerate(new_active_players_l):
        if position_l not in old_active_players_l:
            continue
        
        old_index = old_active_players_l.index(position_l)
        new_stack = new_stacks[i]
        old_stack = old_stacks[old_index]
        
        if new_stack is None or old_stack is None:
            continue
        
        if new_stack > old_stack:
            logger.warning(
                f"筹码异常增加: 位置{position_l}, 当前{new_stack}, 之前{old_stack}, "
                f"增加{new_stack - old_stack}"
            )
            abnormal_positions.append((i, position_l, old_index))
    
    if not abnormal_positions:
        return (False, None)
    
    for idx, pos_l, old_idx in abnormal_positions:
        if not file_path:
            return (True, f"筹码异常增加: 位置{pos_l}, 当前{new_stacks[idx]}, 之前{old_stacks[old_idx]}")
        
        try:
            global_var_manager = get_global_var_manager()
            cn_ocr_lite_fc = global_var_manager.get_cn_ocr_lite_fc()

            retry_stacks = get_active_player_stacks(cn_ocr_lite_fc, file_path, [pos_l])
            retry_stack = retry_stacks[0]
            old_stack = old_stacks[old_idx]
            
            if retry_stack is None or old_stack is None:
                game.image_need_resend = True
                return (True, f"筹码异常增加: 位置{pos_l}, 当前{new_stacks[idx]}, 之前{old_stack}")
            
            if retry_stack > old_stack:
                game.image_need_resend = True
                return (True, f"筹码异常增加: 位置{pos_l}, 当前{retry_stack}, 之前{old_stack}")
            
            new_stacks[idx] = retry_stack
            logger.info(f"位置{pos_l}重试后正常: {old_stack} -> {retry_stack}，已更新result_json")
        except Exception as e:
            logger.error(f"位置{pos_l}备用模型重试失败: {e}")
            game.image_need_resend = True
            return (True, f"筹码异常增加: 位置{pos_l}, 当前{new_stacks[idx]}, 之前{old_stacks[old_idx]}")
    
    result_json['active_player_stacks'] = new_stacks
    return (False, None)

def get_is_auto_service() -> bool:
    """获取是否是全自动模式"""
    return str(os.getenv("IS_AUTO_SERVICE", "1")).lower() in ("1", "true", "yes")

def process_file_v3(game: GGGame, file_path, file_base_name, timestamp, file_binary, token=None):
    """Perform OCR processing on the saved file."""
    # 记录目录创建开始时间
    dir_start_time = time.time()
    try:
        upload_directory = context.ggconf.upload_directory
        log_dir = os.path.join(upload_directory, "logs")
        os.makedirs(log_dir, exist_ok=True)

        game.base_file_path = file_path

        # 记录OCR处理开始时间
        ocr_start_time = time.time()

        # OCR识别 (直接传递 file_binary)
        result_json = ocr_decompose_full_image_serial(game, file_path, file_binary)
        ocr_end_time = time.time()
        logger.info(f"OCR time: {(ocr_end_time - ocr_start_time) * 1000:.2f} ms")
        # 记录结果处理开始时间
        process_start_time = time.time()
        try:

            need_waiting_change_table = result_json.get('need_waiting_change_table', False) # 是否需要等待更换牌桌
            if need_waiting_change_table:
                raise WaitingChangeTableException("游戏需要等待更换牌桌")

            is_rabbit_card = result_json.get('is_rabbit_card', False)

            community_cards_position_valid = result_json.get('community_cards_position_valid', True)  #
            hero_hands_ocr_valid = result_json.get('hero_hands_ocr_valid', True)  # 非w开头的
            hero_hands_standard_valid = result_json.get('hero_hands_standard_valid', True)  # 只能是标准的有效手牌
            hero_hands_one_valid = result_json.get('hero_hands_one_valid', True)  # 至少有一张手牌有效
            has_invalid_cards = result_json['has_invalid_cards']
            new_hand_cards = result_json.get('hand_cards', [])

            

            # 落座行为与 window_title 维护
            # 必须在 OCR 结果更新到 game 之前，或者保证 game.window_title 已更新
            # 注意：game.update_game_ocr_result 会更新 game.window_title，但这里 result_json 已经生成了
            current_window_title = result_json.get('window_title')
            # 如果 OCR 结果中有 window_title，优先使用
            # if current_window_title:
            #     # 检查是否发生变化 (首次 None != current 也会触发)
            #     if game.prev_window_title != current_window_title:
            #          if game.prev_window_title:
            #              logger.info(f"[{game.trace_id}] Window title changed from {game.prev_window_title} to {current_window_title}")
            #              # 清理旧的 Redis
            #              if game.redis:
            #                  try:
            #                      # Redis Key 格式: gg_poker:{window_title}:game_state
            #                      old_redis_key = f'gg_poker:{game.game_stake_level}:{game.prev_window_title}:game_state'
            #                      game.redis.hdel(old_redis_key, game.trace_id)
            #                      logger.info(f"[{game.trace_id}] Cleaned up old Redis key for {game.prev_window_title} (Key: {old_redis_key})")
            #                  except Exception as e:
            #                      logger.error(f"[{game.trace_id}] Failed to clean old Redis key: {e}")
            #
            #              # 换桌时清空同伴相关数据，避免旧桌数据污染新桌
            #              game.partner_mapping = {}
            #              game.gang_players = {}
            #              game.player_marks = {}
            #              logger.info(f"[{game.trace_id}] 换桌清空同伴数据: partner_mapping, gang_players, player_marks")
            #
            #          game.window_title = current_window_title
            #          game.prev_window_title = current_window_title
            #
            #          # 进行"落座" (Seating) - 上报空数据
            #          # 只有在 window_title 变化/新出现时才上报
            #          if game.redis:
            #              try:
            #                  # Redis Key 格式: gg_poker:{window_title}:game_state
            #                  redis_key = f'gg_poker:{game.game_stake_level}:{current_window_title}:game_state'
            #
            #                  # 使用 hset 保证不会覆盖已有的手牌数据
            #                  game.redis.hset(redis_key, game.trace_id, json.dumps({}))
            #                  game.redis.expire(redis_key, seconds=600)
            #                  logger.info(f"[{game.trace_id}] Seating (hset) on {redis_key}")
            #
            #              except Exception as e:
            #                  logger.error(f"[{game.trace_id}] Seating failed: {e}")

            base_resources_dir = context.ggconf.base_resources_dir
            hero_player = game.get_hero_player()
            original_ocr_cards = result_json.get('original_ocr_cards', [])
            # 如果没有hero玩家，或者hero玩家有手牌，才进入后续处理
            if (not hero_player or hero_player.get('has_hands', False) ) :
            # if (not hero_player or hero_player.get('has_hands', False) ) and not game.debug:
                # 只有在需要修复时才进行修复，可以跳过但不能直接return
                if (not community_cards_position_valid or has_invalid_cards) and not is_rabbit_card:
                    # 过滤掉'GEH'和'GG'，以及以'G'结尾的无效内容，只保留其他牌
                    prefixes_to_skip = ['GG', 'GE', 'WE']
                    filtered_cards = [
                        card for card in original_ocr_cards
                        if not any(card.startswith(prefix) for prefix in prefixes_to_skip)
                        and not card.endswith('G') #ETG
                    ]
                    # 如果original_ocr_cards中只有'GEH'或'GG'，没有其他牌，则跳过
                    if filtered_cards:
                        game.image_need_resend = True
                        logger.error(f'公共牌位置无效:{filtered_cards},image_need_resend=True,需要新的截图内容')
                        return ResponseUtil.invalid_data(
                            message='公共牌位置无效',
                            invalid_reason='公共牌位置无效',
                            game=game
                        )

                if not hero_hands_ocr_valid:## 新的识别手牌无效，带着w了
                    if not game.has_complete_hero_hand_cards():##也没有旧的手牌的时候，像是那种之前识别过了，现在识别错误就不处理了
                        logger.error(f'新识别的英雄手牌OCR无效，带着w，并且也没有旧手牌可用')
                        game.image_need_resend = True
                        return ResponseUtil.invalid_data(
                            message='英雄手牌OCR无效【1】',
                            invalid_reason='新识别的英雄手牌OCR无效，带着w，并且也没有旧手牌可用',
                            game=game
                        )

                if not hero_hands_standard_valid and hero_hands_one_valid:  ## 新的识别手牌无效，带着e了
                    # 通过手牌和按钮位置变化判断，如果新的button位置和旧的位置不一样，而且还带着手牌识别无效问题，那么可能带着无效手牌的e来了。不过也有可能是没有手牌
                    new_button_position_L = result_json.get('button_position_L')
                    if game.button_position_L and new_button_position_L and game.button_position_L != new_button_position_L:
                        logger.warning(f"检测到按钮位置变化（可能为新局）,但是手牌无效，{game.button_position_L} -> {new_button_position_L}")
                        game.image_need_resend = True
                        return ResponseUtil.invalid_data(
                            message='英雄手牌OCR无效【2】',
                            invalid_reason='英雄手牌OCR无效',
                            game=game
                        )

            auto_fix_result_json(result_json)

            # is_invalid, invalid_reason = _check_chip_deviation(game, result_json, file_path)
            # if is_invalid:
            #     return ResponseUtil.invalid_data(
            #         message='图片异常',
            #         invalid_reason=invalid_reason,
            #         game=game
            #     )

            game.update_game_ocr_result(result_json)
            game.base_file_path = file_path

            ## 协商和保险已由 capture_service 在区域检测层处理，此处不再需要
            # Note: need_waiting_change_table trigger 已经在上面处理过了

            has_winner = game.has_winner
            my_turn = game.is_hero_turn()
            has_invalid_cards = game.has_invalid_cards

            if has_invalid_cards and my_turn:
                logger.warning("【has_invalid_cards】has_invalid_cards is True")
                raise CommunityCardsException("游戏出现无效牌，牌面合法，花色不合法", original_ocr_cards)

            ## 统一处理
            result = build_gg_result(game)

            #
            # # 计算所有poker相关的KPI
            # try:
            #     poker_kpi = calculate_poker_kpi(result.get('current_round_flag'), result_json)
            # except Exception as e:
            #     logger.error(f"Error calculating poker KPI: {e}")
            #     poker_kpi = None

            # # if poker_kpi:
            # result['poker_kpi'] = poker_kpi

            process_end_time = time.time()
            # logger.info(f"Result processing time: {g.elapsed_time_detail['result_processing_time']:.2f} ms")
            return result
        except Exception as e:
            logger.error(f"Error in new processing: {e}")

            import traceback
            error_trace = traceback.format_exc()
            logger.error(f"Error trace:\n{error_trace}")
            players = game.get_players(prev=True)
            result_json['players'] = players
            
            if isinstance(e, WaitingChangeTableException):
                # 调用本地触发等桌
                console_handler.handle_wait_change_table(token, game.trace_id)
            elif isinstance(e, UnitException):
                # 调用本地触发换算单位
                console_handler.handle_unit_switch(token, game.trace_id)

            return {
                "game_id": game.game_id,
                "error": build_normal_error_response(e),
                "result": result_json,
                "players": players,
                "poker_flow_data": [],
            }
    except Exception as e:
        logger.error(f"Error in process_file: {e}")
        raise


def process_and_save_file_v3(game: GGGame, file_binary, file_base_name, user_name, file_ext, trace_alias=None,
                             use_gto_analyze=False, token=None):
    """Save the file and perform OCR processing."""
    file_name = None
    try:
        # 记录文件保存开始时间
        save_start_time = time.time()
        file_path, file_name = save_file(file_binary, file_base_name, user_name, file_ext, trace_alias)
        save_end_time = time.time()
        logger.debug(f"File saving time: {(save_end_time - save_start_time) * 1000:.2f} ms")

        # 记录文件处理开始时间
        process_start_time = time.time()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        result_json = process_file_v3(game, file_path, file_base_name, timestamp, file_binary, token=token)
        process_end_time = time.time()
        logger.debug(f"File processing time: {(process_end_time - process_start_time) * 1000:.2f} ms")

        # 记录时间线获取开始时间
        flow_start_time = time.time()
        poker_flow_service = PokerFlowService()
        game_id = result_json['game_id']
        if game_id:
            flow_query_start_time = time.time()
            try:
                poker_flow_data = poker_flow_service.get_poker_data(filters={'game_id': game_id, 'is_last': True})
                flow_query_end_time = time.time()
                print(f"Flow query time: {(flow_query_end_time - flow_query_start_time) * 1000:.2f} ms")
                flow_result_data = build_flow_game_result(game_id, None, poker_flow_data)
                result_json['flow_result'] = flow_result_data
            except Exception as e:
                logger.error(f"Error retrieving poker flow data: {e}")
                result_json['flow_result'] = {}

        flow_end_time = time.time()
        logger.debug(f"Flow data retrieval time: {(flow_end_time - flow_start_time) * 1000:.2f} ms")

        result_json['file_name'] = file_name

        # 处理换桌相关状态
        if game.switch_table and not getattr(game, 'switch_table_checked', False):
            if use_gto_analyze:
                logger.info(f"[{time.strftime('%H:%M:%S.%f')[:-3]}] [{user_name}]开始换桌处理: {game.trace_id}")
                console_handler.handle_change_table(token, game.trace_id)
                # 接口调用后立即设置checked=True避免重复调用
                game.switch_table_checked = True

        # 处理盲注等待事件
        if getattr(game, 'need_cancel_waiting_blinds', False):
            if use_gto_analyze:
                logger.info(f"[{time.strftime('%H:%M:%S.%f')[:-3]}] [{user_name}]执行取消盲注等待: {game.trace_id}")
                console_handler.handle_cancel_waiting(token, game.trace_id)
            # 接口调用后立即重置flag避免重复调用
            game.need_cancel_waiting_blinds = False

        # logger.info(f"result_json===>{json.dumps(result_json)}")
        return result_json

    except Exception as e:
        logger.error(f"Error processing file: {str(e)}")
        import traceback
        error_trace = traceback.format_exc()
        logger.error(f"Error trace:\n{error_trace}")
        return {
            "error": build_normal_error_response(e),
            "file_name": file_name
        }
