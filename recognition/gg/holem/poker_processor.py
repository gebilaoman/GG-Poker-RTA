import hashlib
import json
import time
from copy import copy
from datetime import datetime
from typing import Dict, List, Tuple, Optional

from numpy.core.defchararray import lower

from recognition.common.enum_common import ActionType, RoundFlag, PositionFlag
from recognition.common.exception import BusinessException, DatabaseException, ExternalServiceException, InvalidCalculationException
from recognition.gg.holem.game import GGGame
from recognition.gg.holem.gg_ocr_util import get_active_player_bets_from_image
from recognition.kpi import get_best_handsV2
from recognition.kpi.v2.poker_basic import get_hand_strength
from recognition.gg.holem.poker_action_history_util import get_last_total_bet_amount, update_action_history, unify_allin_actions, classify_allin_actions, \
    PokerActionHistory, adjust_call_amounts, restore_call_amounts, get_last_amount, position_action_seq, get_pot_odds, \
    get_folded_players, get_n_bet, get_bet_size, get_preflop_aggressor, is_last_raiser, is_raised_street, get_min_raise_amount, \
    get_players_to_act, get_player_last_bet_amount, D
from recognition.util.player_util import find_player_by_attribute
from recognition.util.position_util import get_player_position_by_L
from recognition.util.logger import setup_logger


class PokerProcessor:
    def __init__(self, game: GGGame):
        """
        初始化PokerProcessor
        Args:
            game: GGGame实例
        
        """
        self.game = game
        logger_name = f"{self.__class__.__name__}_{game.game_id}"
        self.logger = setup_logger(logger_name)

    def process_init_players(self, game: GGGame):
        current_dealer = game.get_current_dealer()
        ocr_result_json = game.ocr_result
        my_turn: bool = ocr_result_json['my_turn']
        bet_button_results = ocr_result_json['bet_button_results']
        has_bet_results = ocr_result_json['has_bet_results']
        player_color_marks = ocr_result_json.get('player_color_marks', {})  # 获取玩家标记信息

        player_names = ocr_result_json.get('player_names', [])

        active_players_position_flag = game.state.active_players_position_flag  ## ['SB', 'BB', 'UTG', 'BTN']
        active_players_l = game.active_players_L  # ['L2', 'L3']
        active_player_stacks = game.state.active_player_stacks  # [71, 73, None, 101.5]

        # 位置L到player_names索引的映射
        position_l_to_name_index = {'L1': 0, 'L2': 1, 'L3': 2, 'L4': 3, 'L5': 4}

        button_position_l = game.button_position_L
        players = []
        for i, position_l in enumerate(active_players_l):
            position = get_player_position_by_L(position_l,6)
            chips = active_player_stacks[i]
            position_flag = active_players_position_flag[i]

            # 获取玩家名称
            player_name = None
            if position_l in position_l_to_name_index:
                name_index = position_l_to_name_index[position_l]
                if player_names and name_index < len(player_names):
                    player_name = player_names[name_index]
                    # 过滤无效名称
                    if player_name == 'None' or player_name == '':
                        player_name = None

            player = {
                'position_l': position_l,
                'position': position,
                'position_flag': position_flag,
                'chips': chips if chips is not None else 0,  # all-in 玩家筹码为 0
                'init_chips': chips if chips is not None else 0,  # all-in 玩家筹码为 0
                'has_hands': True,  # 在 active_players_l 中的玩家都是激活状态
                'is_dealer': position_l == button_position_l,
                'player_index': i,
                'tag': player_color_marks.get(position_l),  # 添加玩家标记颜色
                'name': player_name,  # 添加玩家名称
            }

            if position_l == 'L6':
                player['has_bet'] = my_turn
            else:
                player['has_bet'] = bool(has_bet_results.get(position, False))

            if position_l == 'L6':
                player['hand_strength'] = self.calculate_hand_strength(game.get_hero_hand_json(), [])
            players.append(player)

        # self._update_hero_allow_action(players, None, bet_button_results)
        ## 按照player_index排序
        sorted_players = sorted(players, key=lambda x: (x['player_index'] is None, x['player_index']))
        game.update_players(sorted_players)

        # 保存players_info到数据库
        self._save_players_info(game, sorted_players)

    """
        Process and update player data
    """

    def update_process_players(self, game: GGGame) -> List[Dict]:
        """Process and update player data"""
        ocr_result_json = game.ocr_result
        bet_button_results = ocr_result_json.get('bet_button_results', {})
        has_bet_results = ocr_result_json['has_bet_results']
        my_turn: bool = ocr_result_json['my_turn']

        new_active_players_l = ocr_result_json.get('active_players_L', {})  # ['L1', 'L2', 'L5','L6']
        new_active_player_stacks = ocr_result_json.get('active_player_stacks', {})  # [99, 98, 97, 96]

        if game.is_street_changed():
            pass

        if game.get_pot() == 4:
            pass

        players = game.get_players()

        active_players_position_flag = game.state.active_players_position_flag  ## ['SB', 'BB', 'UTG', 'BTN']
        active_players_l = game.active_players_L  # ['L1', 'L2', 'L3', 'L4','L5','L6']
        active_player_stacks = game.state.active_player_stacks  # [100, 100, 100, 100, 100, 100] 最新的没有弃牌的玩家筹码量
        # old_active_player_stacks = game.get_active_player_stacks(prev=True)  # [71, 73, None, 101.5]

        button_position_l = game.button_position_L
        for player in players:
            position = player['position']
            position_l = player['position_l']
            if position_l == 'L6':
                player['has_bet'] = my_turn
            else:
                player['has_bet'] = bool(has_bet_results.get(position, False))

            if position_l == 'L6' and game.is_street_changed():
                player['hand_strength'] = self.calculate_hand_strength(game.get_hero_hand_json(),
                                                                       game.get_community_cards())

        ## 增量更新剩余有效玩家的筹码数据
        for i, position_l in enumerate(new_active_players_l):
            # update：如果position_l是后来新加入的，跳过增量更新剩余有效玩家的筹码数据
            # 场景1：一开始漏图，L4玩家没有加入，最后摊牌的时候，L4也摊牌出来了，这种情况会出现 L4 is not in ['L1', 'L2', 'L3', 'L5', 'L6']
            if position_l not in active_players_l:
                self.logger.error(f'{position_l} is not in {active_players_l}')
                continue
            # 找到position_l在active_players_l中的索引
            old_index = active_players_l.index(position_l)
            # 更新active_player_stacks中对应位置的筹码数据
            stack = new_active_player_stacks[i]
            if stack is None:
                stack = 0

            old_stack = active_player_stacks[old_index]
            bet_amount = old_stack - stack
            # position_action_seq
            # position_action_seq_index  = position_action_seq[position_l]
            if bet_amount > 0:
                bet_position_flag = active_players_position_flag[old_index]
                if game.last_bet_player_position_flag and position_action_seq.index(
                        bet_position_flag) > position_action_seq.index(game.last_bet_player_position_flag):
                    game.last_bet_player_position_flag = active_players_position_flag[old_index]
                    game.last_bet_player_position_L = position_l
                else:
                    game.last_bet_player_position_flag = active_players_position_flag[old_index]
                    game.last_bet_player_position_L = position_l

            active_player_stacks[old_index] = stack

            player = find_player_by_attribute(players, 'position_l', position_l)
            player['chips'] = stack

        # # Process each player's bets
        # self._update_hero_allow_action(players, None, bet_button_results)
        # game.update_players(players)
        return players

    def save_game_state(self, game: GGGame, flow_data: List[Dict]) -> None:
        """
        保存游戏状态数据到数据库
        
        Args:
            game: GGGame实例
            flow_data: 流程数据列表
        """
        start_time = time.time()

        try:
            game_id = game.game_id
            players = game.get_players()
            community_cards = game.get_community_cards()
            current_dealer = game.get_current_dealer()
            is_stree_changed = game.is_street_changed()
            game_ended = game.check_game_over()

            # 更新流程数据的通用信息
            for flow_entry in flow_data:
                flow_entry.update({
                    'game_id': game_id,
                    'public_cards': community_cards,
                    'batch_num': game.get_base_name()
                })

            # 保存当前状态副本
            game.save_current_state()

            try:
                # 处理游戏状态更新
                from recognition.db.services.game_service import GameService
                game_service = GameService()

                # 构建游戏状态更新数据
                update_data = {}

                hero_player = game.get_hero_player()
                hero_bet_amount = hero_player.get('bet_amount', 0)
                if hero_bet_amount > 0:
                    update_data.update({
                        'hero_total_bet': hero_player.get('hero_total_bet', 0),
                    })

                # 街数变化时更新公共牌和庄家信息
                if is_stree_changed:
                    update_data.update({
                        'public_cards': community_cards,
                    })

                # 游戏结束时更新赢家信息
                if game_ended:
                    winners = [p['position'] for p in players if p.get('has_win', False)]
                    if winners:
                        update_data['winner'] = winners

                # 只在有数据需要更新时执行更新操作
                if update_data:
                    game_service.update_game_data(
                        {'game_id': game_id},
                        update_data
                    )

                # 处理流程数据
                if flow_data:
                    from recognition.db.services.poker_flow_service import PokerFlowService
                    poker_flow_service = PokerFlowService()
                    poker_flow_service.add_poker_data(flow_data)

            except ImportError as e:
                self.logger.error(f"服务导入失败: {str(e)}")
                raise ExternalServiceException(f"服务导入失败: {str(e)}") from e
            except Exception as e:
                self.logger.error(f"数据库操作失败: {str(e)}")
                raise DatabaseException(f"数据库操作失败: {str(e)}") from e

        except (DatabaseException, ExternalServiceException) as e:
            # 直接抛出，不要包一层 BusinessException
            raise
        except Exception as e:
            self.logger.error(f"保存游戏状态失败: {str(e)}")
            raise BusinessException(f"保存游戏状态失败: {str(e)}") from e
        finally:
            total_time = time.time() - start_time
            self.logger.info(f"保存游戏状态总耗时: {(total_time * 1000):.1f}ms")

    def _save_players_info(self, game: GGGame, players: List[Dict]) -> None:
        """
        保存玩家信息到数据库

        Args:
            game: GGGame实例
            players: 玩家列表
        """
        try:
            game_id = game.game_id
            if not game_id:
                self.logger.warning("game_id为空，跳过保存players_info")
                return

            # 保存到数据库
            from recognition.db.services.game_service import GameService
            game_service = GameService()
            game_service.update_game_data(
                {'game_id': game_id},
                {'players_info': players}
            )
            self.logger.info(f"保存players_info成功，game_id: {game_id}")

        except Exception as e:
            self.logger.error(f"保存players_info失败: {str(e)}")

    def _initialize_blind_bets(self, player: Dict, player_count) -> None:
        """
        Initialize blind bets for players in blind positions

        Args:
            player: Current player data
            position: Player position
            small_blind: Small blind position (unused)
            big_blind: Big blind position (unused)
            existing_player: Existing player data from Redis
        """
        # Only initialize blinds if there's no existing betting history
        position_flag = player.get('position_flag')
        blind_amount = None
        action_type = None
        if player_count == 2:
            if position_flag == 'BTN':
                blind_amount = 0.5
                action_type = ActionType.SMALL_BLIND.value
            elif position_flag == 'SB':
                blind_amount = 1.0
                action_type = ActionType.BIG_BLIND.value
        else:
            if position_flag == 'SB':
                blind_amount = 0.5
                action_type = ActionType.SMALL_BLIND.value
            elif position_flag == 'BB':
                blind_amount = 1.0
                action_type = ActionType.BIG_BLIND.value

        player.update({
            'blind_amount': blind_amount,
            'action_type': action_type,
            'has_bet_amount': True,
        })

    def _convert_action_history_to_flow_data(self, game: GGGame) -> List[Dict]:
        """
        将增量的action_history转换为flow_data，并更新玩家状态
        
        Args:
            game: GGGame实例
            
        Returns:
            List[Dict]: 增量的flow_data列表
        """
        flow_data = []
        players = game.get_players()

        # 获取增量action_history
        incremental_actions = game.get_incremental_actions()
        if not incremental_actions:
            self.logger.warning('获取增量action_history为空')
            return flow_data

        # 动作类型映射，只保留需要特殊处理的动作
        action_type_mapping = {
            'allin': ActionType.ALL_IN.value,
            'fold': ActionType.FOLD.value,
            # 这里可以后续添加其他需要映射的动作类型
        }

        # 遍历增量action_history构造flow_data
        for action in incremental_actions:
            # 获取玩家信息
            player = find_player_by_attribute(players, 'position_flag', action.position)
            if not player:
                self.logger.error(
                    f"[_convert_action_history_to_flow_data]Player not found for position: {action.position}")
                continue
            if action.action == 'fold' and player.get('position_l') == 'L6' and player.get('has_hands'):
                self.logger.error(f"Hero还有手牌呢，咋弃牌啦")

            # 获取动作类型，使用映射中的值或原始值
            action_type = action_type_mapping.get(action.action, action.action)
            # 如果有下注金额，
            pot_size = action.pot_size
            original_action_type = action.original_action
            is_legal_raise = action.is_legal_raise

            # 更新玩家状态
            player['action_type'] = action_type
            player['original_action_type'] = original_action_type
            player['is_legal_raise'] = is_legal_raise
            player['pot_size'] = pot_size
            player['action_amount'] = action.amount

            # 如果是弃牌动作，更新has_hands状态
            if action_type == ActionType.FOLD.value:
                player['has_hands'] = False
            if action_type == ActionType.ALL_IN.value:
                player['all_in'] = True

            # 创建flow_data条目
            flow_entry = self._create_flow_data_entry_by_action(
                game,
                player,
                action
            )

            flow_data.append(flow_entry)

        # 更新玩家状态到game state
        game.update_players(players)

        return flow_data

    def process_init_flow_data_only_2_players(self, game: GGGame) -> Tuple[List[Dict], str, Dict]:
        """
        处理并生成两个玩家的流程数据，专门用于处理BTN和SB的情况
        
        Returns:
            Tuple[List[Dict], str]: 包含流程数据列表和当前轮次标志的元组
        """
        players = game.get_players()
        action_history = []
        pot_size = 0

        active_players_position_flag = game.state.active_players_position_flag  ## ['SB', 'BB', 'UTG', 'BTN']
        active_players_l = game.active_players_L  # ['L2', 'L3']
        active_player_stacks = game.state.active_player_stacks  # [71, 73, None, 101.5]

        button_position_l = game.button_position_L
        position_action_seq_data = ['BTN', 'SB']

        # if button_position_l != 'L6':  ## 最后一个不是BTN，数据需要颠倒，以保证最后一个位置是BTN
        #     active_player_stacks = [active_player_stacks[1], active_player_stacks[0]]
        player_stacks = []
        ## 从SB开始遍历，需要找到对应的位置和筹码，然后生成action
        for position_action in position_action_seq_data:
            # 获取玩家索引
            player_index = active_players_position_flag.index(position_action)
            position_l = active_players_l[player_index]
            stack = active_player_stacks[player_index]

            # for i, position_l in enumerate(active_players_l):
            #     position_flag = active_players_position_flag[i]
            #
            #     stack = active_player_stacks[i]
            # BTN下注0.5，SB下注1
            if position_action == 'BTN':
                blind_amount = game.small_blind
            else:  # SB
                blind_amount = game.big_blind
            # 更新底池大小
            pot_size = round(pot_size + blind_amount, 2)

            game.last_bet_player_position_L = position_l

            action = PokerActionHistory(
                street=RoundFlag.PRE_FLOP.value,
                position=position_action,
                action=ActionType.RAISE.value,
                amount=blind_amount,
                stack=stack,
                pot_size=pot_size
            )
            # 添加动作历史
            action_history.append(action)

        active_players = game.get_active_players_position_flag()
        player_stacks = game.get_active_player_stacks()
        current_round_flag = RoundFlag.PRE_FLOP.value
        current_action_player_flag = PositionFlag.BTN.value

        # action_history = action_history[::-1]  # 反转顺序
        action_history = classify_allin_actions(action_history, game.get_active_players_position_flag())
        # action_history = restore_call_amounts(action_history)

        update_action_history(
            action_history=action_history,
            current_street=current_round_flag,
            current_action_player=current_action_player_flag,
            active_players=active_players,
            old_active_player_stacks=player_stacks,
            new_active_player_stacks=player_stacks
        )

        pot_odds = get_pot_odds(current_street=current_round_flag,
                                current_action_player=game.get_hero_player_position_flag(),
                                active_players=active_players,
                                active_player_stacks=player_stacks,
                                action_history=action_history)
        hero_player = game.get_hero_player()
        hero_player['pot_odds'] = pot_odds

        # 获取行动历史中，最后一个加注者，加注增量相对于之前底池大小（Call平后）的比率
        bet_size = get_bet_size(action_history, current_street=current_round_flag)
        #
        n_bet = get_n_bet(current_street=current_round_flag, action_history=action_history)
        hero_player['n_bet'] = n_bet

        preflop_n_bet = get_n_bet('preflop', action_history)
        preflop_aggressor = get_preflop_aggressor(action_history)


        ## 填充total_bet
        self._fill_player_total_bet(game, action_history)
        action_history = adjust_call_amounts(action_history)
        ## 填充bet_amount
        self._fill_player_bet_amount(game, action_history)
        self._fill_player_init_chips(game, action_history)

        action_history = unify_allin_actions(action_history, game.get_active_players_position_flag())
        game.update_action_history(action_history)


        # 转换action_history为flow_data
        flow_data = self._convert_action_history_to_flow_data(game)

        action_history_detail = {
            'active_players': active_players,
            'current_action_player_flag': current_action_player_flag,
            'hero_player_position_flag': game.get_hero_player_position_flag(),
            'current_round_flag': current_round_flag,
            'old_active_player_stacks': player_stacks,
            'new_active_player_stacks': player_stacks,
            'action_history': [action.to_dict() for action in action_history],
            'update_action_history': [action.to_dict() for action in action_history],
            'n_bet': n_bet,
            'bet_size': bet_size,
            'preflop_n_bet': preflop_n_bet,
            'preflop_aggressor': preflop_aggressor,
        }

        return flow_data, RoundFlag.PRE_FLOP.value, action_history_detail

    def process_init_flow_data(self, game: GGGame) -> Tuple[List[Dict], str, Dict]:
        """
        处理并生成玩家动作的流程数据

        Returns:
            Tuple[List[Dict], str]: 包含流程数据列表和当前轮次标志的元组
        """
        players = game.get_players()

        ## 需要初始化flow
        action_history = []
        pot_size = 0
        pot = game.get_pot()

        active_players_position_flag = game.state.active_players_position_flag  ## ['SB', 'BB', 'UTG', 'BTN']
        active_players_l = game.active_players_L  # ['L2', 'L3']
        active_player_bets = copy(game.active_player_bets)  # [0.5, 1, 1.0, 0]
        active_player_stacks = game.state.active_player_stacks  # [71, 73, None, 101.5]

        # --- 保险逻辑：如果底池识别的是标准底池 (1.5BB)，但 SB/BB 的 bet 异常，则修正回来 ---
        if pot == game.standard_pot:
            for i, pos_flag in enumerate(active_players_position_flag):
                if pos_flag == 'SB' and active_player_bets[i] != game.small_blind:
                    self.logger.warning(f"检测到潜在的OCR错误: pot={pot}, SB bet={active_player_bets[i]}, 修正为 {game.small_blind}")
                    active_player_bets[i] = game.small_blind
                elif pos_flag == 'BB' and active_player_bets[i] != game.big_blind:
                    self.logger.warning(f"检测到潜在的OCR错误: pot={pot}, BB bet={active_player_bets[i]}, 修正为 {game.big_blind}")
                    active_player_bets[i] = game.big_blind

        # --- 特殊逻辑检测：检查 SB/BB 是否有大于等于 2 的 bet 情况 ---
        is_special_straddle_mode = False
        for pos in ['SB', 'BB']:
            if pos in active_players_position_flag:
                idx = active_players_position_flag.index(pos)
                if len(active_player_bets) > idx and active_player_bets[idx] is not None and active_player_bets[idx] >= 2:
                    is_special_straddle_mode = True
                    break

        if is_special_straddle_mode:
            self.logger.info(f"[{game.game_id}] 进入特殊盲抓处理模式 (SB/BB 发现大额 bet)")
            # 1. 收集所有需要加入 history 的初始下注项
            initial_posts = [] # 存储 (amount, position_flag, position_l, stack)
            
            for i, pos_flag in enumerate(active_players_position_flag):
                # 优先获取 OCR 识别到的金额
                ocr_amount = active_player_bets[i] if len(active_player_bets) > i else None
                
                # 如果是 SB/BB，必须参与（即使没识别到，也用默认值 0.5/1.0）
                if pos_flag in ['SB', 'BB']:
                    final_amount = ocr_amount if (ocr_amount is not None and ocr_amount > 0) else (game.small_blind if pos_flag == 'SB' else game.big_blind)
                    initial_posts.append((final_amount, pos_flag, active_players_l[i], active_player_stacks[i]))
                # 如果是其他位置且识别到了金额，也参与
                elif ocr_amount is not None and ocr_amount > 0:
                    initial_posts.append((ocr_amount, pos_flag, active_players_l[i], active_player_stacks[i]))

            # 2. 核心逻辑：按照 bet 大小进行升序排序
            initial_posts.sort(key=lambda x: x[0])

            # 3. 按照排序后的顺序构建 action_history
            for amount, pos_flag, pos_l, stack in initial_posts:
                game.last_bet_player_position_L = pos_l
                pot_size = round(pot_size + amount, 2)
                
                # 判定动作类型
                action_type = 'blind'
                is_legal_raise = True
                
                if amount >= 2:
                    # 检查是否为盲抓 (2的幂次方)
                    is_straddle_action = (int(amount) & (int(amount) - 1)) == 0
                    if is_straddle_action:
                        action_type = ActionType.STRADDLE.value
                    else:
                        action_type = ActionType.RAISE.value
                    
                    if stack == 0:
                        action_type = ActionType.ALL_IN.value
                        min_raise_amount, _, _ = get_min_raise_amount(action_history, RoundFlag.PRE_FLOP.value)
                        is_legal_raise = (amount >= min_raise_amount)
                
                action = PokerActionHistory(
                    street=RoundFlag.PRE_FLOP.value,
                    position=pos_flag,
                    action=action_type,
                    amount=amount,
                    stack=stack,
                    pot_size=pot_size,
                    is_legal_raise=is_legal_raise
                )
                action_history.append(action)
            
            # 直接跳过后面的标准处理逻辑
        else:
            ## 3. 标准处理逻辑 (原有的盲注 -> 落盲 -> 盲抓 三步走)
            for position_action in position_action_seq:
                if position_action in active_players_position_flag:
                # 获取玩家索引
                    player_index = active_players_position_flag.index(position_action)
                    position_l = active_players_l[player_index]
                    stack = active_player_stacks[player_index]
                # 根据位置和下注情况确定action类型和金额
                # 优先使用默认值
                    if position_action == 'SB':
                        blind_amount = game.small_blind
                    elif position_action == 'BB':
                        blind_amount = game.big_blind
                    else:
                        continue

                # # TODO：REMOVE 如果底池不是标准大小，尝试使用OCR识别到的下注金额
                # if pot > game.standard_pot and len(active_player_bets) > 0:
                #     active_player_bet = active_player_bets[player_index]
                #     # 只有识别到有效值时才覆盖默认值
                #     if active_player_bet is not None and active_player_bet > 0:
                #         blind_amount = active_player_bet



                # 更新最后下注玩家位置
                    game.last_bet_player_position_L = position_l
                # 更新底池大小
                    pot_size += blind_amount
                # 添加动作历史
                    action = PokerActionHistory(
                        street=RoundFlag.PRE_FLOP.value,
                        position=position_action,
                        action='blind',
                        amount=blind_amount,
                        stack=stack,
                        pot_size=pot_size
                    )
                    action_history.append(action)

            ## 处理落盲，底池大于1.5且至少有一个玩家落盲1BB下注
            if pot > game.standard_pot and len(active_player_bets) > 0:
                for position_action in position_action_seq:
                    if position_action in active_players_position_flag and position_action not in ['SB', 'BB']:
                        # 获取玩家索引
                        player_index = active_players_position_flag.index(position_action)
                        position_l = active_players_l[player_index]
                        stack = active_player_stacks[player_index]
                        # 根据位置和下注情况确定action类型和金额
                        blind_amount = active_player_bets[player_index]
                        if blind_amount and blind_amount == 1 and position_action:
                            # 更新最后下注玩家位置
                            game.last_bet_player_position_L = position_l
                            # 更新底池大小
                            pot_size = round(pot_size + blind_amount, 2)
                            # 添加动作历史
                            action = PokerActionHistory(
                                street=RoundFlag.PRE_FLOP.value,
                                position=position_action,
                                action='blind',
                                amount=blind_amount,
                                stack=stack,
                                pot_size=pot_size
                            )
                            action_history.append(action)
            ## 处理盲抓
            if pot > (game.standard_pot + 1) and len(active_player_bets) > 0:
                for position_action in position_action_seq:
                    if position_action in active_players_position_flag:
                        # 获取玩家索引
                        player_index = active_players_position_flag.index(position_action)
                        position_l = active_players_l[player_index]
                        stack = active_player_stacks[player_index]
                        # 根据位置和下注情况确定action类型和金额
                        blind_amount = active_player_bets[player_index]
                        if blind_amount and blind_amount >= 2:
                            ## 是否是盲抓，2的幂等
                            is_straddle_action = 1 < blind_amount == int(blind_amount) and (
                                    int(blind_amount) & (int(blind_amount) - 1)) == 0
                            # 统一处理动作类型判断
                            if stack == 0:
                                action_type = ActionType.ALL_IN.value
                                # all_in 判断当前加注额是否满足最小加注额
                                min_raise_amount, _, _ = get_min_raise_amount(action_history, RoundFlag.PRE_FLOP.value)
                                is_legal_raise = (blind_amount >= min_raise_amount)
                            elif is_straddle_action:
                                action_type = ActionType.STRADDLE.value
                                # straddle 由 GG 平台保证是合法加注
                                is_legal_raise = True
                            else:
                                action_type = ActionType.RAISE.value
                                # raise 默认是合法加注，后续可通过 get_min_raise_amount 验证
                                is_legal_raise = True
                        else:
                            continue

                        # 更新最后下注玩家位置
                        game.last_bet_player_position_L = position_l

                        # 更新底池大小
                        pot_size = round(pot_size + blind_amount, 2)

                        # 添加动作历史
                        action = PokerActionHistory(
                            street=RoundFlag.PRE_FLOP.value,
                            position=position_action,
                            action=action_type,
                            amount=blind_amount,
                            stack=stack,
                            pot_size=pot_size,
                            is_legal_raise=is_legal_raise
                        )
                        action_history.append(action)

        ## added by wans 2025-05-10
        action_history = classify_allin_actions(action_history, game.get_active_players_position_flag())
        action_history = restore_call_amounts(action_history)

        pot_odds = get_pot_odds(current_street=RoundFlag.PRE_FLOP.value,
                                current_action_player=game.get_hero_player_position_flag(),
                                active_players=game.get_active_players_position_flag(),
                                active_player_stacks=game.get_active_player_stacks(),
                                action_history=action_history)
        hero_player = game.get_hero_player()
        hero_player['pot_odds'] = pot_odds

        n_bet = get_n_bet(current_street=RoundFlag.PRE_FLOP.value, action_history=action_history)
        hero_player['n_bet'] = n_bet
        preflop_n_bet = get_n_bet('preflop', action_history)
        preflop_aggressor = get_preflop_aggressor(action_history)

        # 获取行动历史中，最后一个加注者，加注增量相对于之前底池大小（Call平后）的比率
        bet_size = get_bet_size(action_history, current_street=RoundFlag.PRE_FLOP.value)

        self._fill_player_total_bet(game, action_history)
        action_history = adjust_call_amounts(action_history)
        ## 填充bet_amount
        self._fill_player_bet_amount(game, action_history)
        self._fill_player_init_chips(game, action_history)

        action_history = unify_allin_actions(action_history, game.get_active_players_position_flag())
        # 更新游戏的动作历史
        game.update_action_history(action_history)

        # 转换action_history为flow_data
        flow_data = self._convert_action_history_to_flow_data(game)

        action_history_detail = {
            'active_players': game.get_active_players_position_flag(),
            'current_action_player_flag': game.get_current_action_player_flag(),
            'hero_player_position_flag': game.get_hero_player_position_flag(),
            'current_round_flag': game.get_street_name(),
            'old_active_player_stacks': game.get_active_player_stacks(prev=True),
            'new_active_player_stacks': game.get_active_player_stacks(prev=False),
            'action_history': [action.to_dict() for action in game.get_action_history(prev=True)],
            'update_action_history': [action.to_dict() for action in action_history],
            'n_bet': n_bet,
            'bet_size': bet_size,
            'preflop_n_bet': preflop_n_bet,
            'preflop_aggressor': preflop_aggressor
        }

        return flow_data, RoundFlag.PRE_FLOP.value, action_history_detail

    def process_flow_data(self, game: GGGame) -> Tuple[List[Dict], str, Dict]:
        """
        处理并生成玩家动作的流程数据

        Returns:
            Tuple[List[Dict], str]: 包含流程数据列表和当前轮次标志的元组
        """
        flow_data = []

        # 有效玩家的新旧后手筹码量变化
        active_players = game.get_active_players_position_flag(prev=True)  ##[SB,BB] 一直不变的
        current_action_player_flag = game.get_current_action_player_flag()  ## SB
        current_round_flag = game.get_street_name()
        if game.has_winner:
            current_round_flag = game.get_next_street_name_on_game_over()
            current_action_player_flag = game.get_first_valid_position_flag()

        old_active_player_stacks = game.get_active_player_stacks(prev=True)
        new_active_player_stacks = game.get_active_player_stacks(prev=False)


        if game.get_pot() == 16:
            pass
        if game.is_street_changed():
            pass

        # 更新行动历史
        action_history, action_other_data = self._deal_update_action_history(game)

        ## 填充total_bet
        self._fill_player_total_bet(game, action_history)
        action_history = adjust_call_amounts(action_history)
        ## 填充bet_amount
        self._fill_player_bet_amount(game, action_history)

        action_history = unify_allin_actions(action_history, game.get_active_players_position_flag())
        game.update_action_history(action_history)

        # 转换action_history为flow_data
        flow_data = self._convert_action_history_to_flow_data(game)

        action_history_detail = {
            'active_players': active_players,
            'current_action_player_flag': current_action_player_flag,
            'hero_player_position_flag': game.get_hero_player_position_flag(),
            'current_round_flag': current_round_flag,
            'old_active_player_stacks': old_active_player_stacks,
            'new_active_player_stacks': new_active_player_stacks,
            'action_history': [action.to_dict() for action in game.get_action_history(prev=True)],
            'update_action_history': [action.to_dict() for action in action_history],
            'n_bet': action_other_data['n_bet'],
            'bet_size': action_other_data['bet_size'],
            'preflop_n_bet': action_other_data['preflop_n_bet'],
            'preflop_aggressor': action_other_data['preflop_aggressor'],
            'is_lslr': action_other_data['is_lslr'],
            'is_rs': action_other_data['is_rs'],
        }

        return flow_data, current_round_flag, action_history_detail

    def calculate_hand_strength(self, hands_json: Dict, public_cards):
        """
        计算玩家的手牌强度
        
        Args:
            hands_json: 包含左右手牌信息的字典，格式如:
                {
                    "left": {"rank": "6", "suit": "D"},
                    "right": {"rank": "3", "suit": "H"}
                }
            public_cards: 公共牌列表,如 ["10H", "TD", "AS"]
            
        Returns:
            float: 手牌强度值，范围0-1，如果计算失败返回0
        """
        # 确保两张牌都存在且有完整信息
        if not hands_json or \
                not hands_json.get('left') or not hands_json.get('right') or \
                not hands_json['left'].get('rank') or not hands_json['right'].get('rank'):
            return 0.0

        try:
            # 构建手牌字符串
            def format_card(card_info):
                rank = card_info['rank'].upper()
                # 处理数字10
                if rank == '10':
                    rank = 'T'

                # 获取并验证花色
                suit = card_info.get('suit', '?').upper()
                if suit not in ['H', 'D', 'C', 'S']:
                    suit = '?'

                return f"{rank}{lower(suit)}"

            left_card = format_card(hands_json['left'])
            right_card = format_card(hands_json['right'])
            hole_cards = f"{left_card}{right_card}"
            hand = [left_card, right_card]

            # 处理公共牌
            formatted_public_cards = []
            for card in public_cards:
                if not card:
                    continue
                # 分离数字和花色
                rank = card[:-1].upper()
                suit = card[-1].upper()

                # 处理数字10
                if rank == '10':
                    rank = 'T'

                # 验证花色
                if suit not in ['H', 'D', 'C', 'S', '?']:
                    continue

                formatted_public_cards.append(f"{rank}{lower(suit)}")

            # 获取公共牌
            # board_cards = Card.parse(' '.join(formatted_public_cards)) if formatted_public_cards else []

            best_hand_name, best_hand_combinations = get_best_handsV2(formatted_public_cards)

            # 检查当前手牌是否在最佳手牌组合中
            # 构建当前手牌的两种可能组合（因为顺序可能不同）
            current_hand_1 = f"{left_card},{right_card}".lower()
            current_hand_2 = f"{right_card},{left_card}".lower()

            # 如果当前手牌在最佳组合中，直接返回1.0
            if best_hand_combinations and (
                    current_hand_1 in [combo.lower() for combo in best_hand_combinations] or 
                    current_hand_2 in [combo.lower() for combo in best_hand_combinations]):
                return 1.0

            # 如果不在最佳组合中，则计算手牌强度
            hand_strength = get_hand_strength(formatted_public_cards, hand)

            return float(hand_strength)

        except Exception as e:
            self.logger.error(f"计算hand strength出错: {str(e)}")
            return 0.0

    def _create_flow_data_entry_by_action(self, game: GGGame, player: Dict, action: PokerActionHistory) -> Dict:
        """Create flow data entry for a player action"""
        # Get basic data
        game_id = game.game_id
        position = player.get('position')
        position_flag = action.position
        user_name = action.position
        action_amount = action.amount
        ## 在使用之前，通过 bet_amount = get_last_amount(action_history, current_street, position_flag)
        bet_amount = player.get('bet_amount', 0)
        ## 在使用之前，通过 total_bet = get_last_amount(action_history, current_street, position_flag)
        total_bet = player.get('total_bet', 0)
        if action.action=='blind' and bet_amount != action_amount:
            bet_amount = action_amount
            total_bet = action_amount

        stack = action.stack  ## 剩余筹码
        pot_size = action.pot_size
        round_flag = action.street
        action_type = action.action
        original_action_type = action.original_action
        is_legal_raise = action.is_legal_raise

        is_dealer = position_flag == 'BTN'

        # Create timestamp
        current_time = datetime.now()

        # Create unique hash key
        hash_data = {
            'game_id': game_id,  # Add game_id to hash data
            'position': position,
            'action_amount': str(action_amount),
            'bet_amount': str(bet_amount) if bet_amount else None,
            'remain_amount': stack,
            'round_flag': round_flag,
            'action_type': action_type
        }
        hash_str = json.dumps(hash_data, sort_keys=True)
        unique_hash = hashlib.sha256(hash_str.encode('utf-8')).hexdigest()

        return {
            'position': position,
            'position_flag': position_flag,
            'action_type': action_type,
            'original_action_type': original_action_type,
            'is_legal_raise': is_legal_raise,
            'action_amount': str(action_amount),
            'bet_amount': str(bet_amount) if bet_amount else None,
            'total_bet': str(total_bet),
            'remain_amount': stack,
            'chips': stack,
            'stack': stack,
            'user_name': user_name,
            'amount_unit': 'BB',
            'is_dealer': is_dealer,
            'fixed_card_position': position,
            # 'user_cards': {},  # Can be updated if needed
            'public_cards': game.get_community_cards(),  # Will be updated in save_game_state
            'pot': str(pot_size),  # Will be updated in save_game_state
            'round_flag': round_flag,
            'remark': '',
            # 'batch_num': '',  # Will be updated in save_game_state
            'screenshot_timestamp': current_time.isoformat(),
            'ocr_timestamp': current_time.isoformat(),
            'order_num': 1,
            'is_last': True,
            'unique_hash_key': unique_hash
        }

    def is_duplicate_image(self, game: GGGame) -> Tuple[
        bool, Optional[str]]:
        is_pot_size_changed = game.is_pot_size_changed()
        is_hero_turn = game.is_hero_turn()
        is_street_changed = game.is_street_changed()

        is_duplicate_conditions = not is_pot_size_changed and not is_street_changed and not is_hero_turn
        if is_duplicate_conditions:
            if not game.has_winner:
                # 普通情况：直接判定为重复图片
                self.logger.info(f"【无效数据】Duplicate image detected")
                return True, f"【无效加注图片】底池变化：{is_pot_size_changed}, Hero变化：{is_hero_turn}, 街变化：{is_street_changed}"
            else:
                # 有赢家情况：只有第二次及以后才跳过
                if game.winner_detected_count > 1:  # 已经检测过至少一次赢家
                    self.logger.info(f"【无效数据】Duplicate image detected，赢家检测次数: {game.winner_detected_count}")
                    return True, f"【无效加注图片】底池变化：{is_pot_size_changed}, Hero变化：{is_hero_turn}, 街变化：{is_street_changed}"

        return False, None

    def is_duplicate_data(self, game: GGGame) -> Tuple[bool, Optional[str]]:
        invalid_reason = "重复的的游戏数据"

        ## 更新数据hashcode，
        pot_size = game.get_last_action_pot_size()
        game_id = game.game_id  # true
        hero_turn = game.is_hero_turn()  # true
        action_history = game.get_action_history()  # [{action: "fold", amount: 0, position: "BB", pot_size: 7.5, stack: 102.5, street: "preflop"}]
        current_street_name = game.get_street_name()  # preflop
        prev_game_unique_hash_result = game.unique_hash_result

        hash_data = {
            'game_id': game_id,  # Add game_id to hash data
            'pot_size': pot_size,
            'action_history_count': len(action_history),
            'hero_turn': hero_turn,
            'round_flag': current_street_name,
        }
        hash_str = json.dumps(hash_data, sort_keys=True)
        new_unique_hash = hashlib.sha256(hash_str.encode('utf-8')).hexdigest()
        if prev_game_unique_hash_result == new_unique_hash:
            self.logger.info(f"【无效数据】Duplicate data detected")
            return True, invalid_reason

        game.update_unique_hash_result(new_unique_hash)

        return False, None

    def precheck_image(self, game: GGGame) -> Tuple[bool, Optional[str]]:
        """
        图片预检查功能，在处理图片前检查数据是否有效
        
        Args:
            players: 玩家数据列表
            current_dealer: 当前庄家位置
            has_win_results: 赢家检测结果
            
        Returns:
            Tuple[bool, Optional[str]]: (is_invalid, reason)
                - is_invalid: True表示图片无效，False表示有效
                - reason: 无效原因，如果有效则为None
        """
        result_json = game.ocr_result
        current_dealer = result_json['current_dealer']
        new_active_players_l = result_json['active_players_L'] ## ['L2', 'L3']
        pot = result_json['pot']

        # 检查庄家是否存在
        # if not current_dealer:
        #     return True, "找不到具体Button按钮"
        if len(new_active_players_l) == 0:
            return True, "找不到有效玩家"
        if pot is None:
            return True, "找不到有效底池"
        return False, None

    def _update_hero_allow_action(self, players, existing_hero_player: Optional[Dict],
                                  bet_button_results: Optional[Dict]) -> None:
        """更新英雄玩家的可执行动作
        
        Args:
            players: 所有玩家列表
            existing_hero_player: 已存在的英雄玩家数据
            bet_button_results: 下注按钮识别结果
        """
        # 初始化allow_action字典
        allow_action = {
            'can_check_or_call': False,
            'can_fold': False,
            'can_raise': False,
            'raise_min_bet': None,
            'check_or_call_bet': None
        }

        # 找到英雄玩家
        hero_player = find_player_by_attribute(players, 'position', 'player-bottom-center')
        if not hero_player:
            return

        # 如果英雄玩家需要下注(has_bet为True)，则使用按钮识别结果更新动作
        if hero_player.get('has_bet'):
            if bet_button_results:
                allow_action.update({
                    'can_fold': bet_button_results.get('can_fold', False),
                    'can_check_or_call': bet_button_results.get('can_check_or_call', False),
                    'can_raise': bet_button_results.get('can_raise', False),
                    'raise_min_bet': bet_button_results.get('raise_min_bet'),
                    'check_or_call_bet': bet_button_results.get('check_or_call_bet')
                })

                # 如果可以跟注或加注，就可以弃牌
                # allow_action['can_fold'] = allow_action['can_check_or_call'] or allow_action['can_raise']

                ## 计算最小加注额度
                hero_total_bet = hero_player.get('total_bet', 0) or 0

                # 找出所有玩家中最大的total_bet
                max_total_bet = 0
                for player in players:
                    if not player.get('is_r') and player.get('position') != 'player-bottom-center':  # 跳过空位
                        player_total_bet = player.get('total_bet', 0) or 0
                        max_total_bet = max(max_total_bet, player_total_bet)

                # 计算需要跟注的金额
                ## 识别出来的和自己计算的check_or_call_bet，对比一下，打印日志
                # if allow_action['check_or_call_bet'] != max_total_bet - hero_total_bet:
                #     self.logger.info(
                #         f"【waring】check_or_call_bet不一致: {allow_action['check_or_call_bet']} vs {max_total_bet - hero_total_bet}")
                # check_or_call_bet = max_total_bet - hero_total_bet
                # allow_action['check_or_call_bet'] = check_or_call_bet

        # 更新hero玩家的allow_action
        hero_player['allow_action'] = allow_action

    # 不进行adjust_call_amounts之前，得到的是total_bet
    def _fill_player_total_bet(self, game: GGGame, action_history: List[PokerActionHistory]):
        players = game.get_players()
        active_players = game.get_active_players_position_flag()
        current_street = game.get_street_name()
        for position_flag in active_players:
            total_bet = get_last_amount(action_history, current_street, position_flag)
            # print('total_bet', current_street, position_flag, total_bet)
            find_player_by_attribute(players, 'position_flag', position_flag)['total_bet'] = total_bet
        ## 计算英雄玩家总bet
        hero_total_bet = 0
        hero_total_bet_list = []
        hero_player = find_player_by_attribute(players, 'position', 'player-bottom-center')
        hero_position_flag = hero_player.get('position_flag')
        if len(action_history)==9:
            pass
        for street in RoundFlag:
            street_name = street.value
            hero_bet = get_last_total_bet_amount(action_history, street_name, hero_position_flag)
            if hero_bet is not None:
                hero_total_bet += hero_bet
                hero_total_bet_list.append(hero_bet)
                
        hero_player['hero_total_bet'] = hero_total_bet
        hero_player['hero_total_bet_list'] = hero_total_bet_list

    # 进行adjust_call_amounts之后，得到的是bet_amount
    def _fill_player_bet_amount(self, game: GGGame, action_history: List[PokerActionHistory]):
        players = game.get_players()
        active_players = game.get_active_players_position_flag()
        current_street = game.get_street_name()
        for position_flag in active_players:
            bet_amount = get_last_amount(action_history, current_street, position_flag)
            # print('bet_amount', current_street, position_flag,bet_amount)
            find_player_by_attribute(players, 'position_flag', position_flag)['bet_amount'] = bet_amount

    def _fill_player_init_chips(self, game: GGGame, action_history: List[PokerActionHistory]):
        """
        通过action_history重新计算玩家的初始筹码
        
        Args:
            game: GGGame实例
            action_history: 动作历史记录列表
        """
        players = game.get_players()
        
        # 创建一个字典来存储每个位置的玩家总投入筹码
        position_total_amount = {}
        
        # 遍历action_history，累计每个位置的玩家投入的筹码
        for action in action_history:
            position = action.position
            amount = action.amount
            stack = action.stack
            
            if position not in position_total_amount:
                position_total_amount[position] = {
                    'total_amount': amount,
                    'stack': stack
                }
            else:
                position_total_amount[position]['total_amount'] += amount
        
        # 更新每个玩家的init_chips
        for player in players:
            position_flag = player.get('position_flag')
            if position_flag in position_total_amount:
                player_data = position_total_amount[position_flag]
                init_chips = player_data['stack'] + player_data['total_amount']
                player['init_chips'] = init_chips

    def update_active_player_stacks(self, active_players, old_active_player_stacks_temp, old_action_history, new_action_history):
        """
        直接更新活跃玩家的筹码数量，根据新增的动作历史
        
        Args:
            active_players: 活跃玩家位置标识列表，如 ['SB', 'BB', 'UTG', 'MP', 'CO', 'BTN']
            old_active_player_stacks_temp: 需要更新的玩家筹码数量列表
            old_action_history: 旧的动作历史
            new_action_history: 新的动作历史
        """
        # 找出新增的动作
        old_actions_count = len(old_action_history)
        new_actions_count = len(new_action_history)
        
        # 如果没有新增动作，直接返回
        if new_actions_count <= old_actions_count:
            return
        
        # 获取新增的动作
        new_actions = new_action_history[old_actions_count:new_actions_count]
        
        # 需要更新筹码的动作类型
        action_types_to_update = ['call', 'raise', 'legal allin', 'illegal allin']
        
        # 处理每个新增动作
        for action in new_actions:
            if action.action in action_types_to_update:
                # 找到对应玩家在active_players中的索引
                if action.position in active_players:
                    player_index = active_players.index(action.position)
                    
                    # 直接使用action中的stack值
                    if player_index < len(old_active_player_stacks_temp):
                        old_active_player_stacks_temp[player_index] = action.stack

    def _deal_update_action_history(self, game: GGGame):
        active_players = game.get_active_players_position_flag(prev=True)  ##[SB,BB] 一直不变的

        old_active_player_stacks = game.get_active_player_stacks(prev=True)
        new_active_player_stacks = game.get_active_player_stacks(prev=False)

        old_active_player_stacks_temp = copy(old_active_player_stacks)

        is_pot_size_changed = game.is_pot_size_changed()
        is_hero_turn = game.is_hero_turn()
        is_street_changed = game.is_street_changed()




        action_history = game.get_action_history(prev=True)

        action_history = classify_allin_actions(action_history, game.get_active_players_position_flag())
        action_history = restore_call_amounts(action_history)
        old_action_history = copy(action_history)

        current_round_flag = None

        if is_hero_turn and is_pot_size_changed and is_street_changed:
            if game.has_winner:
                current_round_flag = game.get_next_street_name_on_game_over()
            else:
                current_round_flag = game.get_street_name()
            current_action_player_flag = game.get_hero_player_position_flag()

            update_action_history(
                action_history=action_history,
                current_street=current_round_flag,
                current_action_player=current_action_player_flag,
                active_players=active_players,
                old_active_player_stacks=old_active_player_stacks_temp,
                new_active_player_stacks=new_active_player_stacks
            )
            # old_active_player_stacks_temp = new_active_player_stacks

            self.update_active_player_stacks(
                active_players=active_players,
                old_active_player_stacks_temp=old_active_player_stacks_temp,
                old_action_history=old_action_history,
                new_action_history=action_history
            )
        else:
            if is_pot_size_changed:

                if game.has_winner:
                    current_round_flag = game.get_next_street_name_on_game_over()
                    current_action_player_flag = game.get_first_valid_position_flag()
                else:
                    current_action_player_flag = game.get_next_position_flag()
                    if is_street_changed:
                        current_round_flag = game.get_street_name(prev=True)
                    else:
                        current_round_flag = game.get_street_name()
                # active_players = ['SB', 'BB', 'UTG', 'MP', 'CO', 'BTN']
                # current_action_player = 'BB'
                # new_active_player_stacks = [48.5, 93.5, 100, 30, 101.5, 29]
                # old_active_player_stacks = [48.5, 101.5, 100, 30, 107.5, 29]

                # 计算有多少个玩家筹码发生了变化
                changed_players_count = 0
                for i in range(len(active_players)):
                    if D(old_active_player_stacks_temp[i]) != D(new_active_player_stacks[i]):
                        changed_players_count += 1

                # 仅在没有街变化且同时出现两个以上筹码变动时，才走拆分逻辑；否则走原有逻辑以保持稳定
                if not is_street_changed and changed_players_count >= 2:
                    # --- 拆分处理逻辑：逐个处理行动玩家，确保筹码变化与动作一一对应 ---
                    while True:
                        players_to_act = get_players_to_act(action_history, active_players, current_round_flag)
                        if not players_to_act:
                            break

                        # 检查当前待行动玩家是否实际发生了动作
                        p_to_process = players_to_act[0]
                        p_idx = active_players.index(p_to_process)
                        bet_t = D(get_player_last_bet_amount(action_history, p_to_process, current_round_flag))
                        # 计算总变化是否为0
                        # has_move = (D(old_active_player_stacks_temp[p_idx]) + bet_t - D(new_active_player_stacks[p_idx]) != 0)
                        has_move = (D(old_active_player_stacks_temp[p_idx]) != D(new_active_player_stacks[p_idx]))

                        # 终止条件1：到达了OCR确定的当前玩家，且该玩家在该帧尚未产生新动作
                        if p_to_process == current_action_player_flag and not has_move:
                            break
                        # 终止条件2:如果当前玩家是hero，并且需要行动
                        if game.is_hero_turn() and p_to_process == game.get_hero_position_flag():
                            break

                        # 确定本次 update_action_history 的停止位置（只处理第一个待行动玩家）
                        next_p_stop = players_to_act[1] if len(players_to_act) > 1 else "END_OF_SEQUENCE"
                        prev_action_count = len(action_history)
                        if next_p_stop=='END_OF_SEQUENCE':
                            pass
                        update_action_history(
                            action_history=action_history,
                            current_street=current_round_flag,
                            current_action_player=next_p_stop,
                            active_players=active_players,
                            old_active_player_stacks=old_active_player_stacks_temp,
                            new_active_player_stacks=new_active_player_stacks
                        )

                        # 立即根据最新产生的动作更新局部筹码快照
                        self.update_active_player_stacks(
                            active_players=active_players,
                            old_active_player_stacks_temp=old_active_player_stacks_temp,
                            old_action_history=old_action_history,
                            new_action_history=action_history
                        )
                        old_action_history = copy(action_history)

                        # 如果未产生任何新动作，强行退出以避免可能的死循环
                        if len(action_history) == prev_action_count:
                            break
                    # --- 结束拆分处理 ---
                else:
                    # 原有逻辑
                    update_action_history(
                        action_history=action_history,
                        current_street=current_round_flag,
                        current_action_player=current_action_player_flag,
                        active_players=active_players,
                        old_active_player_stacks=old_active_player_stacks_temp,
                        new_active_player_stacks=new_active_player_stacks
                    )

                    self.update_active_player_stacks(
                        active_players=active_players,
                        old_active_player_stacks_temp=old_active_player_stacks_temp,
                        old_action_history=old_action_history,
                        new_action_history=action_history
                    )
                    old_action_history = copy(action_history)

            if is_street_changed:
                if game.has_winner:
                    current_round_flag = game.get_next_street_name_on_game_over()
                    current_action_player_flag = game.get_first_valid_position_flag()
                else:
                    current_round_flag = game.get_street_name()
                    current_action_player_flag = game.get_first_valid_position_flag()

                update_action_history(
                    action_history=action_history,
                    current_street=current_round_flag,
                    current_action_player=current_action_player_flag,
                    active_players=active_players,
                    old_active_player_stacks=old_active_player_stacks_temp,
                    new_active_player_stacks=new_active_player_stacks
                )
                # old_active_player_stacks_temp = new_active_player_stacks

                self.update_active_player_stacks(
                    active_players=active_players,
                    old_active_player_stacks_temp=old_active_player_stacks_temp,
                    old_action_history=old_action_history,
                    new_action_history=action_history
                )
                # old_action_history = copy(action_history)

        if is_hero_turn:
            if game.has_winner: ## 不会出现这个情况
                current_round_flag = game.get_next_street_name_on_game_over()
                current_action_player_flag = game.get_first_valid_position_flag()
            else:
                current_round_flag = game.get_street_name()
                current_action_player_flag = game.get_hero_player_position_flag()

            update_action_history(
                action_history=action_history,
                current_street=current_round_flag,
                current_action_player=current_action_player_flag,
                active_players=active_players,
                old_active_player_stacks=old_active_player_stacks_temp,
                new_active_player_stacks=new_active_player_stacks
            )
            # self.update_active_player_stacks(
            #     active_players=active_players,
            #     old_active_player_stacks_temp=old_active_player_stacks_temp,
            #     old_action_history=old_action_history,
            #     new_action_history=action_history
            # )
        if not is_pot_size_changed and not is_street_changed and not is_hero_turn and game.has_winner:
            current_round_flag = game.get_next_street_name_on_game_over()
            current_action_player_flag = game.get_first_valid_position_flag()
            update_action_history(
                action_history=action_history,
                current_street=current_round_flag,
                current_action_player=current_action_player_flag,
                active_players=active_players,
                old_active_player_stacks=old_active_player_stacks_temp,
                new_active_player_stacks=new_active_player_stacks
            )

        pot_odds = get_pot_odds(current_street=current_round_flag,
                                current_action_player=game.get_hero_player_position_flag(),
                                active_players=active_players,
                                active_player_stacks=new_active_player_stacks,
                                action_history=action_history)
        hero_player = game.get_hero_player()
        hero_player['pot_odds'] = pot_odds

        n_bet = get_n_bet(current_street=current_round_flag, action_history=action_history)
        hero_player['n_bet'] = n_bet

        # 获取给定位置玩家在给定街是否是最后加注者
        previous_street = game.get_previous_street()
        is_lslr = None
        is_rs = None
        if game.get_street_name() != 'preflop':
            is_lslr = is_last_raiser(action_history, game.get_hero_position_flag(), previous_street)
            is_rs = is_raised_street(action_history, previous_street)

        # 获取行动历史中，最后一个加注者，加注增量相对于之前底池大小（Call平后）的比率
        bet_size = get_bet_size(action_history, current_street=current_round_flag)
        preflop_n_bet = get_n_bet('preflop', action_history)
        preflop_aggressor = get_preflop_aggressor(action_history)

        action_other_data = {
            'n_bet': n_bet,
            'bet_size': bet_size,
            'preflop_n_bet': preflop_n_bet,
            'preflop_aggressor': preflop_aggressor,
            'is_lslr':is_lslr,
            'is_rs':is_rs
        }

        return action_history, action_other_data

    ## 预检查图片是否正常
    def precheck_normal_image(self, game):
        result_json = game.ocr_result

        if game.is_hero_turn():
            action_history = game.get_action_history()
            fold_players_position_flag = get_folded_players(action_history)  # 例如 ['SB', 'BB']

            # 固定映射
            active_players_position_flag = game.state.active_players_position_flag  # 例如 ['SB', 'BB', 'UTG', 'BTN']
            active_players_l = game.active_players_L  # 例如 ['L2', 'L3', 'L4', 'L5']
            new_active_players_l = result_json['active_players_L']  # 新识别的 ['L2', 'L3']

            # 建立Lx到flag的映射
            l_to_flag = {l: flag for l, flag in zip(active_players_l, active_players_position_flag)}

            # 检查新识别的Lx是否有fold掉的flag
            for l in new_active_players_l:
                flag = l_to_flag.get(l)
                if flag in fold_players_position_flag:
                    raise InvalidCalculationException(f"当前活动玩家中存在已经弃牌的玩家:  {flag}({l})")
