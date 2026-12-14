import json
import os
import threading
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Any

from recognition.util.logger import setup_logger

logger = setup_logger(__name__)

# DB 写入开关：环境变量 GAME_DATA_USE_DB=1 时同时写入 MySQL
_use_db_flag = str(os.getenv("GAME_DATA_USE_DB", "1")).strip().lower()
_use_db = _use_db_flag not in {"0", "false", "no", ""}

def _get_data_dir():
    """获取数据存储根目录（基于 upload_directory）"""
    from recognition.context.context import context
    return os.path.join(context.ggconf.upload_directory, 'data', 'flows')

# 线程锁
_lock = threading.Lock()


@dataclass
class PokerFlowData:
    id: int = None
    game_id: int = None
    table_name: str = ''
    round_flag: str = ''
    pot: str = ''
    user_cards: Any = None
    public_cards: Any = None
    user_name: str = ''
    position: int = 0
    position_flag: str = ''
    is_dealer: bool = False
    action_type: str = ''
    original_action_type: str = ''
    is_legal_raise: bool = False
    initial_amount: str = ''
    bank_roll: str = ''
    initial_chips: str = ''
    chips: str = ''
    action_amount: str = ''
    bet_amount: str = ''
    bet_history: Any = None
    total_bet: str = ''
    remain_amount: str = ''
    stack: str = ''
    amount_unit: str = ''
    batch_num: str = ''
    remark: str = ''
    unique_hash_key: str = ''
    fixed_card_position: str = ''
    screenshot_timestamp: str = ''
    ocr_timestamp: str = ''
    order_num: int = 0
    is_last: bool = False
    hand_tag: Any = None


def _ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def _get_date_dir():
    date_str = datetime.now().strftime('%Y%m%d')
    date_dir = os.path.join(_get_data_dir(), date_str)
    _ensure_dir(date_dir)
    return date_dir


def _flow_file_path(date_dir, game_id):
    return os.path.join(date_dir, f'flow_{game_id}.json')


def _load_flows(game_id) -> List[dict]:
    """加载某局游戏的所有 flow 数据"""
    if not os.path.exists(_get_data_dir()):
        return []

    date_dirs = sorted(
        [d for d in os.listdir(_get_data_dir()) if os.path.isdir(os.path.join(_get_data_dir(), d))],
        reverse=True
    )

    for date_dir_name in date_dirs:
        file_path = _flow_file_path(os.path.join(_get_data_dir(), date_dir_name), game_id)
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)

    return []


def _save_flows(game_id, flows: list):
    """保存 flow 数据"""
    date_dir = _get_date_dir()
    file_path = _flow_file_path(date_dir, game_id)
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(flows, f, ensure_ascii=False, indent=2, default=str)


def _json_dumps(obj):
    """安全 JSON 序列化"""
    if obj is None:
        return None
    return json.dumps(obj, ensure_ascii=False, default=str)


def _num(val):
    """防空字符串：如果是空字符串或 None，存入 DB 时转为 None (NULL)"""
    if val == '' or val is None:
        return None
    return val


def _save_flows_to_db(data_list: list):
    """将 flow 数据批量写入 MySQL poker_flow_table"""
    if not data_list:
        return
    try:
        from gto.log_db import create_connection
        query = """
            INSERT INTO poker_flow_table (
                game_id, table_name, round_flag, pot, user_cards, public_cards,
                user_name, position, position_flag, is_dealer, action_type, original_action_type,
                is_legal_raise, initial_amount, bank_roll, initial_chips, chips,
                action_amount, bet_amount, bet_history, total_bet, remain_amount,
                stack, amount_unit, batch_num, remark, unique_hash_key,
                fixed_card_position, screenshot_timestamp, ocr_timestamp, order_num,
                is_last, hand_tag
            ) VALUES (
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s
            )
        """
        values_list = []
        for d in data_list:
            values = (
                d.get('game_id'),
                d.get('table_name', ''),
                d.get('round_flag', ''),
                _num(d.get('pot')),
                _json_dumps(d.get('user_cards')),
                _json_dumps(d.get('public_cards')),
                d.get('user_name', ''),
                _num(d.get('position')),
                d.get('position_flag', ''),
                d.get('is_dealer', False),
                d.get('action_type', ''),
                d.get('original_action_type', ''),
                d.get('is_legal_raise', False),
                _num(d.get('initial_amount')),
                _num(d.get('bank_roll')),
                _num(d.get('initial_chips')),
                _num(d.get('chips')),
                _num(d.get('action_amount')),
                _num(d.get('bet_amount')),
                _json_dumps(d.get('bet_history')),
                _num(d.get('total_bet')),
                _num(d.get('remain_amount')),
                _num(d.get('stack')),
                d.get('amount_unit', ''),
                d.get('batch_num', ''),
                d.get('remark', ''),
                d.get('unique_hash_key', ''),
                d.get('fixed_card_position', ''),
                d.get('screenshot_timestamp'),
                d.get('ocr_timestamp'),
                _num(d.get('order_num')),
                d.get('is_last', False),
                _json_dumps(d.get('hand_tag')),
            )
            values_list.append(values)
            
        with create_connection() as conn:
            with conn.cursor() as cursor:
                cursor.executemany(query, values_list)
            conn.commit()
        logger.info(f"[DB] poker_flow_table 批量写入成功: count={len(data_list)}")
    except Exception as e:
        logger.error(f"[DB] poker_flow_table 写入失败: count={len(data_list)}, error={e}")


# flow ID 计数器
_flow_id_counter = 0
_flow_id_lock = threading.Lock()


def _get_next_flow_id():
    global _flow_id_counter
    with _flow_id_lock:
        _flow_id_counter += 1
        return _flow_id_counter


class PokerFlowService:
    def __init__(self, poker_flow_dao=None, db=None):
        """初始化（兼容旧接口签名，参数被忽略）"""
        pass

    def add_poker_data(self, data):
        """添加 poker flow 数据，支持单条 dict 或 list"""
        if isinstance(data, dict):
            data_list = [data]
        elif isinstance(data, list):
            data_list = data
        else:
            logger.warning(f"add_poker_data: unsupported data type: {type(data)}")
            return

        if not data_list:
            return

        # 取第一条的 game_id
        game_id = data_list[0].get('game_id')
        if not game_id:
            logger.warning("add_poker_data: no game_id found in data")
            return

        with _lock:
            existing = _load_flows(game_id)

            for entry in data_list:
                if 'id' not in entry or entry['id'] is None:
                    entry['id'] = _get_next_flow_id()
                existing.append(entry)

            _save_flows(game_id, existing)

        logger.info(f"Flow data saved: game_id={game_id}, count={len(data_list)}")
        
        if _use_db:
            _save_flows_to_db(data_list)

    def get_poker_data(self, filters=None, columns=None, limit=None, offset=None, order_by=None) -> List[PokerFlowData]:
        """获取 poker flow 数据"""
        if not filters:
            return []

        game_id = None
        filter_dict = {}

        if isinstance(filters, dict):
            game_id = filters.get('game_id')
            filter_dict = filters
        elif isinstance(filters, (list, tuple)):
            for f in filters:
                if len(f) >= 3 and f[0] == 'game_id':
                    game_id = f[2]

        if not game_id:
            return []

        all_flows = _load_flows(game_id)

        # 应用过滤
        results = []
        for flow in all_flows:
            match = True
            for k, v in filter_dict.items():
                if flow.get(k) != v:
                    match = False
                    break
            if match:
                try:
                    results.append(PokerFlowData(**{k: v for k, v in flow.items()
                                                    if hasattr(PokerFlowData, k)}))
                except Exception as e:
                    logger.error(f"Error converting flow data: {e}")

        # 排序
        if order_by:
            for field_name, direction in reversed(order_by):
                reverse = direction.lower() == 'desc'
                results.sort(key=lambda x: getattr(x, field_name, 0) or 0, reverse=reverse)
        else:
            results.sort(key=lambda x: x.id or 0)

        # 分页
        if offset:
            results = results[offset:]
        if limit:
            results = results[:limit]

        return results

    def update_poker_data(self, filters: dict, data: dict) -> int:
        """更新 poker flow 数据"""
        game_id = filters.get('game_id')
        if not game_id:
            return 0

        with _lock:
            all_flows = _load_flows(game_id)
            updated = 0

            for flow in all_flows:
                match = all(flow.get(k) == v for k, v in filters.items())
                if match:
                    flow.update(data)
                    updated += 1

            if updated > 0:
                _save_flows(game_id, all_flows)

        return updated
