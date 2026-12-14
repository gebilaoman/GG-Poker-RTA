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
from recognition.gg.holem.gg_result_util import build_gg_result, maintain_partner_mapping, rebuild_gang_players_skeleton
from recognition.gg.holem.response_util import ResponseUtil
from recognition.util.global_var_manager import get_global_var_manager
from recognition.util.gto_setting_util import get_use_solver_suggestion, get_solver_mode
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


# def _send_player_mismatch_notification(game, player_names: list, player_color_marks: dict, mismatches: list):
#     """
#     发送玩家名称和标记不匹配的飞书通知
#
#     Args:
#         game: 游戏对象
#         player_names: 玩家名称列表
#         player_color_marks: 玩家标记字典
#         mismatches: 不匹配的详情列表
#     """
#     from util.feishu_util import FeishuUtil
#     from util.ip_util import IPUtil
#
#     try:
#         ip_util = IPUtil()
#         current_local = ip_util.get_local_ip()
#         environment = ip_util.get_environment()
#
#         base_file_path = getattr(game, 'base_file_path', 'Unknown')
#         trace_alias = getattr(game, 'trace_alias', 'Unknown')
#
#         # 构建不匹配详情字符串
#         mismatch_details = []
#         for m in mismatches:
#             mismatch_details.append(f"{m['position']}({m['color']}): 名称={m['name']}, 原因={m['reason']}")
#
#         info = {
#             "服务器IP": current_local or "获取失败",
#             "环境标识": environment,
#             "窗口标识": trace_alias,
#             "检查类型": "伙伴玩家名称与标记匹配检查",
#             "player_names": str(player_names),
#             "player_color_marks": str(player_color_marks),
#             "不匹配详情": "\n".join(mismatch_details),
#             "不匹配数量": str(len(mismatches)),
#             "图片路径": base_file_path,
#         }
#
#         feishu = FeishuUtil(FeishuEnvironment.SERVER_VIP_MONITOR)
#         result = feishu.send_status_message("warning", "伙伴玩家名称与标记不匹配", info)
#         logger.warning(f"伙伴玩家名称与标记不匹配通知发送结果: {'成功' if result.get('success') else '失败'}")
#
#     except Exception as e:
#         logger.error(f"发送伙伴玩家不匹配通知失败: {e}")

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
    """Save the file and perform OCR processing, then run post-processing (partner hands, KPI, GTO)."""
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

        # === 后处理：获取同伴手牌 + 计算KPI + 触发GTO ===
        is_duplicate = result_json.get('duplicate', False)
        is_preview = result_json.get('is_preview', False)

        # print(json.dumps(result_json))

        if (not is_duplicate or is_preview) and use_gto_analyze:
            # 引入 auto_service 判断，暂时注释掉
            # is_auto_service = get_is_auto_service()
            # if is_auto_service:
            #     if game.is_hero_turn():
            #         console_handler.notify_calculation_started(game.trace_id, result_json)
            #     else:
            #         console_handler.notify_action_completed(game.trace_id)

            if game.is_hero_turn():
                ## 如果是UTG，并且是第一次决策，首次跳过数据处理
                try:
                    hero_position_flag = game.get_hero_position_flag()
                    logger.info(f'hero_position_flag===>{hero_position_flag}, hero_action_count=={game.hero_action_count}')
                    if hero_position_flag == 'UTG' and game.hero_action_count == 1:
                        logger.info('Hero是UTG，并且是本局第一次行动，跳过本地玩家同伴手牌处理。')
                    else:
                        if not getattr(game, "has_fetched_partner_hands", False):
                            if game.redis:
                                logger.info(f"[{game.trace_id}] 首次进入 Hero 回合，执行分离的三步同伴同步")
                                maintain_partner_mapping(game, game.redis)
                                rebuild_gang_players_skeleton(game, game.redis)
                            game.has_fetched_partner_hands = True

                    calculate_gang_players_kpi(game, result=result_json)
                    trigger_gto_analyze(game, result_json, token=token)
                except Exception as e:
                    logger.error(f"[{game.trace_id}] 后处理出错: {e}")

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

        # 记录新一局触发释放 solver
        try:
            if game.new_game and get_use_solver_suggestion():
                solver_mode = get_solver_mode()
                console_handler.release_solver(token, game.trace_id, {}, solver_mode)
        except Exception as e:
            logger.error(f"[{game.trace_id}] Error evaluating release_solver condition: {e}")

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



def calculate_gang_players_kpi(game: GGGame, result: dict):
    """
    计算同伴玩家的手牌强度 KPI
    
    """
    trace_id = game.trace_id
    logger.info(f"[{trace_id}] === 开始计算 gang_players KPI ===")

    gang_players = game.gang_players
    public_cards = game.state.community_cards

    if not gang_players:
        logger.info(f"[{trace_id}] 没有同伴玩家，跳过 KPI 计算")
        result['gang_players'] = {}
        return

    from recognition.kpi.calculate_hand_strength import calculate_hand_strength
    from utils.board_utils import normalize_card

    gang_players_kpi = {}

    for position, player_data in gang_players.items():
        try:
            hands_json = player_data.get("hand_json")
            player_game_id = player_data.get("game_id")
            player_trace_alias = player_data.get("trace_alias")
            player_position_l = player_data.get("position_l")
            gg_nickname = player_data.get("gg_nickname")

            if not hands_json:
                logger.warning(f"[{trace_id}] 玩家 {position} 手牌信息为空，跳过 KPI 计算")
                gang_players_kpi[position] = {
                    "hand_json": None, "hand_strength": 0,
                    "gg_nickname": gg_nickname, "position_l": player_position_l,
                    "game_id": player_game_id, "trace_alias": player_trace_alias,
                    "poker_kpi": {}
                }
                continue

            left_card = f"{hands_json['left']['rank']}{hands_json['left']['suit'].lower()}"
            right_card = f"{hands_json['right']['rank']}{hands_json['right']['suit'].lower()}"
            hands_str = f"{left_card}{right_card}"

            hand_strength = calculate_hand_strength(hands_json, public_cards)
            logger.info(f"[{trace_id}] 玩家 {position} 手牌: {hands_str}, 强度: {hand_strength}")

            poker_kpi = {}
            try:
                left_norm = normalize_card(left_card)
                right_norm = normalize_card(right_card)
                hand_norm = [left_norm, right_norm]
                public_norm = [normalize_card(c) for c in public_cards if c != '??']

                if public_norm:
                    from recognition.kpi.v2.poker_basic import get_hand_tag, get_one_pair_rank
                    hand_tag = get_hand_tag(public_norm, hand_norm)
                    one_pair_rank = get_one_pair_rank(public_norm, hand_norm)
                    poker_kpi = {"hand_tag": hand_tag, "one_pair_rank": one_pair_rank}

                    flop_norm = public_norm[:3]
                    if len(flop_norm) == 3:
                        flop_hand_tag = get_hand_tag(flop_norm, hand_norm)
                        flop_board_tag = sorted([t for t in flop_hand_tag if t.endswith('board')])
                        poker_kpi["flop_board_tag"] = flop_board_tag
            except Exception as e:
                logger.error(f"[{trace_id}] 计算玩家 {position} 手牌标签失败: {e}")

            gang_players_kpi[position] = {
                "trace_alias": player_trace_alias, "gg_nickname": gg_nickname,
                "position_l": player_position_l, "hands": hands_str,
                "hand_strength": hand_strength, "poker_kpi": poker_kpi,
                "game_id": player_game_id,
            }
        except Exception as e:
            logger.error(f"[{trace_id}] 计算玩家 {position} 手牌强度失败: {e}")

    result['gang_players'] = gang_players_kpi
    logger.info(f"[{trace_id}] === gang_players KPI 计算完成 ===")


def trigger_gto_analyze(game: GGGame, result_json: dict, token: str = None):
    """
    触发 GTO 分析 - 使用 asyncio.create_task 在主事件循环中调度任务

    设计决策：
    1. 不使用 threading.Thread + asyncio.run() - 会创建独立事件循环，导致状态冲突
    2. 不使用 HTTP 调用 - 避免极低概率的 HTTP abort 问题
    3. 使用 asyncio.create_task + call_soon_threadsafe - 在主事件循环中调度任务

    为什么这种方式更好：
    - 与 HTTP 方式效果相同：非阻塞、主线程立即返回
    - 使用主事件循环：避免多事件循环冲突问题
    - 无需手动清理：asyncio 自动管理任务生命周期

    注意：
    - 这是一个"fire and forget"模式，任务在后台异步执行
    - 不需要保存 task 引用，也不需要手动取消任务
    - asyncio 会自动处理任务的创建、执行、完成、清理
    """
    import asyncio
    import threading
    import traceback as tb

    trace_id = game.trace_id
    game_id = game.game_id
    street = result_json.get('current_round_flag', 'unknown')

    logger.info(f"[{trace_id}_{game_id}_{street}] 后台触发 GTO 分析 (asyncio.create_task)")

    # 捕获 handle_gto_analyze 返回的 request_id 并存入 capture_state
    request_id = console_handler.handle_gto_analyze(token, trace_id, result_json)
    if request_id and game.trace_id:
        from capture.capture_service import CaptureService
        capture_service = CaptureService()
        capture_state = capture_service.get_capture_state(game.trace_id)
        if capture_state:
            capture_state.gto_request_id = request_id
            logger.debug(f"[{trace_id}] gto_request_id = {request_id}")


    # async def _run_gto_analyze():
    #     """
    #     在主事件循环中执行的 GTO 分析协程
    #
    #     注意：
    #     - 这是 async 函数，会在事件循环中异步执行
    #     - 不阻塞主线程
    #     - 异常会被自动捕获并记录日志
    #     """
    #     try:
    #         from gto.gto_service import gto_service
    #
    #         result = await gto_service.analyze(
    #             game_state=result_json,
    #             trace_id=trace_id,
    #             config=None,
    #             is_auto_service=True,
    #         )
    #
    #         action = (result.action_result or {}).get("highlightedAction")
    #         logger.info(
    #             f"[{trace_id}_{game_id}_{street}] GTO 分析完成 "
    #             f"success={result.success} action={action} "
    #             f"action_executed={result.action_executed}"
    #         )
    #     except Exception as e:
    #         logger.error(f"[{trace_id}_{game_id}_{street}] GTO 分析出错: {e}")
    #         logger.error(f"[{trace_id}_{game_id}_{street}] GTO 分析堆栈: {tb.format_exc()}")
    #
    # def _schedule_task_to_main_loop():
    #     """
    #     将任务调度到主事件循环
    #
    #     实现逻辑：
    #     1. 尝试获取当前运行中的事件循环
    #     2. 如果存在，使用 call_soon_threadsafe 在主循环中创建 task
    #     3. 如果不存在（没有运行中的循环），fallback 到 asyncio.run()
    #
    #     call_soon_threadsafe 是线程安全的，可以在任何线程中调用
    #     它会将回调函数安全地调度到主事件循环中执行
    #     """
    #     try:
    #         # 尝试获取当前运行中的事件循环
    #         running_loop = asyncio.get_running_loop()
    #         logger.debug(f"[{trace_id}_{game_id}_{street}] 找到运行中的事件循环，通过 call_soon_threadsafe 调度任务")
    #
    #         # 使用 call_soon_threadsafe 线程安全地将任务调度到主事件循环
    #         # 注意：这里不等待任务完成，主线程可以立即返回
    #         running_loop.call_soon_threadsafe(
    #             lambda: asyncio.create_task(
    #                 _run_gto_analyze(),
    #                 name=f"gto_analyze_{trace_id}"
    #             )
    #         )
    #     except RuntimeError:
    #         # 没有运行中的事件循环（例如在非 async 上下文中调用）
    #         # 这是一个 fallback 场景，理论上不应该发生
    #         # 如果发生，使用 asyncio.run() 创建新循环（这会阻塞，但应该是极少数情况）
    #         logger.warning(
    #             f"[{trace_id}_{game_id}_{street}] 无运行中事件循环，使用 asyncio.run() fallback。"
    #             f"这应该是极少数情况，请检查调用上下文。"
    #         )
    #         asyncio.run(_run_gto_analyze())
    #
    # # 启动后台线程调度任务
    # # 为什么需要线程：
    # # - trigger_gto_analyze 是同步函数，在主线程中调用
    # # - 需要将 async 任务调度到事件循环中
    # # - 使用线程是为了不阻塞调用者（主线程）
    # #
    # # 为什么是 daemon=True：
    # # - 如果主程序退出，守护线程会被自动终止
    # # - 避免程序退出时卡在后台线程
    # thread = threading.Thread(target=_schedule_task_to_main_loop, daemon=True)
    # thread.start()
