import contextlib
import os
import shutil
import threading
import time
from copy import copy
from typing import Dict, Optional, Union, List

from recognition.common.enum_common import RoundFlag
from recognition.common.protocols import GameProtocol
from recognition.common.stake_level import StakeLevel

from recognition.config.data_loader import DEFAULT_TABLE_SWITCH_CONDITIONS
from recognition.context.context import context
from recognition.gg.holem.game_state import GGGameState
from recognition.gg.game_status import GameStatus
from recognition.gg.models.player import Player
from recognition.db.services.game_log_service import GameLogService
from recognition.db.services.game_service import GameService
from recognition.ocr.card_util import is_valid_card
from recognition.util.card_util import determine_round_flag
from recognition.gg.holem.community_cards_util import get_relative_positions
from recognition.gg.holem.poker_action_history_util import PokerActionHistory, position_action_seq, get_next_action_sequence
from recognition.util.global_var_manager import get_global_var_manager
from recognition.util.player_util import find_player_by_attribute
from recognition.util.logger import setup_logger

# GG模式下的游戏实例，支持可配置的线程安全操作


class GGGame(GameProtocol):
    """GG模式下的游戏实例，支持可配置的线程安全操作"""

    def __init__(self, players: list, game_config: dict):
        # 锁机制配置
        self._thread_safety = False  # 默认关闭线程安全
        self._lock = threading.Lock()  # 保留锁对象
        self.logger = setup_logger(__name__)  # 使用新的日志配置

        # 全局变量管理器
        self.global_var_manager = get_global_var_manager()

        # 初始化游戏状态
        self.debug = False
        self.game_id = None
        self.game_type = game_config.get('game_type', '..')

        level_str = game_config.get('game_stake_level', StakeLevel.SIX_MAX_001_002.level_str)
        stake_level = StakeLevel.get_by_level_str(level_str)
        if not stake_level:
            raise ValueError(f"Invalid stake level: {level_str}")

        self.game_stake_level = level_str
        self.small_blind = stake_level.small_blind
        self.big_blind = stake_level.big_blind
        self.small_blind_stake = stake_level.small_blind_stake
        self.big_blind_stake = stake_level.big_blind_stake
        self.standard_pot = stake_level.standard_pot


        self.state: GGGameState = GGGameState(
            game_name=game_config.get('game_name', 'GG-Game'),
            table_name=game_config.get('table_name', 'GG-Table'),
            session_id=game_config.get('session_id'),
            create_by=game_config.get('create_by'),
            trace_alias=game_config.get('trace_alias'),
            trace_id=game_config.get('trace_id'),
            players=players
        )
        self.trace_id = game_config.get('trace_id')
        self.gg_nickname = game_config.get('gg_nickname')
        self.trace_alias = game_config.get('trace_alias')
        self.active_players_L = []
        self.active_player_bets = []
        self.button_position_L = None

        # 初始化前一个状态为None
        self._previous_state = None

        self.game_config = game_config
        self.game_service = GameService()
        self.game_log_service = GameLogService()  # 添加游戏日志服务

        self.game_status = GameStatus.WAITING

        self.ocr_result = None
        self.cropped_files = None
        self.has_i_back = False
        self.last_bet_player_position_flag = None
        self.last_bet_player_position_L = None
        self.recognition_complete = False  # 修改为布尔类型
        self.new_game = False  # 修改为布尔类型
        self.hero_action_count = 0  # Hero 本局行动回合计数

        # 完整的hero手牌json
        self.complete_hero_hands_json: Dict = {}
        self.complete_hero_hands_cards: List[str] = []
        self.base_file_path = None
        self.has_invalid_cards = None
        self.has_winner = False
        self.winner_detected_count = 0

        # 唯一
        self.unique_hash_result = None
        self.pre_flop_change_to_flop = False
        self.flop_change_to_turn = False

        # 新的控制逻辑变量
        self.switch_table = False              # 控制接口调用
        self.switch_table_checked = False      # 辅助接口调用，防止重复勾选
        self.need_ocr_window_title = True      # 识别开关，默认为True
        self.need_ocr_waiting_blinds = True    # 识别开关，默认为True
        self.need_cancel_waiting_blinds = False # 调用取消开关

        self.window_title = None  # 窗口标题

        # 同一桌游戏局数计数器，默认为1
        self.games_count_on_table = 1
        # 与伙伴玩家同一桌游戏局数计数器，默认为0
        self.games_count_on_table_without_partner= 0

        # 时间跟踪：记录在同一桌的开始时间
        self.table_start_time = time.time()

        self.gang_players = {}

        # 缓存上一次的window_title，用于处理换桌
        self.prev_window_title = None
        # Redis连接，由Handler注入
        self.redis = None
        # 同伴映射关系: {position_l: trace_id}  (注意：使用固定的 position_l 作为 Key)
        self.partner_mapping = {}

        self.image_need_resend = False

        # 初始化玩家状态
        # self._initialize_players()

    def enable_thread_safety(self, enable: bool = True):
        """动态开启/关闭线程安全模式"""
        self._thread_safety = enable

    @property
    def _lock_context(self) -> Union[threading.Lock, contextlib.nullcontext]:
        """根据模式返回真正的锁或空上下文"""
        return self._lock if self._thread_safety else contextlib.nullcontext()

    def _initialize_players(self):
        """初始化玩家状态（可配置线程安全）"""
        with self._lock_context:
            ocr_result_json = self.ocr_result
            players: List[Dict] = ocr_result_json['players']
            pass

    def clean_previous_state(self):
        ocr_result_json = self.ocr_result
        """重置前一个状态为None（可配置线程安全）"""

        self.update_community_cards([], {})
        self.gang_players = {} ## 伙同玩家
        self.complete_hero_hands_json = {}
        self.complete_hero_hands_cards = []
        self.has_winner = False
        self.winner_detected_count = 0
        self.state.active_players_position_flag = []
        self.state.action_history = []
        self.state.flop_cards = []
        self.state.turn_card = []
        self.state.river_card = []
        self.player_marks = {}
        self.player_color_marks = None

        self.state.game_unique_key = None
        self.partner_mapping = {}

        # 标志：一局中是否已经执行了完整的三合一同伴数据抓取
        self.has_fetched_partner_hands = False

        # 重置 hero 决策 pot 不变检测相关状态
        self.state.hero_turn_pot_sizes = []
        self.state.hero_turn_unchanged_pot_notified = False
        self.state.hero_turn_last_street = None
        # 注意：不重置换桌相关的控制逻辑变量，因为新游戏开始不意味着换桌状态应该被重置
        # 只有在真正换桌成功或者按钮变化时才重置这些状态

        self._previous_state = GGGameState()

    def initialize(self) -> str:
        """
        初始化游戏，创建游戏记录（可配置线程安全）

        Returns:
            str: 游戏ID
        """
        with self._lock_context:
            hands_json = self.state.hands_json

            current_dealer = self.get_current_dealer()

            ## 需要通过ocr_result构造players
            ocr_result_json = self.ocr_result

            self.player_color_marks = ocr_result_json['player_color_marks']

            game_id = self.game_service.add_game_data(
                {'current_dealer': current_dealer, 'num_players': len(self.active_players_L), 'hand_cards': hands_json,
                 'create_by': self.state.create_by, 'game_type': self.game_type, 'trace_alias': self.state.trace_alias,
                 'trace_id': self.state.trace_id, 'game_stake_level': self.game_stake_level,
                 'small_blind': self.small_blind, 'big_blind': self.big_blind,
                 'small_blind_stake': self.small_blind_stake, 'big_blind_stake': self.big_blind_stake,
                 'window_title': self.window_title,'player_marks':self.player_color_marks
                 })
            self.game_id = game_id
            self.state.game_id = game_id
            self.new_game = True
            self.hero_action_count = 0  # 新游戏开始，计数器重置为0

            self.button_position_L = ocr_result_json['button_position_L']  # L3

            self.active_players_L = ocr_result_json['active_players_L']  #
            self.active_player_bets = ocr_result_json['active_player_bets']  # [71, 73, None, 101.5]

            self.complete_hero_hands_json = self.get_hero_hand_json()
            self.complete_hero_hands_cards = self.get_hero_hand_cards()
            self.state.active_player_stacks = ocr_result_json['active_player_stacks']  # [71, 73, None, 101.5]

            ## self.button_position_L 不在active_players_L中 需要补齐active_players_L，注意顺序。
            if self.button_position_L not in self.active_players_L:
                # 先记录button应该插入的位置索引
                button_index = 0
                for i, pos_L in enumerate(self.active_players_L):
                    if self.button_position_L < pos_L:
                        button_index = i
                        break
                    button_index = i + 1
                self.active_players_L.insert(button_index, self.button_position_L)
                # 在对应位置插入button的筹码值
                self.state.active_player_stacks.insert(button_index, 999)
                if len(self.active_player_bets) != len(self.active_players_L):
                    ## 在对应的位置插入button的active_player_bets为None
                    self.active_player_bets.insert(button_index, None)

            active_players_position_flag = get_relative_positions(self.active_players_L, self.button_position_L)

            self.state.active_players_position_flag = active_players_position_flag

            # 固化一局的唯一标识串：按固定顺序 SB、BB、UTG、MP、CO、BTN 拼接 position_flag 和 chips
            position_order = ['SB', 'BB', 'UTG', 'MP', 'CO', 'BTN']
            position_to_chips = {}
            for i, pos_flag in enumerate(self.state.active_players_position_flag):
                if i < len(self.state.active_player_stacks):
                    chips = self.state.active_player_stacks[i]
                    if chips is not None:
                        position_to_chips[pos_flag] = chips

            game_unique_key_parts = []
            for pos in position_order:
                if pos in position_to_chips:
                    game_unique_key_parts.append(f"{pos}_{position_to_chips[pos]}")

            self.state.game_unique_key = "_".join(game_unique_key_parts) if game_unique_key_parts else ""
            self.logger.info(f"[{self.trace_id}] 固化一局唯一标识: {self.state.game_unique_key}")

            self._previous_state = GGGameState()

            # ## 如果没有同伴玩家，那么就进行+1，如果有了同伴玩家，就可以重置为0了
            # if not self.has_partner_player():
            #     self.logger.info("没有找到同桌玩家，数量+1")
            #     self.increment_games_count_on_table_without_partner()
            # else:
            #     self.logger.info("找到同桌玩家，数量重置为0")
            #     self.reset_games_count_on_table_without_partner()

            ## 游戏刚打开的时候需要检查
            # self._check_need_change_table()
            # if ocr_result_json['window_title']:
            #     self.window_title = ocr_result_json['window_title']
            # self.need_ocr_waiting_blinds = False


            return self.state.game_id

    # @monitor_lock_time(0.005)  # 5毫秒阈值
    # def is_game_over(self) -> bool:
    #     """
    #     检查游戏是否结束（可配置线程安全）
    #
    #     Returns:
    #         bool: 游戏是否结束
    #     """
    #     with self._lock_context:
    #         return self.game_status == GameStatus.FINISHED

    def update_game_ocr_result(self, result_json):
        """
        更新游戏OCR结果（可配置线程安全）

        Args:
            result_json: OCR结果
        """
        with (self._lock_context):
            self.ocr_result = result_json

            ## 更新一些实时属性，比如has_i_back
            self.has_i_back = self._check_i_back()
            self.has_invalid_cards = result_json['has_invalid_cards']

            self.has_winner = any(result_json['has_win_results'].values())
            if self.has_winner :
                self.winner_detected_count = self.winner_detected_count + 1



            self.last_bet_player_position_flag = None
            self.last_bet_player_position_L = None

            self.state.current_dealer = result_json['current_dealer']
            self.state.my_turn = result_json['my_turn']

            # 更新 Hero 轮次计时器（需要在 my_turn 更新后调用）
            self.update_hero_turn_timer()

            ## pot
            self.state.pot = result_json['pot']
            self.state.hands_json = result_json['hands_json']
            self.state.hand_cards = result_json['hand_cards']

            ## 缓存cards，并进行有效性校验，如果无效则置空
            self.state.flop_cards = result_json['flop_cards']
            self.state.turn_card = result_json['turn_card']
            self.state.river_card = result_json['river_card']
            self.state.community_cards = result_json['community_cards']
            self.state.community_cards_json = result_json['community_cards_json']
            need_waiting_blinds = result_json['need_waiting_blinds']
            # self.state.active_player_stacks = result_json['active_player_stacks']  # [71, 73, None, 101.5]
            self.state.street_name = self.get_street_name()
            if self.get_street_name() == RoundFlag.FLOP.value and self.get_street_name(True) == RoundFlag.PRE_FLOP.value:
                self.pre_flop_change_to_flop=True
            else:
                self.pre_flop_change_to_flop=False

            if self.get_street_name() == RoundFlag.TURN.value and self.get_street_name(True) == RoundFlag.FLOP.value:
                self.flop_change_to_turn=True
            else:
                self.flop_change_to_turn=False


            # 先检查盲注等待（优先处理，避免被窗口标题变化的状态重置影响）
            current_window_title = result_json.get('window_title')
            if result_json['need_waiting_blinds']: ## 检测到等待盲注文字
                if self.need_ocr_waiting_blinds and not self.need_cancel_waiting_blinds:
                    self.need_ocr_waiting_blinds = False
                    self.need_cancel_waiting_blinds = True

                    log_content = f"【取消盲注等待】换桌成功：检测到盲注等待，准备取消"
                    self.game_log_service.create_log(self.game_id, 'switch_table_waiting_blinds', log_content=log_content,
                                                     log_detail={
                                                         "other_info": {
                                                            'switch_table':  self.switch_table,
                                                            'switch_table_checked': self.switch_table_checked,
                                                            'need_ocr_window_title': self.need_ocr_window_title,
                                                            'need_ocr_waiting_blinds': self.need_ocr_waiting_blinds,
                                                            'need_cancel_waiting_blinds': self.need_cancel_waiting_blinds,
                                                            },
                                                         'ocr_result': self.ocr_result
                                                         },
                                                     trace_id=self.state.trace_alias)

            # 然后检查窗口标题变化
            window_title_changed = current_window_title != self.window_title

            # 检查窗口标题变化，标题变化代表换桌成功（包括首次开游戏）
            if window_title_changed and current_window_title:
                if self.switch_table and self.switch_table_checked:

                    # 重置所有状态
                    self.switch_table = False
                    self.switch_table_checked = False
                    self.need_ocr_window_title = False
                    self.need_ocr_waiting_blinds = True ## 换桌成功，准备监听等待盲注


                    # 场景2：真换桌成功，重置所有状态
                    log_content = f"【换桌成功】准备监听等待盲注,窗口标题变化：上次牌桌：{self.window_title}，当前牌桌：{current_window_title}"
                    self.game_log_service.create_log(self.game_id, 'real_table_change_success',
                                                     log_content=log_content,
                                                     log_detail={
                                                         "other_info": {
                                                            'switch_table':  self.switch_table,
                                                            'switch_table_checked': self.switch_table_checked,
                                                            'need_ocr_window_title': self.need_ocr_window_title,
                                                            'need_ocr_waiting_blinds': self.need_ocr_waiting_blinds,
                                                            'need_cancel_waiting_blinds': self.need_cancel_waiting_blinds,
                                                            },
                                                         'ocr_result': self.ocr_result
                                                         },
                                                     trace_id=self.state.trace_alias)
                    # 重置游戏计数和时间跟踪
                    self.games_count_on_table = 1
                    self.reset_games_count_on_table_without_partner()
                    self.table_start_time = time.time()

                elif not self.switch_table and not self.switch_table_checked:
                    self.need_ocr_window_title = False

                    # 场景1：首次开游戏（从None到xxx），或者正常游戏进行中的标题变化
                    log_content = f"【游戏开始】窗口标题变化：上次牌桌：{self.window_title}，当前牌桌：{current_window_title}"
                    self.game_log_service.create_log(self.game_id, 'game_start_title_change', log_content=log_content,
                                                     log_detail={
                                                         "other_info": {
                                                            'switch_table':  self.switch_table,
                                                            'switch_table_checked': self.switch_table_checked,
                                                            'need_ocr_window_title': self.need_ocr_window_title,
                                                            'need_ocr_waiting_blinds': self.need_ocr_waiting_blinds,
                                                            'need_cancel_waiting_blinds': self.need_cancel_waiting_blinds,
                                                            },
                                                         'ocr_result': self.ocr_result
                                                         },
                                                     trace_id=self.state.trace_alias)
                    # 如果是首次设置窗口标题，重置游戏计数和时间跟踪
                    if self.window_title is None:
                        self.games_count_on_table = 1
                        self.reset_games_count_on_table_without_partner()
                        self.table_start_time = time.time()
                # self.window_title = current_window_title
                # ## 需要处理
                # self.button_position_L = None

                if current_window_title is None:
                    pass
                else:
                    self.window_title = current_window_title
                    self.button_position_L = None


    def update_game_cropped_files(self, cropped_files):
        """
        更新游戏截图文件路径（可配置线程安全）

        Args:
            cropped_files: 截图文件路径
        """
        with self._lock_context:
            self.cropped_files = cropped_files

    def _check_i_back(self):
        return self.ocr_result.get('has_i_back', False)

    def save_current_state(self):
        """保存当前状态的快照（可配置线程安全）"""
        with self._lock_context:
            self._previous_state = self.state.clone()

    def get_current_dealer(self, prev: bool = False) -> Optional[str]:
        """
        获取庄家信息

        Args:
            prev: 是否获取上一个状态的庄家，默认为 False 表示获取当前状态

        Returns:
            Optional[str]: 庄家信息，如果状态不存在则返回 None
        """
        with self._lock_context:
            if prev:
                return self._previous_state.current_dealer if self._previous_state else None
            return self.state.current_dealer

    def get_community_cards(self, prev: bool = False) -> Optional[list]:
        """
        获取公共牌信息

        Args:
            prev: 是否获取上一个状态的公共牌，默认为 False 表示获取当前状态

        Returns:
            Optional[List[str]]: 公共牌列表，如果状态不存在则返回 None
        """
        with self._lock_context:
            if prev:
                return self._previous_state.community_cards if self._previous_state else []
            return self.state.community_cards

    def get_pot(self, prev: bool = False) -> Optional[float]:
        """
        获取底池信息

        Args:
            prev: 是否获取上一个状态的底池，默认为 False 表示获取当前状态

        Returns:
            Optional[float]: 底池信息，如果状态不存在则返回 None
        """
        with self._lock_context:
            if prev:
                return self._previous_state.pot if self._previous_state else None
            return self.state.pot

    def get_street_name(self, prev: bool = False) -> str:
        """
        根据公共牌数量获取当前街名

        Args:
            prev: 是否获取上一个状态的街名，默认为 False 表示获取当前状态

        Returns:
            str: 街名，对应 RoundFlag 的值
        """
        with self._lock_context:
            cards = self.get_community_cards(prev=prev)
            return determine_round_flag(cards if cards is not None else [])

    def update_community_cards(self, community_cards, community_cards_json):
        """
        更新公共牌信息

        Args:
            community_cards: 公共牌列表
            community_cards_json: 公共牌JSON
        """
        with self._lock_context:
            self.state.community_cards = community_cards
            self.state.community_cards_json = community_cards_json
            self.state.street_name = self.get_street_name()

    def get_hero_hand_json(self, prev: bool = False):
        """
        获取英雄手牌JSON
        {
                "left": {
                    "rank": "10",
                    "suit": "D"
                },
                "right": {
                    "rank": "9",
                    "suit": "H"
                }
        }

        Args:
            prev: 是否获取上一个状态的英雄手牌JSON，默认为 False 表示获取当前状态

        Returns:
            dict: 英雄手牌JSON
        """
        with self._lock_context:
            if prev:
                return self._previous_state.hands_json if self._previous_state else None
            return self.state.hands_json

    def get_hero_hand_cards(self, prev: bool = False):
        """
        获取英雄手牌

        Args:
            prev: 是否获取上一个状态的英雄手牌，默认为 False 表示获取当前状态

        Returns:
            list: 英雄手牌列表
        """
        with self._lock_context:
            if prev:
                return self._previous_state.hand_cards if self._previous_state else None
            return self.state.hand_cards

    def get_players(self, prev: bool = False):
        """
        获取玩家信息

        Args:
            prev: 是否获取上一个状态的玩家信息，默认为 False 表示获取当前状态

        Returns:
            list: 玩家信息列表
        """
        with self._lock_context:
            if prev:
                return self._previous_state.players if self._previous_state else None
            return self.state.players

    def get_game_type(self):
        """
        获取游戏类型
        """
        with self._lock_context:
            return self.game_type

    def check_game_over(self):
        # 检查是否有赢家来判断游戏是否结束
        with self._lock_context:
            is_end_game = False
            ocr_result = self.ocr_result
            if ocr_result:
                has_win_results = ocr_result.get('has_win_results', {})
                if has_win_results:
                    is_end_game = any(has_win_results.values())
            return is_end_game

    def has_complete_hero_hand_cards(self, prev: bool = False) -> bool:
        """
        检查英雄手牌是否完整

        Args:
            prev: 是否获取上一个状态的英雄手牌，默认为 False 表示获取当前状态

        Returns:
            bool: 英雄手牌是否完整
        """
        with self._lock_context:
            hands_json = self.get_hero_hand_json(prev)
            if not hands_json:
                return False

            return (
                    hands_json.get('left') and hands_json.get('right') and
                    'rank' in hands_json['left'] and hands_json['left']['rank'] is not None and
                    'rank' in hands_json['right'] and hands_json['right']['rank'] is not None and
                    'suit' in hands_json['left'] and hands_json['left']['suit'] is not None and
                    'suit' in hands_json['right'] and hands_json['right']['suit'] is not None
            )

    def get_action_history(self, prev=False):
        """
        获取玩家行动历史

        Args:
            prev: 是否获取上一个状态的玩家行动历史，默认为 False 表示获取当前状态

        Returns:
            list: 玩家行动历史列表
        """
        with self._lock_context:
            if prev:
                action_history = self._previous_state.action_history if self._previous_state else []
            else:
                action_history = self.state.action_history
            return copy(action_history)

    def update_action_history(self, action_history):
        """
        更新玩家行动历史

        Args:
            action_history: 玩家行动历史
        """
        with self._lock_context:
            self.state.action_history = action_history

    def get_active_players_position_flag(self, prev: bool = False):
        """
        获取活跃玩家位置标志

        Args:
            prev: 是否获取上一个状态的活跃玩家位置标志，默认为 False 表示获取当前状态

        Returns:
            list: 活跃玩家位置标志列表
        """
        with self._lock_context:
            position_flags = []
            if prev:
                active_players_position_flag = self._previous_state.active_players_position_flag if self._previous_state else []
            else:
                active_players_position_flag = self.state.active_players_position_flag

            if active_players_position_flag:
                for position_flag in position_action_seq:
                    if position_flag in active_players_position_flag:
                        position_flags.append(position_flag)
            return position_flags

    def get_current_action_player_flag(self):
        """
        获取当前行动玩家

        Returns:
            dict: 当前行动玩家信息
        """
        """
            1、底池变化，获取当前下注玩家的下一个有效位置的玩家
            2、hero行动，当前hero
            3、公共牌发出：第一个行动的有效玩家
        """

        with self._lock_context:
            is_pot_size_changed = self.is_pot_size_changed()
            is_hero_turn = self.is_hero_turn()
            is_street_changed = self.is_street_changed()
            current_action_player_flag = None

            if is_pot_size_changed:
                return self.get_next_position_flag()
            elif is_street_changed:
                return self.get_first_valid_position_flag()
            elif is_hero_turn:
                current_action_player_flag = self.get_hero_player_position_flag()
            return current_action_player_flag

    def get_active_player_stacks(self, prev: bool = False) -> list:
        """
        获取活跃玩家筹码
        """
        with (self._lock_context):
            active_players_position_flag = self.state.active_players_position_flag
            if prev:
                active_player_stacks = self._previous_state.active_player_stacks if self._previous_state else []
            else:
                active_player_stacks = self.state.active_player_stacks
            stacks = []
            ## 因为 active_player_stacks = [72.5, 75, 23.5, 105, 100, 101.5]
            ## 与之配套的 active_players_position_flag = ["CO", "BTN", "SB", "BB", "UTG", "MP"]
            # 是非position_action_seq = ['SB', 'BB', 'UTG', 'MP', 'CO', 'BTN']行动顺序，
            # 所以要active_player_stacks进行重新排序，将顺序放入stacks
            if active_player_stacks:
                for position_flag in position_action_seq:
                    if position_flag in active_players_position_flag:
                        stacks.append(active_player_stacks[active_players_position_flag.index(position_flag)])
            return stacks

    def get_incremental_actions(self) -> List[PokerActionHistory]:
        """
        获取增量的action_history

        Returns:
            List[PokerActionHistory]: 增量的action_history列表
        """
        with self._lock_context:
            current_action_history = self.get_action_history(prev=False)
            previous_action_history = self.get_action_history(prev=True)

            if not current_action_history:
                return []

            # 如果previous_action_history为空，则所有current_action_history都是新的
            if not previous_action_history:
                return current_action_history

            # 找出新增的action
            prev_len = len(previous_action_history)
            return current_action_history[prev_len:]

    def update_players(self, players):
        """
        更新玩家状态

        Args:
            players: 玩家列表
        """
        with self._lock_context:
            self.state.players = players

    def is_hero_turn(self, prev: bool = False):
        with self._lock_context:
            if prev:
                return self._previous_state and self._previous_state.my_turn
            return self.state.my_turn

    def update_hero_turn_timer(self):
        """
        更新 Hero 轮次计时器
        - 当 my_turn 从 False 变为 True 时，记录开始时间
        - 当 my_turn 从 True 变为 False 时，清除计时器
        """
        with self._lock_context:
            current_my_turn = self.state.my_turn
            previous_my_turn = self._previous_state.my_turn if self._previous_state else False

            # 从 False 变为 True，开始计时
            if current_my_turn and not previous_my_turn:
                self.state.hero_turn_start_time = time.time()
                self.state.hero_turn_notified_at = []  # 清空已通知列表
                self.hero_action_count += 1  # 增加本局行动回合计数
                self.logger.debug(f"Hero 开始第 {self.hero_action_count} 次行动，计时开始: {self.state.hero_turn_start_time}")

            # 从 True 变为 False，清除计时
            elif not current_my_turn and previous_my_turn:
                self.state.hero_turn_start_time = None
                self.state.hero_turn_notified_at = []
                self.logger.debug("Hero 行动结束，计时清除")

    def get_hero_player(self, prev: bool = False):
        with self._lock_context:
            if prev:
                return find_player_by_attribute(self._previous_state.players, 'position', 'player-bottom-center')
            return find_player_by_attribute(self.state.players, 'position', 'player-bottom-center')

    def is_street_changed(self):
        with self._lock_context:
            current_street = self.get_street_name()
            previous_street = self.get_street_name(prev=True)
            return current_street != previous_street

    def is_real_hero_changed(self):
        with self._lock_context:
            is_current_hero_turn = self.is_hero_turn()
            is_previous_hero_turn = self.is_hero_turn(True)
            return is_current_hero_turn and not is_previous_hero_turn

    def is_pot_size_changed(self):
        with self._lock_context:
            current_pot = self.get_pot()
            previous_pot = self.get_pot(prev=True)
            return current_pot != previous_pot

    def get_hero_position_flag(self):
        with self._lock_context:
            hero_player = self.get_hero_player()
            return hero_player.get('position_flag')

    def get_hero_position_l(self):
        with self._lock_context:
            hero_player = self.get_hero_player()
            return hero_player.get('position_l')
    def get_next_valid_player(self, current_position_flag) -> Optional[Player]:
        """
        获取下一个有效玩家，该玩家必须持有手牌

        Args:
            current_position_flag: 当前玩家的位置标识，必定在 active_players_position_flag 中

        Returns:
            Optional[Player]: 下一个有效玩家对象，如果没有找到则返回 None
        """
        with self._lock_context:
            # 获取活跃玩家的位置标识列表
            active_flags = self.state.active_players_position_flag
            if not active_flags:
                return None

            # 创建位置标识到玩家的映射
            position_to_player = {
                player.get('position_flag'): player
                for player in self.state.players
                if player.get('position_flag')
            }

            # 找到当前玩家在活跃玩家列表中的索引（current_position_flag 一定在列表中）
            current_index = active_flags.index(current_position_flag)

            # 从当前玩家的下一个位置开始查找
            list_length = len(active_flags)
            start_index = (current_index + 1) % list_length
            current_check_index = start_index

            # 遍历一圈寻找下一个有手牌的玩家
            while current_check_index != current_index:
                flag = active_flags[current_check_index]
                player = position_to_player.get(flag)
                if player and player.get('has_hands', False):
                    return player
                current_check_index = (current_check_index + 1) % list_length

            return None

    def get_first_valid_player(self) -> Optional[Player]:
        """
        从 active_flags 列表的第一个玩家开始，获取第一个持有手牌的有效玩家

        Returns:
            Optional[Player]: 第一个有效玩家对象，如果没有找到则返回 None
        """
        ocr_result_json = self.ocr_result
        players = self.state.players
        new_active_players_l = ocr_result_json.get('active_players_L', {})  # ['L1', 'L2', 'L5','L6']
        active_players_l = self.active_players_L
        active_players_position_flag = self.state.active_players_position_flag
        ## 按照 position_action_seq 顺序，去active_players_position_flag中找到所对应的active_players_l，然后去 new_active_players_l 看是否存在
        next_position_l = None
        for position_flag in position_action_seq:
            if position_flag in active_players_position_flag:
                next_position_l = active_players_l[active_players_position_flag.index(position_flag)]
                if next_position_l in new_active_players_l:
                    break

        current_action_player = next((player for player in players if player.get('position_l') == next_position_l),
                                     None)
        return current_action_player

    def get_base_name(self):
        # ocr_result base_name
        with self._lock_context:
            return self.ocr_result.get('base_name')

    def get_flop_cards(self, prev: bool = False):
        with self._lock_context:
            if prev:
                if not self._previous_state:
                    return []
                return self._previous_state.flop_cards
            return self.state.flop_cards

    def get_turn_card(self, prev: bool = False):
        with self._lock_context:
            if prev:
                if not self._previous_state:
                    return []
                return self._previous_state.turn_card
            return self.state.turn_card

    def get_river_card(self, prev: bool = False):
        with self._lock_context:
            if prev:
                if not self._previous_state:
                    return []
                return self._previous_state.river_card
            return self.state.river_card

    def check_button_changed(self):
        """
        检查按钮是否发生变化

        Returns:
            bool: 按钮是否发生变化
        """
        with self._lock_context:
            current_dealer = self.get_current_dealer()
            if not current_dealer:
                return False
            previous_dealer = self.get_current_dealer(prev=True)
            button_changed = current_dealer != previous_dealer

            return button_changed

    def check_hand_changed(self, new_hands_cards):
        """
        检查手牌是否发生变化

        Args:
            new_hands_cards: 新的手牌列表

        Returns:
            bool: 手牌是否发生变化
        """
        with self._lock_context:
            if not new_hands_cards or len(new_hands_cards) != 2:
                return False
            
            # 内部规范化函数，确保与 is_valid_card 的期望格式一致
            def normalize_card(card):
                if not card or not isinstance(card, str):
                    return None
                c = card.upper()
                if c.startswith('10'):
                    c = 'T' + c[2:]
                return c

            # 校验每张手牌的有效性，使用统一的工具函数
            normalized_new_cards = []
            for card in new_hands_cards:
                c = normalize_card(card)
                if not c or not is_valid_card(c):
                    return False
                normalized_new_cards.append(c)

            # 如果之前没有有效手牌，现在有了，说明换手牌了（新局）
            if not self.complete_hero_hands_cards or len(self.complete_hero_hands_cards) == 0:
                return True
                
            # 比较手牌内容（忽略顺序和大小写）
            normalized_old_cards = []
            for card in self.complete_hero_hands_cards:
                c = normalize_card(card)
                if c: normalized_old_cards.append(c)

            return sorted(normalized_new_cards) != sorted(normalized_old_cards)

    def get_next_street_name(self, prev: bool = False):
        streets = ['preflop', 'flop', 'turn', 'river', 'winner']
        current_street = self.get_street_name(prev)
        try:
            current_index = streets.index(current_street)
            if current_index < len(streets) - 1:
                return streets[current_index + 1]
            else:
                return None
        except ValueError:
            self.logger.error(f"街名 {current_street} 无效")
            return None

    def get_last_action_pot_size(self):
        with self._lock_context:
            last_action = self.state.action_history[-1]
            if not last_action:
                return None
            return last_action.pot_size

    def get_next_street_name_on_game_over(self):
        ## 游戏结束，需要返回历史记录中最后一个action的所在街的下一条街，如果当前街已经是river，那么需要修正成winner
        with self._lock_context:
            street_name = self.state.street_name
            if street_name == 'river':
                return 'winner'
            else:
                # return street_name
                # 游戏结束，需要返回历史记录中最后一个action的所在街的下一条街
                streets = ['preflop', 'flop', 'turn', 'river', 'winner']
                last_action = self.state.action_history[-1] if self.state.action_history else None
                if not last_action:
                    return None

                current_street = last_action.street
                try:
                    current_index = streets.index(current_street)
                    if current_index < len(streets) - 1:
                        return streets[current_index + 1]
                    else:
                        return None
                except ValueError:
                    self.logger.error(f"街名 {current_street} 无效")
                    return None

    def is_button_changed(self, new_button_position_L):
        ## 注意button为none
        if self.button_position_L is None:
            return new_button_position_L is not None
        return self.button_position_L != new_button_position_L

    def get_next_position_l(self, last_bet_player_position_l: str):
        active_players_l = self.active_players_L
        ## 获取 new_active_players_l 的下一个 position_l
        if last_bet_player_position_l is None:
            return active_players_l[0]
        else:
            last_bet_player_position_l_index = active_players_l.index(last_bet_player_position_l)
            return active_players_l[(last_bet_player_position_l_index + 1) % len(active_players_l)]

    def update_unique_hash_result(self, unique_hash_result):
        self.unique_hash_result = unique_hash_result

    def increment_games_count(self):
        """
        增加同一桌游戏局数计数器（可配置线程安全）
        """
        with self._lock_context:
            self.games_count_on_table += 1
            self.logger.info(f"同一桌游戏局数增加到: {self.games_count_on_table}")

    def increment_games_count_on_table_without_partner(self):
        """
        增加与伙伴玩家在同一桌的游戏局数计数器（可配置线程安全）
        """
        with self._lock_context:
            self.games_count_on_table_without_partner += 1
            self.logger.info(f"与伙伴玩家在同一桌的游戏局数增加到: {self.games_count_on_table_without_partner}")

    def get_games_count_on_table(self) -> int:
        """
        获取同一桌游戏局数（可配置线程安全）

        Returns:
            int: 当前在同一桌的游戏局数
        """
        with self._lock_context:
            return self.games_count_on_table

    def get_games_count_on_table_without_partner(self) -> int:
        """
        获取与伙伴玩家在同一桌的游戏局数（可配置线程安全）

        Returns:
            int: 当前与伙伴玩家在同一桌的游戏局数
        """
        with self._lock_context:
            return self.games_count_on_table_without_partner

    def reset_games_count(self):
        """
        重置同一桌游戏局数计数器为1并重置时间跟踪（可配置线程安全）
        """
        with self._lock_context:
            old_count = self.games_count_on_table
            self.games_count_on_table = 1
            # 重置同一桌的开始时间
            self.table_start_time = time.time()
            self.logger.info(f"同一桌游戏局数从 {old_count} 重置为 1，重置开始时间")

    def reset_games_count_on_table_without_partner(self):
        """
        重置与伙伴玩家在同一桌的游戏局数计数器为0（可配置线程安全）
        """
        with self._lock_context:
            old_count = self.games_count_on_table_without_partner
            self.games_count_on_table_without_partner = 0
            self.logger.info(f"与伙伴玩家在同一桌的游戏局数从 {old_count} 重置为 0")

    def get_table_time_minutes(self) -> float:
        """
        获取在同一桌的游戏时间（分钟）

        Returns:
            float: 在同一桌的游戏时间（分钟）
        """
        with self._lock_context:
            elapsed_seconds = time.time() - self.table_start_time
            return elapsed_seconds / 60.0

    def get_next_position_flag(self):
        """
        获取下一个有效的玩家位置标识

        基于last_bet_player_position_flag确定，并排除已经弃牌(fold)的玩家
        如果只有少数玩家没有all_in，则all_in的玩家也参与行动顺序

        Returns:
            str: 下一个有效的玩家位置标识
        """
        active_players_position_flag_final = self.get_active_players_position_flag()  # ['SB', 'BB','UTG','MP','CO','BTN']
        last_bet_player_position_flag = self.last_bet_player_position_flag

        new_active_player_stacks = self.get_active_player_stacks()  ## [1,2,3,4,5,6]
        old_active_player_stacks = self.get_active_player_stacks(prev=True)  ## [1,2,3,4,5,6]

        ## 可以通过判断循环active_players_position_flag_final，来判断new_active_player_stacks和old_active_player_stacks筹码变化，来找到谁是last_bet_player_position_flag
        # ## for i, position_l in enumerate(new_active_players_l):
        # if new_active_player_stacks and old_active_player_stacks:
        #     for i, position_flag in enumerate(active_players_position_flag_final):
        #         if new_active_player_stacks[i] < old_active_player_stacks[i]:
        #             last_bet_player_position_flag = position_flag

        ## 使用next_action_sequence来判断最后一个行动者
        if new_active_player_stacks and old_active_player_stacks:
            # 获取基于action_history的行动序列
            action_history = self.get_action_history()
            current_street = self.get_street_name()
            next_action_sequence = get_next_action_sequence(
                action_history,
                active_players_position_flag_final,
                current_street
            )

            # 找出所有筹码发生变化的玩家
            changed_players = []
            for i, position_flag in enumerate(active_players_position_flag_final):
                if new_active_player_stacks[i] < old_active_player_stacks[i]:
                    changed_players.append(position_flag)

            if changed_players:
                # 在next_action_sequence中找到最后一个筹码变化的玩家
                for position_flag in next_action_sequence:
                    if position_flag in changed_players:
                        last_bet_player_position_flag = position_flag

        action_history = self.get_action_history()  # [PokerActionHistory(street='preflop', position='SB', action='raise', amount=0.5, stack=145, pot_size=0.5)]

        # 记录已经弃牌和全压的玩家，不限制当前街
        folded_players = set()
        all_in_players = set()
        for action in action_history:
            if action.action == 'fold':
                folded_players.add(action.position)
            elif action.action == 'all_in':
                all_in_players.add(action.position)

        # 计算非弃牌且非全压的玩家数量
        non_fold_non_all_in_players = [
            flag for flag in active_players_position_flag_final
            if flag not in folded_players and flag not in all_in_players
        ]

        # 如果非弃牌且非全压的玩家数量少于等于1，则all_in玩家也参与行动
        if len(non_fold_non_all_in_players) <= 1:
            # 只排除弃牌的玩家
            active_flags = [flag for flag in active_players_position_flag_final if flag not in folded_players]
        else:
            # 排除弃牌和全压的玩家
            active_flags = [flag for flag in active_players_position_flag_final if flag not in folded_players and flag not in all_in_players]

        if not active_flags:
            self.logger.warning("无有效玩家可供选择")
            return None

        if last_bet_player_position_flag is None:
            # 如果没有前一个下注玩家，返回第一个有效位置
            return active_flags[0]

        # 找到前一个下注玩家在有效玩家列表中的位置
        try:
            last_index = active_flags.index(last_bet_player_position_flag)
            # 返回下一个位置（循环到列表开头）
            return active_flags[(last_index + 1) % len(active_flags)]
        except ValueError:
            # 如果前一个下注玩家不在有效列表中（可能已经弃牌），返回第一个有效位置
            self.logger.debug(f"前一个下注玩家 {last_bet_player_position_flag} 不在有效列表中，返回第一个有效玩家")
            return active_flags[0]

    def get_first_valid_position_flag(self):
        """
        获取第一个有效的玩家位置标识

        根据action_history排除已经弃牌(fold)的玩家，获取第一个有效的玩家位置标识
        如果只有少数玩家没有all_in，则all_in的玩家也参与行动顺序

        Returns:
            str: 第一个有效的玩家位置标识
        """
        active_players_position_flag_final = self.get_active_players_position_flag()
        action_history = self.get_action_history()

        # 记录已经弃牌和全压的玩家，不限制当前街
        folded_players = set()
        all_in_players = set()
        for action in action_history:
            if action.action == 'fold':
                folded_players.add(action.position)
            elif action.action == 'all_in':
                all_in_players.add(action.position)

        # 计算非弃牌且非全压的玩家数量
        non_fold_non_all_in_players = [
            flag for flag in active_players_position_flag_final
            if flag not in folded_players and flag not in all_in_players
        ]

        # 如果非弃牌且非全压的玩家数量少于等于1，则all_in玩家也参与行动
        if len(non_fold_non_all_in_players) <= 1:
            # 只排除弃牌的玩家
            active_flags = [flag for flag in active_players_position_flag_final if flag not in folded_players]
        else:
            # 排除弃牌和全压的玩家
            active_flags = [flag for flag in active_players_position_flag_final if flag not in folded_players and flag not in all_in_players]

        if not active_flags:
            self.logger.warning("无有效玩家可供选择")
            return None

        # 按照position_action_seq的顺序找到第一个活跃玩家
        for position_flag in position_action_seq:
            if position_flag in active_flags:
                return position_flag

        # 如果没有找到，返回第一个活跃玩家
        return active_flags[0] if active_flags else None

    def get_hero_player_position_flag(self):
        """
        获取hero玩家的位置标识

        Returns:
            str: hero玩家的位置标识
        """
        hero_player = self.get_hero_player()
        return hero_player.get('position_flag')

    def get_previous_street(self):
        ## 获取当前的街，然后根据当前街，获取上一次的街
        current_street = self.get_street_name()
        if current_street == 'preflop':
            return 'preflop'
        elif current_street == 'flop':
            return 'preflop'
        elif current_street == 'turn':
            return 'flop'
        elif current_street == 'river':
            return 'turn'
        elif current_street == 'winner':
            return 'river'

    def _check_need_change_table(self):
        """
        检查是否需要换桌，如果需要则设置状态为WAITING_SWITCH

        判断条件：
        1. 如果对手中有 1 家以上后手筹码量大于等于300 BB，则需要换桌
        2. 如果对手中有 2 家以上后手筹码量大于等于200 BB，则需要换桌
        3. 如果对手中有 3 家以上后手筹码量大于等于150 BB，则需要换桌
        4. 如果对手仅剩1家，则需要换桌
        5. 如果同桌有我方其他账号，则需要换桌（去除）
        6. 如果游戏局数达到限制，则需要换桌
        7. 如果自身筹码达到阈值，则需要换桌
        8. 如果在同一桌超过时间限制，则需要换桌（去除）
        9. 2025-09-11 无同伴玩家同桌最大游戏局数
        9. 如果全桌同伴,那么不执行换桌，即使达到了其他换桌条件

        注意：排除筹码数量大于1000的异常值
        """
        # 获取最新的换桌条件配置
        table_switch_conditions = self.global_var_manager.get_value('table_switch_conditions')
        if not table_switch_conditions:
            table_switch_conditions = DEFAULT_TABLE_SWITCH_CONDITIONS

        GANG_COLORS = table_switch_conditions.get('partner_player_colors',DEFAULT_TABLE_SWITCH_CONDITIONS.get("partner_player_colors"))

        active_players_position_flag = self.state.active_players_position_flag
        player_marks = self.player_marks

        #TEST player_marks = { "L2": "purple", "L3": "purple", "L4": "purple", "L5": "purple", "L1": "purple"}

        # 获取同伴玩家的位置集合和索引集合
        gang_player_count = 0
        gang_player_positions = set()
        gang_player_indices = set()
        for position_l, color in player_marks.items():
            if color in GANG_COLORS and position_l != 'L6':
                gang_player_count += 1
                gang_player_positions.add(position_l) ## L2,L3,L4,L5的集合
                if position_l in self.active_players_L:
                    gang_index = self.active_players_L.index(position_l) ## 0,1,2,3,4
                    gang_player_indices.add(gang_index)##  gang_index = 0,1,2,3,4

        if len(active_players_position_flag) - 1 == gang_player_count:
            self.logger.info("全桌同伴,那么不执行换桌，即使达到了其他换桌条件")
            return


        hero_position_L = 'L6'
        hero_index = self.active_players_L.index(hero_position_L) if hero_position_L in self.active_players_L else -1

        # 获取自身筹码
        hero_stack = None
        if hero_index >= 0 and hero_index < len(self.state.active_player_stacks):
            hero_stack = self.state.active_player_stacks[hero_index]

        # 检查自身筹码是否超过阈值
        self_stack_exceeded = False
        ## 2025年09月16日，去除该部分，默认不换桌
        # 2025年09月30日，允许换桌
        self_stack_threshold = table_switch_conditions.get('self_stack_threshold')
        if self_stack_threshold and hero_stack and hero_stack >= self_stack_threshold:
            self_stack_exceeded = True


        # 获取所有对手的筹码量（排除hero、同伴玩家和异常值）
        opponent_stacks = []
        for i, stack in enumerate(self.state.active_player_stacks):
            if i != hero_index and i not in gang_player_indices and stack is not None and stack <= table_switch_conditions['exclude_stack_threshold']:
                if stack >= 999:
                    pass
                else:
                    opponent_stacks.append(stack)

        # 获取所有其他玩家数量（包括同伴，用于判断最小对手数量）
        all_other_players_count = 0
        for i, stack in enumerate(self.state.active_player_stacks):
            if i != hero_index and stack is not None and stack <= table_switch_conditions['exclude_stack_threshold']:
                if stack >= 999:
                    pass
                else:
                    all_other_players_count += 1

        # 计算满足不同条件的对手数量
        stack_conditions_met = []
        for condition in table_switch_conditions['stack_conditions']:
            count = sum(1 for stack in opponent_stacks if stack >= condition['threshold'])
            if count >= condition['min_count']:
                stack_conditions_met.append({
                    'threshold': condition['threshold'],
                    'count': count,
                    'description': condition['description']
                })


        # 检查当前牌桌上是否有我方其他账号
        # has_own_account = False
        # own_accounts_in_table = []  # 记录同桌的我方账号
        # excluded_users = []  #  从配置获取排除的用户列表
        # player_names = self.ocr_result['player_names']  # 当前
        # excluded_users = table_switch_conditions.get('excluded_users', [])  # 从配置获取排除的用户列表
        #
        # # 遍历除最后一个位置(L6)外的所有玩家名称
        # for player_name in player_names[:-1]:  # 排除最后一个位置(L6)的当前账号
        #     if player_name in excluded_users:
        #         has_own_account = True
        #         own_accounts_in_table.append(player_name)

        # 检查玩家颜色
        avoid_player_colors = table_switch_conditions.get('avoid_player_colors', [])  # 从配置获取排除的玩家颜色 avoid_player_colors = ["red"]

        # 检查是否有需要避免的玩家颜色
        has_avoid_player_color = False
        avoid_player_colors_in_table = []  # 记录同桌的需要避免的玩家颜色
        # for position, color in player_marks.items():
        #     if color in avoid_player_colors:
        #         has_avoid_player_color = True
        #         avoid_player_colors_in_table.append(f"{position}:{color}")


        # 检查是否达到最大游戏局数限制
        max_games_per_table = table_switch_conditions.get('max_games_per_table', DEFAULT_TABLE_SWITCH_CONDITIONS.get('max_games_per_table'))
        games_count_exceeded = self.games_count_on_table >= max_games_per_table

        # 检查是否无同伴玩家游戏达到最大游戏局数限制
        max_games_per_table_without_partner = table_switch_conditions.get('max_games_per_table_without_partner', DEFAULT_TABLE_SWITCH_CONDITIONS.get('max_games_per_table_without_partner'))
        games_count_exceeded_without_partner = self.games_count_on_table_without_partner >= max_games_per_table_without_partner

        # 检查是否超过最大游戏时间限制
        max_table_time_minutes = table_switch_conditions.get('max_table_time_minutes',  DEFAULT_TABLE_SWITCH_CONDITIONS.get('max_table_time_minutes'))
        current_table_time_minutes = self.get_table_time_minutes()
        table_time_exceeded = current_table_time_minutes >= max_table_time_minutes

        # 检查其他玩家数量是否不足（包括同伴）
        other_players_count_insufficient = all_other_players_count <= table_switch_conditions['min_opponent_count']

        # 检查是否有盲抓（straddle），如果开关开启则触发换桌
        switch_on_straddle = table_switch_conditions.get('switch_on_straddle', DEFAULT_TABLE_SWITCH_CONDITIONS.get('switch_on_straddle', True))
        has_straddle = False
        straddle_amount = None

        if switch_on_straddle:
            pot = self.get_pot()
            active_player_bets = self.active_player_bets if hasattr(self, 'active_player_bets') and self.active_player_bets else []

            # 盲抓判断条件：底池大于标准底池+1，且至少有一个玩家下注金额>=2且是2的幂
            if pot and pot > (self.standard_pot + 1) and active_player_bets:
                for bet_amount in active_player_bets:
                    if bet_amount and bet_amount >= 2:
                        # 判断是否是2的幂（盲抓特征）
                        is_straddle = (1 < bet_amount == int(bet_amount) and
                                      (int(bet_amount) & (int(bet_amount) - 1)) == 0)
                        if is_straddle:
                            has_straddle = True
                            straddle_amount = bet_amount
                            break

        # 根据条件判断是否需要换桌
        need_change = (
                bool(stack_conditions_met) or  # 满足任何筹码条件
                other_players_count_insufficient or  # 其他玩家数量不足（包括同伴）
                # has_own_account or  # 同桌有我方其他账号
                has_avoid_player_color or  # 同桌有需要避免的玩家颜色
                self_stack_exceeded or  # 自身筹码超过阈值
                games_count_exceeded or  # 游戏局数超过限制
                games_count_exceeded_without_partner or  # 无同伴游戏局数超过限制
                table_time_exceeded or  # 游戏时间超过限制
                has_straddle  # 检测到盲抓
        )

        # 如果需要换桌，设置状态为WAITING_SWITCH并记录日志
        ocr_result_json = self.ocr_result
        is_table_change_checked = ocr_result_json['is_table_change_checked']
        switch_table_file_path = None
        if need_change:
            # 场景2&3：切换牌桌
            # 设置：switch_table=True switch_table_checked=False need_ocr_window_title=False need_ocr_waiting_blinds=False need_cancel_waiting_blinds=False
            if not self.switch_table and not self.switch_table_checked:  # 避免重复设置
                self.switch_table = True
                self.switch_table_checked = False
                self.need_ocr_window_title = True
                self.need_ocr_waiting_blinds = False ## 当换桌成功之后，window_title变化之后才去识别盲注等待
                self.need_cancel_waiting_blinds = False
                ## 实现换桌图片的备份
                upload_directory = context.ggconf.upload_directory
                switch_table_directory = os.path.join(upload_directory, 'switch_table')
                switch_table_file_path = self.base_file_path

                # 备份换桌图片
                if switch_table_file_path and os.path.exists(switch_table_file_path):
                    try:
                        # 生成月日目录结构
                        current_time = time.localtime()
                        month_day = time.strftime("%m/%d", current_time)
                        backup_dir_with_date = os.path.join(switch_table_directory, month_day)

                        # 确保备份目录存在
                        os.makedirs(backup_dir_with_date, exist_ok=True)

                        # 生成备份文件名（使用trace_alias前缀）
                        filename = os.path.basename(switch_table_file_path)
                        backup_filename = f"{self.trace_alias}_{filename}"
                        backup_file_path = os.path.join(backup_dir_with_date, backup_filename)

                        # 复制文件到备份目录
                        shutil.copy2(switch_table_file_path, backup_file_path)
                        self.logger.info(f"换桌图片已备份: {switch_table_file_path} -> {backup_file_path}")

                    except Exception as e:
                        self.logger.error(f"换桌图片备份失败: {e}")
                else:
                    self.logger.warning(f"换桌图片文件不存在或路径为空: {switch_table_file_path}")

                log_content = f'匹配到切换牌桌条件，勾选状态：{is_table_change_checked}，当前牌桌是：{self.window_title}，识别到的牌桌是：{ocr_result_json["window_title"]}'
            else:
                ## 匹配到换桌条件，但是因为是在换桌流程中，所以不需要再次切换，只需要记录
                # 【切换牌桌阶段】无需切换，上一次牌桌是：136, 当前是：136

                self.need_ocr_window_title = True
                # log_content = f'【切换牌桌阶段】无需切换，上一次牌桌是：{self.window_title}, 当前是：{ocr_result_json["window_title"]}'

                ## 如果勾选了更换牌桌，则需要修改一下log_content，需要重新勾选更换牌桌，因为之前勾选的因为未知原因丢失了勾选状态
                if not is_table_change_checked:
                    log_content = f'【切换牌桌阶段】勾选丢失，需重新勾选，上一次牌桌是：{self.window_title}, 当前是：{ocr_result_json["window_title"]}，但是因为勾选了更换牌桌，所以需要重新勾选更换牌桌'
                    self.switch_table = True
                    self.switch_table_checked = False
                    self.need_ocr_window_title = True
                    self.need_ocr_waiting_blinds = False ## 当换桌成功之后，window_title变化之后才去识别盲注等待
                    self.need_cancel_waiting_blinds = False
                else:
                    log_content = f'【切换牌桌阶段】换牌勾选中，无需切换和操作，上一次牌桌是：{self.window_title}, 当前是：{ocr_result_json["window_title"]}'


            # 记录换桌日志
            if self.game_id:  # 确保游戏ID存在
                log_detail = {
                    "base_file_path":self.base_file_path,
                    "switch_table_file_path":switch_table_file_path,
                    'opponent_stacks': opponent_stacks,
                    'stack_conditions_met': stack_conditions_met,
                    'opponent_count': len(opponent_stacks),
                    'all_other_players_count': all_other_players_count,  # 新增：包括同伴在内的所有其他玩家数量
                    'other_players_count_insufficient': other_players_count_insufficient,  # 新增：其他玩家数量不足的判断结果
                    # 'has_own_account': has_own_account,
                    # 'own_accounts_in_table': own_accounts_in_table,
                    # 'excluded_users': excluded_users,  # 记录配置的排除用户列表
                    'avoid_player_colors': avoid_player_colors,  # 记录配置的排除玩家颜色
                    'has_avoid_player_color': has_avoid_player_color,  # 记录是否有需要避免的玩家颜色
                    'avoid_player_colors_in_table': avoid_player_colors_in_table,  # 记录同桌的需要避免的玩家颜色
                    'hero_stack': hero_stack,  # 记录自身筹码
                    'self_stack_threshold': self_stack_threshold,  # 记录自身筹码阈值
                    'self_stack_exceeded': self_stack_exceeded,  # 记录是否超过阈值
                    'games_count_on_table': self.games_count_on_table,  # 记录当前游戏局数
                    'max_games_per_table': max_games_per_table,  # 记录最大游戏局数限制
                    'games_count_exceeded': games_count_exceeded,  # 记录是否超过游戏局数限制
                    'games_count_exceeded_without_partner': games_count_exceeded_without_partner,  # 记录无同伴游戏是否超过游戏局数限制
                    'current_table_time_minutes': round(current_table_time_minutes, 2),  # 记录当前游戏时间
                    'max_table_time_minutes': max_table_time_minutes,  # 记录最大游戏时间限制
                    'table_time_exceeded': table_time_exceeded,  # 记录是否超过游戏时间限制
                    'switch_on_straddle': switch_on_straddle,  # 记录盲抓开关状态
                    'has_straddle': has_straddle,  # 记录是否检测到盲抓
                    'straddle_amount': straddle_amount,  # 记录盲抓金额
                    'reason': [],
                    'other_info': {
                        'switch_table':  self.switch_table,
                        'switch_table_checked': self.switch_table_checked,
                        'need_ocr_window_title': self.need_ocr_window_title,
                        'need_ocr_waiting_blinds': self.need_ocr_waiting_blinds,
                        'need_cancel_waiting_blinds': self.need_cancel_waiting_blinds
                        }
                }

                # 记录换桌原因
                for condition in stack_conditions_met:
                    log_detail['reason'].append(f"{condition['count']}家对手筹码{condition['description']}")

                if other_players_count_insufficient:
                    log_detail['reason'].append(f"其他玩家数量不足（包括同伴）：{all_other_players_count}人")

                # if has_own_account:
                #     log_detail['reason'].append(f"同桌有我方其他账号: {', '.join(own_accounts_in_table)}")

                if has_avoid_player_color:
                    log_detail['reason'].append(f"同桌有需要避免的玩家颜色: {', '.join(avoid_player_colors_in_table)}")


                if self_stack_exceeded:
                    log_detail['reason'].append(f"自身筹码({hero_stack})超过阈值({self_stack_threshold})")

                if games_count_exceeded:
                    log_detail['reason'].append(f"游戏局数({self.games_count_on_table})达到限制({max_games_per_table})")

                if games_count_exceeded_without_partner:
                    log_detail['reason'].append(f"无同伴游戏局数({self.games_count_on_table_without_partner})达到限制({max_games_per_table_without_partner})")

                if table_time_exceeded:
                    log_detail['reason'].append(f"游戏时间({round(current_table_time_minutes, 1)}分钟)超过限制({max_table_time_minutes}分钟)")

                if has_straddle:
                    log_detail['reason'].append(f"检测到盲抓(straddle)，金额: {straddle_amount}BB")

                self.game_log_service.create_log(
                    game_id=self.game_id,
                    log_type='switch_table',
                    log_content=log_content,
                    log_detail=log_detail,
                    trace_id=self.state.trace_alias
                )

    def get_game_unique_key(self) -> str:
        """
        获取固化的一局唯一标识串
        """
        return self.state.game_unique_key or ""

    def get_player_marks(self):
        ## player_marks
        return self.player_marks
    def get_player_color_marks(self):
        ## player_marks
        return self.player_color_marks

    def is_hero_has_hands(self):
        ## 通过get_hero_player，找到hero，然后看一下has_hands是否为True
        hero_player = self.get_hero_player()
        if not hero_player:
            return False
        return hero_player.get('has_hands', False)

    def is_hero_active(self) -> bool:
        """
        检查hero玩家是否还在牌桌上（通过has_hands判断）。

        Returns:
            bool: 如果hero玩家还在牌桌上且有手牌，则返回True，否则返回False。
        """
        return self.is_hero_has_hands()

    ## 判断是否有伙伴玩家
    def has_partner_player(self):
        table_switch_conditions = self.global_var_manager.get_value('table_switch_conditions')
        if not table_switch_conditions:
            table_switch_conditions = DEFAULT_TABLE_SWITCH_CONDITIONS

        GANG_COLORS = table_switch_conditions.get('partner_player_colors',
                                                  DEFAULT_TABLE_SWITCH_CONDITIONS.get("partner_player_colors"))

        ## 通过判断player_marks中是否有紫色玩家，判断是否有伙伴玩家
        player_marks = self.player_marks
        for position_l, color in player_marks.items():
            if color in GANG_COLORS and position_l != 'L6':
               return True
        return False
