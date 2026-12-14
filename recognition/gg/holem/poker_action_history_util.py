#          已知BUG：1. 两家以上allin，不足最大allin时的底池计算有问题 2. 离桌玩家提前上桌落盲+补盲         #
#          4.8 修复BUG：1. straddle最后行动 2. preflop 后位跟注straddle或BB回到其行动的check          #
#          4.8 修复BUG：3. 新街前位第一次行动，或者后位前位下注，结束循环 4. 通过增加winner街，支持river全部过牌         #
#          4.8 修复BUG：5. SB是加注者时，不应该视同BB和Straddle在Preflop获得最终行动权         #
#          4.9 修复BUG：1. preflop 后位跟注straddle或BB回到其行动的check，只需要跟注盲注时发生         #
#          4.9 增加功能：2. call amount的逻辑从对手全量下注调整为增量，需在最终行动历史生成后，调用adjust_call_amounts         #
#          4.10 增加功能：1. 还原call amount的逻辑从对手全量下注调整为增量，需在使用行动历史之前，调用restore_call_amounts         #
#          4.10 修复BUG：2. 落盲玩家前位未加注需要有行动权         #
#          4.11 修复BUG：1. preflop在回到下注者行动，call straddle 或者 call BB，但如果已经check过，就略过         #
#          4.11 修复BUG：2. 跟注多次加注，计算差额不应该再计算之前的放盲注         #
#          4.14 修复BUG：1. classify_allin_actions应该按街分组处理         #
#          4.16 修复BUG：1. 落盲注玩家不算第一个加注行为 2. 重写Preflop无加注情况下BB和Straddle最后行动逻辑         #
#          4.17 修复BUG：1. 落盲玩家在无人加注情况下，如果已经check，则不在行动        #
#          4.17 修复BUG：2. 跨街情况下，如果current_action_player上条街已经fold，则将其置为下一个        #
#          4.18 修复BUG：1. preflop，落盲玩家应该继续行动        #
#          4.20 修复BUG：1. 改写get_players_to_act函数，改变增加行动玩家逻辑为排除非行动玩家逻辑        #
#          4.22 修复BUG：1. preflop，排除如果加注者是盲抓，且加注额是盲抓额，但已经check过        #
#          4.25 增加功能：1. 增加获取底池赔率函数get_pot_odds        #
#          5.2 增加功能：1. 增加获取弃牌玩家函数get_folded_players        #
#          5.5 增加功能：1. 增加获取当前街加注次数函数get_n_bet        #
#          5.6 修复BUG：1. classify_allin_actions和unify_allin_actions函数计算两家对决时不应该用len(action_history)，而应该用len(active_players)        #
#          5.6 修复BUG：2. 修复大小盲两家对决，会将大小盲改成raise，导致get_n_bet计算错误        #
#          5.7 增加功能：1. 获取行动历史中，最后一个加注者，加注增量相对于之前底池大小（Call平后）的比率函数get_bet_size        #
#          5.10 修复BUG：1. 修复get_bet_size函数，跨街计算上一个底池时，会限制在当条街的错误        #
#          5.12 增加功能：1. 获取翻前激进玩家的位置函数get_preflop_aggressor        #
#          5.16 增加功能：1. 获取有效玩家的SPR函数get_spr        #
#          5.19 增加功能：1. 获取给定位置玩家在给定街是否是最后加注者函数is_last_raiser        #
#          5.20 增加功能：1. 获取获取给定街是否有过加注函数is_raised_street        #

from decimal import Decimal, getcontext, ROUND_HALF_UP

getcontext().prec = 12
getcontext().rounding = ROUND_HALF_UP

def D(x):
    """安全转换为 Decimal"""
    try:
        return Decimal(str(x))
    except Exception:
        return Decimal(0)

def money(x):
    """统一两位精度返回 float"""
    return float(D(x).quantize(Decimal("0.01")))

class PokerActionHistory:
    def __init__(self, street, position, action, amount, stack, pot_size, is_legal_raise=None,original_action=None):
        """
        :param street: 牌局阶段，例如: 'preflop', 'flop', 'turn', 'river'
        :param position: 玩家位置，例如: 'SB', 'BB', 'UTG', 'MP', 'CO', 'BTN'
        :param action: 玩家行动，例如: 'raise', 'call', 'check', 'fold', 'legal allin', 'illegal allin'
        :param amount: 操作金额（如加注、跟注、盲注等金额），单位为 BB
        :param stack: 玩家后手筹码量，单位为 BB
        :param pot_size: 底池大小，单位为 BB
        :param is_legal_raise: 是否是有效加注（满足最小加注额规则），仅对 raise/allin 行动有效
        """
        self.original_action = original_action
        self.street = street
        self.position = position
        self.action = action
        self.amount = amount
        self.stack = stack
        self.pot_size = pot_size
        self.is_legal_raise = is_legal_raise

    def __repr__(self):
        return f"PokerActionHistory(street='{self.street}', position='{self.position}', action='{self.action}', " \
               f"amount={self.amount}, stack={self.stack}, pot_size={self.pot_size}, is_legal_raise={self.is_legal_raise})"

    def to_dict(self):
        """
        将对象转换为可序列化的字典格式
        """
        return {
            'street': self.street,
            'position': self.position,
            'action': self.action,
            'original_action': self.original_action,
            'amount': self.amount,
            'stack': self.stack,
            'pot_size': self.pot_size,
            'is_legal_raise': self.is_legal_raise
        }


# 6人桌各个位置的行动顺序
position_action_seq = ['SB', 'BB', 'UTG', 'MP', 'CO', 'BTN']

# 德州扑克的各条街
streets = ['preflop', 'flop', 'turn', 'river', 'winner']

# 德州扑克的行动
actions = ['blind', 'straddle', 'raise', 'call', 'check', 'fold', 'legal allin', 'illegal allin']


# 获取上一条街
def get_previous_street(target_street):
    index = streets.index(target_street) if target_street in streets else -1
    if index == -1 or index == 0:
        return None
    return streets[index - 1]


# 提取获取最后一个行动相关信息的通用函数
def get_last_action_info(action_history, key):
    if not action_history:
        return None
    last_action = action_history[-1]
    return getattr(last_action, key)


# 提取获取指定位置最后一个行动相关信息的通用函数
def get_last_action_info_by_position(action_history, target_position, key):
    # 过滤出目标位置玩家的所有行动
    position_actions = [action for action in action_history if action.position == target_position]

    # 如果没有找到该位置的行动，返回 None
    if not position_actions:
        return None

    # 获取最后一个行动
    last_action = position_actions[-1]

    # 返回指定的属性值
    return getattr(last_action, key, None)


# 已知行动历史中最后一个行动的街
def get_last_action_street(action_history):
    return get_last_action_info(action_history, "street")


# 已知行动历史中最后一个行动的玩家
def get_last_action_player(action_history, target_street):
    straddle_actions = [action for action in action_history if action.action == 'straddle']
    # 有两个以上盲抓时，取更大盲抓玩家的位置
    if target_street == 'preflop' and len(straddle_actions) >= 2:
        max_amount_action = max(straddle_actions, key=lambda x: x.amount)
        return max_amount_action.position
    # 有一个以上落盲注上桌时，取大盲的位置
    elif target_street == 'preflop' and all(action.action == 'blind' for action in action_history) and len(
            action_history) >= 3:
        return 'BB'
    # 除以上情况外，取历史行动中最后的玩家位置
    else:
        return get_last_action_info(action_history, "position")


# 已知行动历史中最后的底池大小
def get_last_pot_size(action_history):
    return get_last_action_info(action_history, "pot_size")


# 获取当前街最后一个合法加注额
def get_last_bet_amount(action_history, target_street):
    for action in reversed(action_history):
        if action.street == target_street and action.action in ['blind', 'straddle', 'raise', 'legal allin']:
            return action.amount
    return None


# 获取当前街的最小合法加注额
def get_min_raise_amount(action_history, target_street):
    """
    计算当前街的最小合法加注额
    规则：
    - 翻牌前首个加注：加注额 >= 2 * BB (或 2 * straddle)
    - 翻牌后首次加注：最小加注 = 对方下注额 * 2
    - 已有加注（3-Bet等）：最小加注 = 上次加注额 + (上次加注额 - 上上次下注额)
    
    :return: (min_raise_amount, last_bet_amount, previous_bet_amount) 元组
    """
    street_actions = [action for action in action_history if action.street == target_street]
    
    # 收集当前街的所有下注/加注行动（按顺序）
    bet_actions = ['blind', 'straddle', 'raise', 'legal allin', 'illegal allin']
    bet_history = [action for action in street_actions if action.action in bet_actions]
    
    if target_street == 'preflop':
        # 找到 BB 或最大的 straddle 作为初始基准
        bb_amount = D(1)  # 默认 BB = 1
        max_straddle_amount = D(0)
        
        for action in street_actions:
            if action.action == 'blind' and action.position == 'BB':
                bb_amount = D(action.amount)
            elif action.action == 'straddle':
                max_straddle_amount = max(max_straddle_amount, D(action.amount))
        
        # 基准额度：有 straddle 用 straddle，否则用 BB
        base_amount = max_straddle_amount if max_straddle_amount > D(0) else bb_amount
        
        # 筛选出真正的加注行动（不包括 blind 和 straddle）
        raise_actions = [action for action in bet_history 
                        if action.action in ['raise', 'legal allin', 'illegal allin']]
        
        if len(raise_actions) == 0:
            # 首个加注：最小加注 = 2 * base_amount
            return (money(base_amount * 2), money(base_amount), D(0))
        elif len(raise_actions) == 1:
            # 第二个加注（3-bet）：增量 = 首次加注额 - base_amount
            last_raise = D(raise_actions[0].amount)
            increment = last_raise - base_amount
            min_raise = last_raise + increment
            return (money(min_raise), money(last_raise), money(base_amount))
        else:
            # 后续加注：增量 = 最后一次加注额 - 前一次加注额
            last_raise = D(raise_actions[-1].amount)
            prev_raise = D(raise_actions[-2].amount)
            increment = last_raise - prev_raise
            min_raise = last_raise + increment
            return (money(min_raise), money(last_raise), money(prev_raise))
    else:
        # Flop/Turn/River
        # 筛选出下注/加注行动
        bet_raise_actions = [action for action in bet_history 
                            if action.action in ['raise', 'legal allin', 'illegal allin']]
        
        if len(bet_raise_actions) == 0:
            # 还没有人下注/加注，首次下注没有最小限制（实际上可以任意金额）
            # 但如果是加注（面对下注），最小加注 = 下注额 * 2
            return (D(0), D(0), D(0))
        elif len(bet_raise_actions) == 1:
            # 首次加注：增量 = 下注额，最小加注 = 下注额 * 2
            last_bet = D(bet_raise_actions[0].amount)
            min_raise = last_bet * 2
            return (money(min_raise), money(last_bet), D(0))
        else:
            # 后续加注：增量 = 最后一次加注额 - 前一次加注额
            last_raise = D(bet_raise_actions[-1].amount)
            prev_raise = D(bet_raise_actions[-2].amount)
            increment = last_raise - prev_raise
            min_raise = last_raise + increment
            return (money(min_raise), money(last_raise), money(prev_raise))


# 得到不能再行动的玩家
def get_no_new_action_players(action_history):
    return list(set(action.position for action in action_history
                    if action.action in ('fold', 'legal allin', 'illegal allin')))


# 得到已经弃牌的玩家
def get_folded_players(action_history):
    return list(set(action.position for action in action_history
                    if action.action in ('fold')))


# 获取当前行动玩家的后手筹码量
def get_player_stack(current_action_player, active_players, active_player_stacks):
    try:
        index = active_players.index(current_action_player)
        return active_player_stacks[index]
    except ValueError:
        print(f"错误：当前行动玩家 {current_action_player} 不在有效玩家列表中。")
        return None


# 获取仍需要行动的玩家
def get_players_to_act(action_history, active_players, target_street):
    street_actions = [action for action in action_history if action.street == target_street]

    last_raise_action = next((action for action in reversed(street_actions)
                              if (action.action == 'blind' and action.position == 'BB') or
                              action.action in ['straddle', 'raise', 'legal allin']), None)
    last_raise_amount = D(last_raise_action.amount) if last_raise_action else D(0)
    last_raiser = last_raise_action.position if last_raise_action else None

    folded_players = get_no_new_action_players(action_history)

    checked_players = [action.position for action in street_actions
                       if action.action == 'check']

    called_players = [action.position for action in street_actions
                      if action.action == 'call' and D(action.amount) == last_raise_amount]

    # 落盲注玩家
    blinded_players = [action.position for action in street_actions
                       if
                       action.action == 'blind' and target_street == 'preflop' and action.position not in ['SB', 'BB']]

    # 先找出所有符合条件的 action 中的最大 bet_amount
    max_straddle_amount = max([D(action.amount) for action in street_actions
                               if action.action == 'straddle' and target_street == 'preflop'], default=D(0))

    # 使用列表推导式，并且加入对 bet_amount 的判断
    straddle_players = [action.position for action in street_actions
                        if action.action == 'straddle' and target_street == 'preflop'
                        and D(action.amount) == max_straddle_amount]

    players_to_act = []
    players_to_deny = []
    last_action_index = -1
    if street_actions:
        if target_street == 'preflop' and all(action.action == 'blind' for action in action_history) and len(
                action_history) >= 3:
            last_action_player = 'BB'
            last_action_index = position_action_seq.index(last_action_player)
        else:
            last_action_player = street_actions[-1].position
            last_action_index = position_action_seq.index(last_action_player)

    for i in range(len(position_action_seq)):
        index = (last_action_index + i + 1) % len(position_action_seq)
        player = position_action_seq[index]
        if player in active_players:
            # 排除已经弃牌的玩家
            if player in folded_players:
                players_to_deny.append(player)
            if last_raise_amount == D(0):
                # 如果本条街没有加注，则排除已经行动过的玩家
                if player in [action.position for action in street_actions]:
                    players_to_deny.append(player)
            else:
                # 如果本条街只有盲注，则排除已经check过的落盲玩家
                if target_street == 'preflop' and last_raise_amount == D(1) and player in blinded_players and player in checked_players:
                    players_to_deny.append(player)
                # preflop，如果加注者是盲抓，且加注额是盲抓额，但已经check过
                elif target_street == 'preflop' and last_raise_amount == max_straddle_amount and player in straddle_players and player in checked_players:
                    players_to_deny.append(player)
                # 如果本条街有加注，则排除已经跟注过的玩家
                if player in called_players:
                    players_to_deny.append(player)

    for i in range(len(position_action_seq)):
        index = (last_action_index + i + 1) % len(position_action_seq)
        player = position_action_seq[index]
        if player in active_players:
            # 剩余玩家
            if player not in players_to_deny:
                # 本条街没有加注
                if last_raise_amount == D(0):
                    players_to_act.append(player)
                # preflop，如果加注者是大盲，且加注额是盲注，且没有check过
                elif target_street == 'preflop' and last_raise_amount == D(1) and player == last_raiser and player not in checked_players:
                    players_to_act.append(player)
                # preflop，如果加注者是盲抓，且加注额是盲抓额
                elif target_street == 'preflop' and last_raise_amount == max_straddle_amount and player in straddle_players:
                    players_to_act.append(player)
                # 本条街有加注，排除加注者
                elif last_raise_amount > D(0) and player != last_raiser:
                    players_to_act.append(player)

    # print(target_street, players_to_deny, players_to_act)

    return players_to_act


# 获取玩家在指定街的最终下注额
def get_player_last_bet_amount(action_history, target_player, target_street):
    for action in reversed(action_history):
        if action.street == target_street and action.position == target_player and action.action in [
            'blind', 'straddle', 'raise', 'call', 'legal allin', 'illegal allin'
        ]:
            return action.amount
    return 0


# 获取玩家行动历史
def get_new_action_history(action_history, current_street, player_to_act, active_players, last_bet_amount,
                           last_pot_size, old_active_player_stacks, new_active_player_stacks):
    old_stack = D(get_player_stack(player_to_act, active_players, old_active_player_stacks))
    new_stack = D(get_player_stack(player_to_act, active_players, new_active_player_stacks))
    bet_total = D(get_player_last_bet_amount(action_history, player_to_act, current_street))
    stack_change = old_stack + bet_total - new_stack

    street_actions = [action for action in action_history if action.street == current_street]
    # 落盲注玩家不算第一个加注行为
    last_raise_action = next((action for action in reversed(street_actions)
                              if (action.action == 'blind' and action.position == 'BB') or
                              action.action in ['straddle', 'raise', 'legal allin']), None)
    last_raise_amount_decimal = D(last_raise_action.amount) if last_raise_action else D(0)
    last_raiser = last_raise_action.position if last_raise_action else None

    # 落盲注玩家
    blinded_players = [action.position for action in street_actions
                       if
                       action.action == 'blind' and action.street == 'preflop' and action.position not in ['SB', 'BB']]

    # print(player_to_act, old_stack, new_stack, last_raise_amount, last_raiser, blinded_players)
    # //TODO
    actions_mapping = {
        old_stack == new_stack and D(last_bet_amount) == D(0): ('check', D(0)),
        old_stack == new_stack and D(last_bet_amount) > D(0): ('fold', D(0)),
        # preflop在回到下注者行动，call straddle 或者 call BB，但如果已经check过，就略过
        stack_change == D(last_bet_amount) and D(last_bet_amount) > D(0) and new_stack > D(0) and player_to_act == last_raiser: (
            'check', D(0)),
        stack_change == D(last_bet_amount) and D(last_bet_amount) > D(0) and new_stack > D(0) and player_to_act != last_raiser: (
            'call', stack_change),

        stack_change == (D(last_bet_amount)-D(0.1)) and D(last_bet_amount) > D(0) and new_stack > D( 0) and player_to_act != last_raiser: (
            'call', stack_change), ### 绿色德扑用的，兼容3.3---3.2这样的call
        stack_change == (D(last_bet_amount)+D(0.1)) and D(last_bet_amount) > D(0) and new_stack > D(
            0) and player_to_act != last_raiser: (
            'call', stack_change),  ### Vmos德扑用的，兼容5.2---5.3这样的call

        # 轮到落盲注行动，但之前没有加注，本身也没有加注
        old_stack == new_stack and D(last_bet_amount) == D(1) and player_to_act in blinded_players: ('check', D(0)),
        stack_change < D(last_bet_amount) and new_stack == D(0): ('illegal allin', stack_change),
        (stack_change-D(0.1)) > D(last_bet_amount) and new_stack > D(0): ('raise', stack_change),
        stack_change > D(last_bet_amount) and new_stack == D(0): ('legal allin', stack_change)
    }

    for condition, (action_type, amount) in actions_mapping.items():
        if condition:
            # 计算 is_legal_raise（对 straddle/raise/legal allin/illegal allin 有效）
            is_legal_raise = None
            if action_type == 'straddle':
                # straddle 由 GG 平台保证是合法加注
                is_legal_raise = True
            elif action_type in ['raise', 'legal allin', 'illegal allin']:
                # 获取最小合法加注额
                min_raise_amount, _, _ = get_min_raise_amount(action_history, current_street)
                # 判断当前加注额是否满足最小加注额
                is_legal_raise = (D(amount) >= D(min_raise_amount))
            
            new_action = PokerActionHistory(
                street=current_street,
                position=player_to_act,
                action=action_type,
                amount=money(amount),
                stack=money(new_stack),
                pot_size=money(D(last_pot_size) + old_stack - new_stack) if amount > D(0) else money(D(last_pot_size)),
                is_legal_raise=is_legal_raise
            )
            action_history.append(new_action)
            break

    return action_history


# 根据已知行动历史，当前街，当前行动玩家，有效玩家，新旧后手筹码量更新行动历史
def update_action_history(action_history, current_street, current_action_player, active_players,
                          old_active_player_stacks,
                          new_active_player_stacks):
    last_action_street = get_last_action_street(action_history)
    if last_action_street == current_street:
        players_to_act = get_players_to_act(action_history, active_players, current_street)
        no_new_action_players = get_no_new_action_players(action_history)

        street_actions = [action for action in action_history if action.street == current_street]

        # 落盲注玩家
        blinded_players = [action.position for action in street_actions
                           if action.action == 'blind' and action.street == 'preflop' and action.position not in ['SB',
                                                                                                                  'BB']]
        # 过牌玩家
        checked_players = [action.position for action in street_actions
                           if action.street == 'preflop' and action.action == 'check']

        # 先找出所有符合条件的 action 中的最大 bet_amount
        max_straddle_amount = max([action.amount for action in street_actions
                                   if action.action == 'straddle' and current_street == 'preflop'], default=0)

        # 使用列表推导式，并且加入对 bet_amount 的判断
        straddle_players = [action.position for action in street_actions
                            if action.action == 'straddle' and current_street == 'preflop'
                            and action.amount == max_straddle_amount]

        for player_to_act in players_to_act:

            # 如果落盲玩家还没有过牌，则不能终止循环
            blinded_player_checked = True if (
                                                         player_to_act in blinded_players and player_to_act in checked_players) or (
                                                         player_to_act not in blinded_players) else False

            # 如果盲抓玩家还没有过牌，则不能终止循环
            straddled_player_checked = True if (
                                                           player_to_act in straddle_players and player_to_act in checked_players) or (
                                                           player_to_act not in straddle_players) else False

            blinded_player_checked, straddled_player_checked = True, True

            # print(player_to_act, blinded_player_checked, straddled_player_checked)

            if player_to_act == current_action_player and blinded_player_checked and straddled_player_checked:
                break
            if player_to_act not in no_new_action_players:
                last_pot_size = get_last_pot_size(action_history)
                last_bet_amount = get_last_bet_amount(action_history, current_street)
                last_bet_amount = 0 if last_bet_amount is None else last_bet_amount
                action_history = get_new_action_history(action_history, current_street, player_to_act, active_players,
                                                        last_bet_amount, last_pot_size, old_active_player_stacks,
                                                        new_active_player_stacks)
    else:
        previous_street = get_previous_street(current_street)
        # 处理连过两条街的情况
        if previous_street != last_action_street:
            last_action_street = previous_street
        players_to_act = get_players_to_act(action_history, active_players, last_action_street)
        no_new_action_players = get_no_new_action_players(action_history)

        for player_to_act in players_to_act:
            if player_to_act not in no_new_action_players:
                last_pot_size = get_last_pot_size(action_history)
                last_bet_amount = get_last_bet_amount(action_history, last_action_street)
                last_bet_amount = 0 if last_bet_amount is None else last_bet_amount
                action_history = get_new_action_history(action_history, last_action_street, player_to_act,
                                                        active_players,
                                                        last_bet_amount, last_pot_size, old_active_player_stacks,
                                                        new_active_player_stacks)
                index = active_players.index(player_to_act)
                old_active_player_stacks[index] = new_active_player_stacks[index]

        players_to_act = get_players_to_act(action_history, active_players, current_street)
        no_new_action_players = get_no_new_action_players(action_history)

        # print(current_street, players_to_act, no_new_action_players, current_action_player)

        # 需要处理，如果current_action_player上条街已经fold，则将其置为下一个
        if current_action_player in no_new_action_players and len(players_to_act) != 0:
            current_action_player = players_to_act[0]

        for player_to_act in players_to_act:

            street_actions = [action for action in action_history if action.street == current_street]
            last_raise_action = next((action for action in reversed(street_actions)
                                      if action.action in ['raise', 'legal allin', 'illegal allin']), None)
            last_raise_amount = last_raise_action.amount if last_raise_action else 0
            last_raiser = last_raise_action.position if last_raise_action else None

            # 新街前位第一次行动，或者有加注
            if player_to_act == current_action_player and sum(old_active_player_stacks) == sum(
                    new_active_player_stacks):
                break
            # 新街后位面对前位下注
            if player_to_act == current_action_player and sum(old_active_player_stacks) != sum(
                    new_active_player_stacks) and street_actions != []:
                break
            if player_to_act not in no_new_action_players:
                last_pot_size = get_last_pot_size(action_history)
                last_bet_amount = get_last_bet_amount(action_history, current_street)
                last_bet_amount = 0 if last_bet_amount is None else last_bet_amount
                action_history = get_new_action_history(action_history, current_street, player_to_act, active_players,
                                                        last_bet_amount, last_pot_size, old_active_player_stacks,
                                                        new_active_player_stacks)


# 统一行动历史的allin
def unify_allin_actions(action_history, active_players):
    # 统一allin
    for action in action_history:
        if action.action in ['illegal allin', 'legal allin']:
            action.original_action = action.action
            action.action = 'all_in'

    # 两家对决，将前两个行动改成blind
    if len(active_players) == 2:
        for i in range(min(2, len(action_history))):
            action_history[i].action = 'blind'

    return action_history


# 分类行动历史的allin
def classify_allin_actions(action_history, active_players):
    # 按街分组处理
    street_actions = {}
    for action in action_history:
        if action.street not in street_actions:
            street_actions[action.street] = []
        street_actions[action.street].append(action)

    for street, actions in street_actions.items():
        last_valid_action_amount = None
        for i, action in enumerate(actions):
            if action.action == 'all_in':
                if last_valid_action_amount is not None:
                    if action.amount < last_valid_action_amount:
                        action.action = 'illegal allin'
                    elif action.amount > last_valid_action_amount:
                        action.action = 'legal allin'
                else:
                    action.action = 'legal allin'
            if action.action in ['raise', 'blind', 'legal allin']:
                last_valid_action_amount = action.amount
            elif action.street == street and action.action == 'straddle':
                if last_valid_action_amount is None or action.amount > last_valid_action_amount:
                    last_valid_action_amount = action.amount

    # 两家对决，将前两个行动改成 raise
    if len(active_players) == 2:
        for i in range(min(2, len(action_history))):
            action_history[i].action = 'raise'

    return action_history


# 调整action_history中call的amount，对齐实际业务和GG
# raise 是当前街的总和
# 玩家的累计下注
def adjust_call_amounts(action_history):
    street_actions = {}
    # 按牌局阶段分组
    for action in action_history:
        if action.street not in street_actions:
            street_actions[action.street] = []
        street_actions[action.street].append(action)

    for street, actions in street_actions.items():
        # 记录每个玩家在当前牌局阶段的累计下注
        player_total_bets = {}
        # 记录每个玩家在当前牌局阶段的最后行动
        player_last_action = {}
        # 记录当前牌局阶段的最大下注
        current_max_bet = 0

        for action in actions:
            if action.action in ['blind', 'straddle', 'raise', 'legal allin']:
                # 更新最大下注
                current_max_bet = max(current_max_bet, action.amount)
                if action.action == 'raise':
                    # 如果是 raise 动作，直接更新该玩家的累计下注为当前 raise 的金额
                    player_total_bets[action.position] = D(action.amount)
                else:
                    # 对于其他动作（如 blind、straddle、legal allin），累加下注金额
                    player_total_bets[action.position] = player_total_bets.get(action.position, D(0)) + D(action.amount)
                # 更新玩家的最后行动
                player_last_action[action.position] = action.action
            elif action.action == 'call':
                player_bet_so_far = player_total_bets.get(action.position, D(0))
                # 计算需要额外跟注的金额
                new_amount = D(current_max_bet) - D(player_bet_so_far)
                action.amount = money(new_amount)
                # 更新玩家的累计下注
                player_total_bets[action.position] = D(player_bet_so_far) + new_amount
                # 更新玩家的最后行动
                player_last_action[action.position] = action.action

    return action_history


# 还原action_history中call的amount，适应代码逻辑
def restore_call_amounts(action_history):
    street_actions = {}
    # 按牌局阶段分组
    for action in action_history:
        if action.street not in street_actions:
            street_actions[action.street] = []
        street_actions[action.street].append(action)

    for street, actions in street_actions.items():
        # 记录每个玩家在当前牌局阶段的累计下注
        player_total_bets = {}
        # 记录当前牌局阶段的最大下注
        current_max_bet = 0

        for action in actions:
            if action.action in ['blind', 'straddle', 'raise', 'legal allin']:
                # 更新最大下注
                current_max_bet = max(current_max_bet, action.amount)
                # 更新玩家的累计下注
                player_total_bets[action.position] = player_total_bets.get(action.position, D(0)) + D(action.amount)
            elif action.action == 'call':
                player_bet_so_far = player_total_bets.get(action.position, D(0))
                # 还原 call 动作的 amount 为对手下注的全量
                action.amount = current_max_bet
                # 更新玩家的累计下注
                player_total_bets[action.position] = D(player_bet_so_far) + D(current_max_bet)

    return action_history


# 获取指定街和位置的下注额，如果行动历史中没有，则返回0
def get_last_amount(action_history, street, position):
    last_amount = 0
    for action in action_history:
        if action.street == street and action.position == position:
            last_amount = action.amount
    return last_amount

# 获取指定街道和位置的历史下注额，跳过check、fold操作
def get_last_total_bet_amount(action_history, street, position):
    last_amount = 0
    for action in action_history:
        if action.street == street and action.position == position and action.action not in ['check', 'fold']:
            last_amount = action.amount
    return last_amount

# 获取指定街对手的下注额列表
def get_last_bet_amounts(action_history, current_street, current_action_player):
    valid_actions = ['raise', 'straddle', 'blind', 'legal allin', 'illegal allin', 'call']
    result = []
    for action in reversed(action_history):
        if action.street == current_street and action.position != current_action_player:
            if action.action in valid_actions:
                result.append(action.amount)

    return result


# Json格式转换
def json_to_action_history(json_data):
    action_history = []
    for action in json_data:
        action_history.append(PokerActionHistory(**action))
    return action_history


# 获取底池赔率
def get_pot_odds(current_street, current_action_player, active_players, active_player_stacks, action_history):
    # 获取行动历史中最后的底池大小
    last_pot_size = get_last_pot_size(action_history)

    # 获取当前行动玩家已下注筹码量
    player_total_amount = get_player_last_bet_amount(action_history, current_action_player, current_street)

    # 获取当前行动玩家的后手筹码量
    player_stack = get_player_stack(current_action_player, active_players, active_player_stacks)

    # 当前玩家有效筹码总额
    player_active_stack = player_total_amount + player_stack

    # 获取指定街最后的下注额列表
    last_bet_amounts = get_last_bet_amounts(action_history, current_street, current_action_player)

    # print(player_total_amount, player_stack, player_active_stack, last_bet_amounts)

    # 获取不再行动的玩家
    no_new_action_players = get_no_new_action_players(action_history)

    # 如果当前玩家不再行动，或者Hero在当前街前面没有加注行动
    if current_action_player in no_new_action_players or not last_bet_amounts:
        return None
    # 如果已下注大于等于最大下注，说明当前行动玩家是加注者
    elif player_total_amount >= max(last_bet_amounts):
        return None
    # 如果已下注+后手筹码量大于等于最大下注，底池大小有效
    elif player_active_stack >= max(last_bet_amounts):
        stack_to_call = max(last_bet_amounts) - player_total_amount
        return float(D(stack_to_call) / (D(last_pot_size) + D(stack_to_call)))
    # 如果已下注+后手筹码量小于最大下注，底池大小无效
    else:
        # 有效底池大小减掉对手下注额大于后手筹码量的部分
        active_pot_size = last_pot_size
        for bet_amount in last_bet_amounts:
            if bet_amount > player_stack:
                active_pot_size = active_pot_size - (bet_amount - player_active_stack)

        # print(active_pot_size, last_pot_size)

        return float(D(player_stack) / (D(active_pot_size) + D(player_stack)))


# 获取行动历史中，最后一个加注者，加注增量相对于之前底池大小（Call平后）的比率
def get_bet_size(action_history, current_street):
    bet_actions = ['raise', 'straddle', 'blind', 'legal allin']
    action_count = 0
    last_bet_position = None
    last_bet_amount = 0
    last_pot_size = 0
    last_before_bet_amount = 0
    last_before_pot_size = 0

    for action in reversed(action_history):
        if action.street == current_street and action.action in bet_actions:
            if action_count == 0:
                last_bet_position = action.position
                last_bet_amount = action.amount
                last_pot_size = action.pot_size
                action_count += 1
            elif action_count == 1:
                last_before_bet_amount = action.amount
                break

    action_count = 0
    for action in reversed(action_history):
        if action_count == 1:
            last_before_pot_size = action.pot_size
            break

        # 需要取到最后一个加注前面的底池，如果最后加注后面有人跟注，则会被排除
        if action.action in bet_actions:
            action_count += 1

    # 已经下注额

    # print(last_bet_amount, last_pot_size, last_before_pot_size)

    called_amount = last_bet_amount - (last_pot_size - last_before_pot_size)
    # 增量加注额
    raise_amount = last_bet_amount - last_before_bet_amount + called_amount
    # 需要先Call平的额
    to_call_amount = last_before_bet_amount - called_amount

    # print(raise_amount, called_amount, to_call_amount, (last_before_pot_size + to_call_amount))

    # 下注尺度 = 增量加注额 / （加注之前的底池 + 需要先Call平的部分）
    if last_before_pot_size + to_call_amount > 0:
        return float(D(raise_amount) / (D(last_before_pot_size) + D(to_call_amount)))
    else:
        return None


# 获取当前街的加注次数
def get_n_bet(current_street, action_history):
    # 两家对决，将前两个行动改成blind
    positions = set([action.position for action in action_history])
    if len(positions) == 2:
        for i in range(min(2, len(action_history))):
            action_history[i].action = 'blind'

    # 筛选出当前街的加注动作并计数（只统计合法加注，即 is_legal_raise=True）
    n_bet = sum(1 for action in action_history if
                action.street == current_street and 
                action.action in ['straddle', 'raise', 'legal allin'] and 
                action.is_legal_raise == True)

    # 定义加注次数对应的字符串列表
    bet_strings = ['no bet', 'bet', '3-bet', '4-bet', '5-bet', '6-bet', '7-bet', '8-bet']
    # 确保索引不越界
    index = min(n_bet, len(bet_strings) - 1)
    return bet_strings[index]


# 获取翻前激进玩家的位置
def get_preflop_aggressor(action_history):
    bet_actions = ['raise', 'straddle', 'legal allin']
    preflop_aggressor = ''

    for action in reversed(action_history):
        if action.street == 'preflop' and action.action in bet_actions:
            preflop_aggressor = preflop_aggressor + action.position + ';'

    return preflop_aggressor


# 获取给定位置玩家在给定街是否是最后加注者
def is_last_raiser(action_history, target_position, target_street):
    for action in reversed(action_history):
        if action.action == 'raise' and action.street == target_street:
            if action.position == target_position:
                return True
            break

    return False


# 获取给定街是否有过加注
def is_raised_street(action_history, target_street):
    for action in reversed(action_history):
        if action.action == 'raise' and action.street == target_street:
            return True

    return False


# 获取有效玩家的SPR
def get_spr(action_history, active_players):
    positon_spr = []

    # 已经弃牌的玩家
    folded_players = get_folded_players(action_history)

    # 获取行动历史中最后的底池大小
    last_pot_size = get_last_pot_size(action_history)

    for position in active_players:

        if position not in folded_players:
            stack = get_last_action_info_by_position(action_history, position, 'stack')

            positon_spr.append(position + ':' + str(float(D(stack) / D(last_pot_size))))

    return positon_spr


# 根据action_history获取下一个行动序列
def get_next_action_sequence(action_history, active_players_position_flag, current_street):
    """
    根据action_history中的最后一个行动者，重新排列active_players_position_flag列表
    从最后一个行动者的下一个位置开始排序
    
    Args:
        action_history: 行动历史列表
        active_players_position_flag: 当前活跃玩家位置标识列表
        current_street: 当前街道
        
    Returns:
        list: 重新排列的玩家位置标识列表，从下一个应该行动的玩家开始
    """
    if not action_history or not active_players_position_flag:
        return active_players_position_flag
    
    # 获取当前街道的最后一个行动者
    last_action_player = None
    for action in reversed(action_history):
        if action.street == current_street:
            last_action_player = action.position
            break
    
    # 如果没有找到当前街道的行动者，返回原列表
    if not last_action_player or last_action_player not in active_players_position_flag:
        return active_players_position_flag
    
    # 找到最后行动者在列表中的位置
    last_action_index = active_players_position_flag.index(last_action_player)
    
    # 重新排列列表，从最后行动者的下一个位置开始
    next_action_sequence = []
    for i in range(1, len(active_players_position_flag)):
        next_index = (last_action_index + i) % len(active_players_position_flag)
        next_action_sequence.append(active_players_position_flag[next_index])
    
    # 将最后行动者放在列表末尾（如果需要的话）
    next_action_sequence.append(last_action_player)
    
    return next_action_sequence


# Json格式转换
def json_to_action_history(json_data):
    action_history = []
    for action in json_data:
        action_history.append(PokerActionHistory(**action))
    return action_history
