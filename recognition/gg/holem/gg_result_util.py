import json
import time
import threading

from recognition.common.exception import DealerButtonException
from recognition.error.error_response_util import build_normal_error_response
from recognition.gg.holem.game import GGGame
from recognition.gg.holem.response_util import ResponseUtil
from recognition.gg.holem.poker_processor import PokerProcessor
from recognition.kpi import calculate_poker_kpi
from recognition.util.logger import setup_logger
from recognition.util.feishu_util import FeishuUtil, FeishuEnvironment
from recognition.context.context import context

logger = setup_logger(__name__)

# Hero 超时通知的阈值（秒）
HERO_TIMEOUT_THRESHOLDS = [15, 25, 35]


def check_hero_turn_timeout(game: GGGame):
    """
    检查 Hero 轮次是否超时，在 3s、15s、20s、25s、30s 时分别发送飞书通知

    每次检查只发送当前应该触发的最大阈值的通知（避免一次发送多条）

    不需要时，在 build_gg_result 中注释掉调用即可

    Args:
        game: GGGame 实例
    """
    # 检查是否是 Hero 的回合
    if not game.is_hero_turn():
        return

    # 检查是否有开始时间
    if not game.state.hero_turn_start_time:
        return

    # 计算已经过去的时间
    elapsed_time = time.time() - game.state.hero_turn_start_time

    # 找出当前应该触发的最大阈值（已经超过但尚未通知的）
    threshold_to_notify = None
    for threshold in sorted(HERO_TIMEOUT_THRESHOLDS, reverse=True):  # 从大到小检查
        # 如果达到阈值且尚未通知
        if elapsed_time >= threshold and threshold not in game.state.hero_turn_notified_at:
            threshold_to_notify = threshold
            break  # 找到最大的就退出

    # 如果有需要通知的阈值
    if threshold_to_notify:
        # 记录已通知
        game.state.hero_turn_notified_at.append(threshold_to_notify)

        # 异步发送飞书通知（不阻塞主流程）
        threading.Thread(
            target=_send_hero_timeout_notification,
            args=(game, threshold_to_notify, elapsed_time),
            daemon=True
        ).start()

        logger.warning(f"Hero 行动超时 {threshold_to_notify}s，已触发飞书通知（实际耗时: {elapsed_time:.1f}s）")


def _send_hero_timeout_notification(game: GGGame, threshold: int, elapsed_time: float):
    """
    发送 Hero 超时通知到飞书（在独立线程中执行）

    Args:
        game: GGGame 实例
        threshold: 触发的阈值（秒）
        elapsed_time: 实际经过的时间（秒）
    """
    try:
        feishu = FeishuUtil()

        # 构造通知消息
        title = f"⏰ Hero 行动超时警告 - {threshold}秒"

        # 获取游戏详细信息
        game_id = game.game_id or "未知"
        window_title = game.window_title or "未知桌子"
        street_name = game.get_street_name() or "未知"
        pot_size = game.get_pot() or 0
        hero_player = game.get_hero_player()
        hero_stack = hero_player.get('chips', 0) if hero_player else 0
        hero_hands = ', '.join(game.state.hand_cards) if game.state.hand_cards else "未知"
        base_file_path = game.base_file_path or "未知"

        # 获取当前环境
        current_env = context.config.client_id or "未知环境"

        content = f"Hero 已经 {elapsed_time:.1f} 秒未做决策，请注意！"

        # 发送富文本消息
        result = feishu.send_rich_text_message(
            title=title,
            content=content,
            当前环境=current_env,
            游戏ID=game_id,
            桌子=window_title,
            当前街道=street_name,
            底池=f"{pot_size} BB",
            Hero筹码=f"{hero_stack} BB",
            Hero手牌=hero_hands,
            超时时长=f"{elapsed_time:.1f}秒",
            图片路径=base_file_path
        )

        if result['success']:
            logger.info(f"飞书通知发送成功: Hero 超时 {threshold}秒")
        else:
            logger.error(f"飞书通知发送失败: {result.get('error', '未知错误')}")

    except Exception as e:
        logger.error(f"发送飞书通知时发生异常: {str(e)}")


def check_hero_pot_unchanged(game: GGGame, pot_size: float):
    """
    检查同一条街中 Hero 连续多次决策但 pot_size 一直不变的情况

    如果检测到连续2次 pot_size 相同，发送飞书通知

    Args:
        game: GGGame 实例
        pot_size: 当前的 pot_size
    """
    # 连续不变的阈值：连续2次相同 pot_size 才触发通知
    CONSECUTIVE_THRESHOLD = 2

    # 检查是否是 Hero 的回合
    if not game.is_hero_turn():
        return

    current_street = game.get_street_name()

    # 检查是否换了街道，如果换了则重置状态
    if game.state.hero_turn_last_street != current_street:
        game.state.hero_turn_pot_sizes = []
        game.state.hero_turn_unchanged_pot_notified = False
        game.state.hero_turn_last_street = current_street

    # 记录当前 pot_size
    pot_sizes = game.state.hero_turn_pot_sizes

    # 添加当前 pot_size 到列表
    pot_sizes.append(pot_size)
    game.state.hero_turn_pot_sizes = pot_sizes

    # 检查是否连续多次 pot_size 相同
    if len(pot_sizes) >= CONSECUTIVE_THRESHOLD:
        # 取最近 CONSECUTIVE_THRESHOLD 次的 pot_size
        recent_pot_sizes = pot_sizes[-CONSECUTIVE_THRESHOLD:]

        # 检查是否所有值都相同
        all_same = all(p == recent_pot_sizes[0] for p in recent_pot_sizes)

        if all_same and not game.state.hero_turn_unchanged_pot_notified:
            # 标记已通知
            game.state.hero_turn_unchanged_pot_notified = True

            # 异步发送飞书通知（不阻塞主流程）
            threading.Thread(
                target=_send_hero_pot_unchanged_notification,
                args=(game, pot_size, current_street, len(pot_sizes)),
                daemon=True
            ).start()

            logger.warning(f"同一条街 {current_street} Hero 连续 {CONSECUTIVE_THRESHOLD} 次决策但 pot_size 一直为 {pot_size}，已触发飞书通知")


def _send_hero_pot_unchanged_notification(game: GGGame, pot_size: float, street_name: str, decision_count: int):
    """
    发送 Hero 同一条街 pot 不变通知到飞书（在独立线程中执行）

    Args:
        game: GGGame 实例
        pot_size: 当前的 pot_size
        street_name: 当前街道名称
        decision_count: Hero 在这条街上的决策次数
    """
    try:
        feishu = FeishuUtil(FeishuEnvironment.SERVER_VIP_MONITOR)

        # 构造通知消息
        title = f"⚠️ Hero 多次决策但底池不变警告"

        # 获取游戏详细信息
        game_id = game.game_id or "未知"
        window_title = game.window_title or "未知桌子"
        hero_player = game.get_hero_player()
        hero_stack = hero_player.get('chips', 0) if hero_player else 0
        hero_hands = ', '.join(game.state.hand_cards) if game.state.hand_cards else "未知"
        base_file_path = game.base_file_path or "未知"

        # 获取当前环境
        current_env = context.config.client_id or "未知环境"

        content = f"Hero 在 {street_name} 街道已经第 {decision_count} 次决策，但底池大小一直为 {pot_size} BB，可能存在异常！"

        # 发送富文本消息
        result = feishu.send_rich_text_message(
            title=title,
            content=content,
            当前环境=current_env,
            游戏ID=game_id,
            桌子=window_title,
            当前街道=street_name,
            底池=f"{pot_size} BB",
            Hero筹码=f"{hero_stack} BB",
            Hero手牌=hero_hands,
            决策次数=f"第{decision_count}次",
            图片路径=base_file_path
        )

        if result['success']:
            logger.info(f"飞书通知发送成功: Hero 同一街道 pot 不变警告")
        else:
            logger.error(f"飞书通知发送失败: {result.get('error', '未知错误')}")

    except Exception as e:
        logger.error(f"发送飞书通知时发生异常: {str(e)}")


def _send_error_notification(game: GGGame, error: Exception, error_trace: str):
    """
    发送 build_gg_result 错误通知到飞书（在独立线程中执行）

    Args:
        game: GGGame 实例
        error: 异常对象
        error_trace: 错误堆栈信息
    """
    try:
        feishu = FeishuUtil(FeishuEnvironment.PRODUCTION)

        # 构造通知消息
        title = f"❌ build_gg_result 处理错误"

        # 获取游戏详细信息
        game_id = game.game_id or "未知"
        window_title = game.window_title or "未知桌子"
        street_name = game.get_street_name() or "未知"
        pot_size = game.get_pot() or 0
        hero_player = game.get_hero_player()
        hero_stack = hero_player.get('chips', 0) if hero_player else 0
        hero_hands = ', '.join(game.state.hand_cards) if game.state.hand_cards else "未知"
        base_file_path = game.base_file_path or "未知"

        # 获取当前环境
        current_env = context.config.client_id or "未知环境"

        # 错误信息（限制长度，避免消息过长）
        error_message = str(error)[:500]
        error_trace_short = error_trace[:1000] if error_trace else "无堆栈信息"

        content = f"处理游戏数据时发生错误：\n\n错误信息：\n{error_message}\n\n堆栈信息：\n{error_trace_short}"

        # 发送富文本消息
        result = feishu.send_rich_text_message(
            title=title,
            content=content,
            当前环境=current_env,
            游戏ID=game_id,
            桌子=window_title,
            当前街道=street_name,
            底池=f"{pot_size} BB",
            Hero筹码=f"{hero_stack} BB",
            Hero手牌=hero_hands,
            图片路径=base_file_path
        )

        if result['success']:
            logger.info("飞书错误通知发送成功")
        else:
            logger.error(f"飞书错误通知发送失败: {result.get('error', '未知错误')}")

    except Exception as e:
        logger.error(f"发送飞书错误通知时发生异常: {str(e)}")

def report_hero_hand_to_redis(game: GGGame):
    """
    Hero 上报方法：开局时将 hero 手牌信息上报到 Redis
    注意：调用前应确保 game.new_game = True
    新规则：
    1. Key 使用 game_unique_key
    2. Field 使用 trace_id
    3. 不设置过期时间
    """
    logger.info(f"[{game.trace_id}][{game.game_id}] === 开始上报 hero 手牌信息到 Redis ===")

    hero_player = game.get_hero_player()
    if not hero_player:
        logger.info(f"[{game.trace_id}][{game.game_id}] hero_player 为空，跳过上报")
        return

    game_unique_key = game.get_game_unique_key()
    if not game_unique_key:
        logger.warning(f"[{game.trace_id}][{game.game_id}] game_unique_key 为空，无法上报 Redis")
        return

    # Redis Key 格式: gg_poker:{stake_level}:{game_unique_key}:game_state
    redis_key = f'gg_poker:{game.game_stake_level}:{game_unique_key}:game_state'

    hero_position_flag = game.get_hero_position_flag()
    hero_hand_json = game.get_hero_hand_json()

    # 获取有效玩家数量，用于后续校验 partner_mapping
    active_players_position_flag = game.get_active_players_position_flag()
    active_players_count = len(active_players_position_flag) if active_players_position_flag else 0

    logger.info(
        f"[{game.trace_id}][{game.game_id}] 上报信息 - hero_position_flag: {hero_position_flag}, hero_hand_json: {hero_hand_json}, active_players_count: {active_players_count}")

    # 构建玩家关键信息快照，用于后续校验是否为同一局
    players = game.get_players()
    players_snapshot = []
    for p in players:
        players_snapshot.append({
            "position_flag": p.get("position_flag"),
            "chips": p.get("chips"),
            "pot_size": p.get("pot_size"),
            "position_l": p.get("position_l"),
        })

    logger.info(f"[{game.trace_id}][{game.game_id}] 使用一局唯一标识: {game_unique_key}")

    redis_value = {
        "game_id": game.game_id,
        "gg_nickname": game.gg_nickname,
        "hero_hand_json": hero_hand_json,
        "hero_position_flag": hero_position_flag,
        "active_players_count": active_players_count,  # 有效玩家数量，用于校验
        "players_snapshot": players_snapshot,  # 玩家关键信息快照，用于校验是否为同一局
        "game_unique_key": game_unique_key,  # 一局的唯一标识串
        "trace_alias": game.trace_alias,
        "trace_id": game.trace_id,
        "base_file_path": game.base_file_path,
        "client_id": context.config.client_id,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()) + f".{int(time.time() * 1000) % 1000:03d}",
    }

    # Field 改成 trace_id, 且不过期
    game.redis.hset(redis_key, game.trace_id, json.dumps(redis_value))
    game.redis.expire(redis_key, seconds=600)

    partner_count = 0
    try:
        raw_res = game.redis.hgetall(redis_key)
        partner_count = len(raw_res) if raw_res else 0
    except Exception as e:
        logger.error(f"[{game.trace_id}] 获取 Redis 中同伴数量失败: {e}")

    logger.info(
        f"[{game.trace_id}][{game.game_id}] 已将 hero 信息写入 Redis: key={redis_key}, field={game.trace_id}, 当前同伴数量: {partner_count}")
    logger.info(f"[{game.trace_id}][{game.game_id}] === hero 手牌信息上报完成 ===")

    return partner_count


def _send_partner_position_conflict_notification(game: GGGame, pos_l: str, pos_flag: str, old_tid: str, new_tid: str):
    """
    发送同伴位置冲突警告到飞书（在独立线程中执行）

    Args:
        game: GGGame 实例
        pos_l: 位置 L 标识
        pos_flag: 位置 flag 标识
        old_tid: 已占用该位置的 trace_id
        new_tid: 试图占用该位置的 trace_id
    """
    try:
        feishu = FeishuUtil(FeishuEnvironment.PARTNER_MONITOR)

        title = "⚠️ 同伴位置冲突警告"

        game_id = game.game_id or "未知"
        window_title = game.window_title or "未知桌子"
        current_env = context.config.client_id or "未知环境"

        content = f"检测到同伴位置冲突：位置 {pos_l}({pos_flag}) 已被 {old_tid} 占用，{new_tid} 试图占用同一位置被拒绝。"

        result = feishu.send_rich_text_message(
            title=title,
            content=content,
            当前环境=current_env,
            游戏ID=game_id,
            桌子=window_title,
            冲突位置=f"{pos_l} ({pos_flag})",
            已占用者=old_tid,
            被拒绝者=new_tid,
        )

        if result['success']:
            logger.info(f"飞书通知发送成功: 同伴位置冲突警告")
        else:
            logger.error(f"飞书通知发送失败: {result.get('error', '未知错误')}")

    except Exception as e:
        logger.error(f"发送飞书通知时发生异常: {str(e)}")


def _send_partner_invalid_position_notification(game: GGGame, pos_l: str, pos_flag: str, trace_id: str):
    """
    发送同伴位置异常通知到飞书（在独立线程中执行）

    Args:
        game: GGGame 实例
        pos_l: 位置 L 标识
        pos_flag: 位置 flag 标识
        trace_id: 同伴 trace_id
    """
    try:
        feishu = FeishuUtil(FeishuEnvironment.PARTNER_MONITOR)

        title = "❌ 同伴位置异常警告"

        game_id = game.game_id or "未知"
        window_title = game.window_title or "未知桌子"
        current_env = context.config.client_id or "未知环境"

        content = f"检测到同伴位置异常：同伴 {trace_id} 被映射到位置 {pos_l}({pos_flag})，该位置不在有效范围(L1-L5)内。"

        result = feishu.send_rich_text_message(
            title=title,
            content=content,
            当前环境=current_env,
            游戏ID=game_id,
            桌子=window_title,
            异常位置=f"{pos_l} ({pos_flag})",
            同伴ID=trace_id,
        )

        if result['success']:
            logger.info(f"飞书通知发送成功: 同伴位置异常警告")
        else:
            logger.error(f"飞书通知发送失败: {result.get('error', '未知错误')}")

    except Exception as e:
        logger.error(f"发送飞书通知时发生异常: {str(e)}")


def maintain_partner_mapping(game: GGGame, redis) -> bool:
    """
    同步本局同伴映射 (仅在 Hero Turn 首次进入时调用)

    由于 UTG 首次行动已跳过，且 Unique Key 确保了单局一致性，此处不再需要重试机制。
    直接进行单次读取，获取当前已上报的同伴信息。
    """
    if game.partner_mapping:
        return False

    trace_id = game.trace_id
    game_unique_key = game.get_game_unique_key()
    if not game_unique_key:
        return False

    redis_key = f'gg_poker:{game.game_stake_level}:{game_unique_key}:game_state'

    # 构建本地位置映射
    players = game.get_players()
    position_flag_to_l = {p.get('position_flag'): p.get('position_l') for p in players if
                          p.get('position_flag') and p.get('position_l')}

    has_changes = False

    # 单次读取，不再重试
    redis_data = redis.hgetall(redis_key)
    if not redis_data:
        return False

    for k, v in redis_data.items():
        tid = k.decode('utf-8') if isinstance(k, bytes) else k
        if tid == trace_id: continue

        try:
            data = json.loads(v)
            pos_flag = data.get('hero_position_flag')
            if not pos_flag: continue

            pos_l = position_flag_to_l.get(pos_flag)
            if pos_l and pos_l in ['L1', 'L2', 'L3', 'L4', 'L5']:
                if game.partner_mapping.get(pos_l) != tid:
                    game.partner_mapping[pos_l] = tid
                    game.player_marks[pos_l] = 'gold'
                    logger.info(f"[{trace_id}] 认领同伴: {tid} -> {pos_l}({pos_flag})")
                    has_changes = True
        except Exception as e:
            logger.error(f"[{trace_id}] 解析同伴数据失败: {e}")

    return has_changes


def rebuild_gang_players_skeleton(game: GGGame, redis) -> None:
    """
    基于 partner_mapping 重建 gang_players 骨架 (每局执行)
    """
    # 如果已经有数据且含有手牌信息，不再重复重建
    if game.gang_players and any(p.get('hand_json') for p in game.gang_players.values()):
        logger.info(f"[{game.trace_id}] gang_players 已含有手牌数据，跳过骨架重建")
        return

    logger.info(f"[{game.trace_id}] === 开始重建 gang_players 骨架 ===")

    game.gang_players = {}

    if not game.partner_mapping:
        logger.info(f"[{game.trace_id}] partner_mapping 为空，跳过骨架重建")
        return

    game_unique_key = game.get_game_unique_key()
    if not game_unique_key:
        logger.warning(f"[{game.trace_id}] game_unique_key 为空，跳过骨架重建")
        return

    # 构建 position_l -> position_flag 映射
    players = game.get_players()
    position_l_to_flag = {}
    for player in players:
        p_l = player.get('position_l')
        p_flag = player.get('position_flag')
        if p_l and p_flag:
            position_l_to_flag[p_l] = p_flag

    # 从 Redis 获取元数据
    redis_key = f'gg_poker:{game.game_stake_level}:{game_unique_key}:game_state'
    redis_data = redis.hgetall(redis_key)

    redis_data_map = {}
    if redis_data:
        for k, v in redis_data.items():
            trace_id = k.decode('utf-8') if isinstance(k, bytes) else k
            try:
                data = json.loads(v)
                if data:
                    redis_data_map[trace_id] = data
            except:
                pass

    # 构建 gang_players 骨架
    for pos_l, trace_id in game.partner_mapping.items():
        pos_flag = position_l_to_flag.get(pos_l)
        if not pos_flag:
            logger.warning(f"[{game.trace_id}] 映射中的 pos_l={pos_l} 无法反查到 pos_flag，跳过")
            continue

        # 获取元数据
        trace_alias = None
        gg_nickname = None
        hand_json = None
        p_game_id = None
        data = redis_data_map.get(trace_id)
        if data:
            trace_alias = data.get('trace_alias')
            gg_nickname = data.get('gg_nickname')
            hand_json = data.get('hero_hand_json')
            p_game_id = data.get('game_id')

        # 构建骨架 (同时填入手牌资料)
        game.gang_players[pos_flag] = {
            'position_l': pos_l,
            'trace_id': trace_id,
            'trace_alias': trace_alias,
            'gg_nickname': gg_nickname,
            'hand_json': hand_json,
            'game_id': p_game_id,
        }

    logger.info(f"[{game.trace_id}] gang_players 骨架重建完成, 数量: {len(game.gang_players)}, 内容: {list(game.gang_players.keys())}")




def is_new_game(game: GGGame):
    game_id = game.game_id
    new_game = False
    if not game_id or game_id == '':
        new_game = True
        logger.info("Starting new game")
    else:
        # 改成通过手牌是否更换来判断是否新局
        button_change_new_game = game.check_button_changed()
        hand_change_new_game = game.check_hand_changed(game.get_hero_hand_cards())
        if hand_change_new_game:
            new_game = True
            logger.info(f"New game detected by hand change: {game.complete_hero_hands_cards} -> {game.get_hero_hand_cards()}")
        else:
            if button_change_new_game and game.has_complete_hero_hand_cards():
                new_game = True
                logger.info(f"New game detected by button change: {game.complete_hero_hands_cards} -> {game.get_hero_hand_cards()}；{game.get_current_dealer()}->{game.get_current_dealer(True)}")
    return new_game

def build_gg_result(game: GGGame):
    """New processing logic using PokerProcessor"""
    start_time = time.time()
    game_id = game.game_id
    result_json = game.ocr_result
    cropped_files = game.cropped_files
    has_invalid_cards = game.has_invalid_cards
    action_history_detail = {}
    poker_kpi = {}
    flow_data = {}
    # action_other_data={}

    ## 判断是否为新游戏
    new_game = is_new_game(game)

    try:
        poker_processor = PokerProcessor(game)

        # 检查 hero_my_turn 是否超时，在 15s、20s、25s、30s 时分别通知
        check_hero_turn_timeout(game)


        is_invalid, invalid_reason = poker_processor.precheck_image(game)
        if is_invalid:
            # 无效数据响应
            response = ResponseUtil.invalid_data(
                message="无效的游戏数据",
                invalid_reason=invalid_reason,
                game=game,
            )
            return response

        ## 检查是否有重复数据
        is_duplicate, duplicate_reason = poker_processor.is_duplicate_image(game)
        if is_duplicate and not new_game:
            logger.info(f"Duplicate image detected: {duplicate_reason}")
            return ResponseUtil.invalid_data(
                message="重复的图片",
                invalid_reason=duplicate_reason,
                game=game,
            )


        is_end_game = game.check_game_over()
        if new_game:
            game.clean_previous_state()

            if game.has_complete_hero_hand_cards():
                # 检查是否有 button 位置
                if not result_json.get('button_position_L'):
                    raise DealerButtonException(f"新局开始但未识别到庄家(Button)位置 (base_name: {game.get_base_name()})")

                logger.info(f"新游戏，尝试初始化game，window_title = {game.window_title}")
                ## 尝试初始化game
                game_id = game.initialize()  ## 初始化game实例

                # 新游戏开始，增加游戏局数计数器（除了第一次初始化）
                if game_id and game.get_games_count_on_table() > 1:
                    game.increment_games_count()

                
                poker_processor.process_init_players(game)

                # 维护同伴映射并重建 gang_players 骨架
                if game.redis:
                    partner_count = report_hero_hand_to_redis(game)
                    # 按照重构逻辑：new_game 时只上报，不阻塞建立映射，推迟到 my_turn
                    # maintain_partner_mapping(game, game.redis, max_wait_attempts=6)
                    # rebuild_gang_players_skeleton(game, game.redis)
                else:
                    logger.error('game.redis is None')


                ## 游戏刚打开的时候需要检查
                ## 如果没有同伴玩家，那么就进行+1，如果有了同伴玩家，就可以重置为0了
                if not game.has_partner_player():
                    game.logger.info("没有找到同桌玩家，数量+1")
                    game.increment_games_count_on_table_without_partner()
                else:
                    game.logger.info("找到同桌玩家，数量重置为0")
                    game.reset_games_count_on_table_without_partner()

                # 移动端版本注释掉换桌
                # game._check_need_change_table()
                # ocr_result_json = game.ocr_result

                # if ocr_result_json['window_title']:
                #     game.window_title = ocr_result_json['window_title']
                game.need_ocr_waiting_blinds = False


            else:
                return ResponseUtil.invalid_data(
                    message="无效的游戏数据",
                    invalid_reason='新游戏Hero玩家缺少完整手牌数据',
                    game=game,
                )
        # elif is_end_game:
        #     return ResponseUtil.invalid_data(
        #         message="游戏结束",
        #         invalid_reason='当前游戏已经结束',
        #         game=game,
        #     )
        else:
            game.new_game = False

        process_start = time.time()

        if not new_game:
            poker_processor.update_process_players(game)  ## 合并玩家数据
            logger.info(f"Players processing time: {(time.time() - process_start) * 1000:.2f} ms")


        # Process flow data
        flow_start = time.time()
        if game.new_game:
            if len(game.get_active_players_position_flag()) == 2:
                flow_data, real_round_flag, action_history_detail = poker_processor.process_init_flow_data_only_2_players(
                    game)
            else:
                flow_data, real_round_flag, action_history_detail = poker_processor.process_init_flow_data(game)
        else:
            # 使用poker_processor的预检查函数
            poker_processor.precheck_normal_image(game)

            flow_data, real_round_flag, action_history_detail = poker_processor.process_flow_data(game)

        logger.info(f"Flow data processing time: {(time.time() - flow_start) * 1000:.2f} ms")

        current_round_flag = game.get_street_name()
        #
        # 计算所有poker相关的KPI
        try:
            #
            poker_kpi = calculate_poker_kpi(current_round_flag, result_json)
        except Exception as e:
            ## 详细堆栈错误
            import traceback
            error_trace = traceback.format_exc()
            logger.error(f"Error calculating poker KPI: {e}")
            logger.error(f"Error trace:\n{error_trace}")

            poker_kpi = None

        # result_json['poker_kpi'] = poker_kpi

        # 安全地获取hand_tag，检查poker_kpi和hand_tag字段是否存在
        hand_tag = []
        if poker_kpi and isinstance(poker_kpi, dict) and 'hand_tag' in poker_kpi:
            hand_tag = poker_kpi['hand_tag']

        # 遍历flow_data，确保所有条目都有hand_tag字段
        if flow_data:
            for flow_item in flow_data:
                if isinstance(flow_item, dict):
                    # 如果是player-bottom-center位置，使用计算出的hand_tag
                    if flow_item.get('position') == 'player-bottom-center':
                        flow_item['hand_tag'] = hand_tag
                    # 其他位置使用空列表
                    else:
                        flow_item['hand_tag'] = []

        # Save game state
        save_start = time.time()
        poker_processor.save_game_state(game, flow_data)
        logger.info(f"Game state saving time: {(time.time() - save_start) * 1000:.2f} ms")

        total_time = time.time() - start_time
        logger.info(f"【总结】Total processing build_gg_result_new time: {total_time * 1000:.2f} ms")


        pot_size = game.get_last_action_pot_size()
        result_json['init_active_players_position_flag'] = game.state.active_players_position_flag
        result_json['pot'] = f"{str(pot_size)} BB"
        result_json['ocr_pot'] = f"{str(game.get_pot())} BB"

        ## 获取自己player-bottom-center有没有手牌
        current_hero_player = game.get_hero_player()
        if current_hero_player:
            has_hands = current_hero_player.get('has_hands', False)
            if not has_hands or len(result_json['hand_cards']) == 0:
                result_json['hands_json'] = game.complete_hero_hands_json
                result_json['hand_cards'] = game.complete_hero_hands_cards

        players = game.get_players()
        result_json['players'] = players
        result_json['player_color_marks'] = game.get_player_color_marks()
        result_json['player_marks'] = game.player_marks
        result_json['winner_detected_count'] = game.winner_detected_count
        # result_json['action_other_data'] = action_other_data

        ## 检查是否有重复数据
        is_duplicate, duplicate_reason = poker_processor.is_duplicate_data(game)
        if is_duplicate and not new_game:
            logger.info(f"Duplicate image detected: {duplicate_reason}")
            return ResponseUtil.invalid_data(
                message="重复的的游戏数据",
                invalid_reason=duplicate_reason,
                game=game,
                action_history_detail=action_history_detail,
            )

        if game.is_hero_turn():
            ## 如果hero多次决策，但是pot_size一直不变，发送飞书通知
            check_hero_pot_unchanged(game, pot_size)

        # i =1/0
        return {
            "game_id": game_id,
            "result": result_json,
            'game': {
                'button_position_L': game.button_position_L
            },
            'ocr_pot': f"{str(game.get_pot())} BB",
            "players": players,
            'unique_hash_result': game.unique_hash_result,
            'window_title': game.window_title,
            "current_round_flag": current_round_flag,
            "real_round_flag": real_round_flag,
            "poker_flow_data": flow_data,
            "duplicate": False,
            "is_start_game": new_game,
            "is_end_game": is_end_game,
            'action_history_detail': action_history_detail,
            'has_invalid_cards': has_invalid_cards,
            "hero_my_turn": game.is_hero_turn(),
            "switch_table": game.switch_table,
            "switch_table_checked": game.switch_table_checked,
            "poker_kpi": poker_kpi,
        }

    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        logger.error(f"Error in build_gg_result_new: {str(e)}")
        logger.error(f"Error trace:\n{error_trace}")

        # 异步发送飞书错误通知（不阻塞主流程）
        threading.Thread(
            target=_send_error_notification,
            args=(game, e, error_trace),
            daemon=True
        ).start()

        players = game.get_players(prev=True)
        result_json['players'] = players
        current_round_flag = game.get_street_name()
        return {
            "game_id": game_id,
            "current_round_flag": current_round_flag,
            "error": build_normal_error_response(e),
            "result": result_json,
            'action_history_detail': action_history_detail,
            "players": players,
            "poker_flow_data": flow_data,
            "poker_kpi": poker_kpi,
        }
