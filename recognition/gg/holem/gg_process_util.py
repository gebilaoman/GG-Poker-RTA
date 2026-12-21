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
