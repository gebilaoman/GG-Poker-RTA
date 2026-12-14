import json
import os
import threading
import time
from dataclasses import dataclass, asdict, field
from datetime import datetime
from typing import List, Optional, Dict, Any

from recognition.util.logger import setup_logger

logger = setup_logger(__name__)

# DB 写入开关：环境变量 GAME_DATA_USE_DB=1 时同时写入 MySQL
_use_db_flag = str(os.getenv("GAME_DATA_USE_DB", "1")).strip().lower()
_use_db = _use_db_flag not in {"0", "false", "no", ""}

def _get_data_dir():
    """获取数据存储根目录（基于 upload_directory）"""
    from recognition.context.context import context
    return os.path.join(context.ggconf.upload_directory, 'data', 'games')

# 上一次生成的 game_id，用于避免同一毫秒内重复
_last_game_id = None

# 线程锁
_lock = threading.Lock()


@dataclass
class GameData:
    game_id: str = None
    table_name: str = ''
    game_name: str = ''
    pot: float = 0
    num_players: int = 0
    current_dealer: str = ''
    players_info: Any = None
    winner_id: int = None
    winner: Any = None
    create_by: str = ''
    create_time: str = None
    update_by: str = ''
    update_time: str = None
    public_cards: Any = None
    hand_cards: Any = None
    game_type: str = 'gg'
    session_id: int = None
    trace_id: str = None
    poker_hand_id: str = None
    match_status: str = None
    match_result_text: str = None
    verify_status: str = None
    verify_note: str = None
    verify_time: str = None
    verify_by: str = None
    trace_alias: str = None
    matched_rule_names: str = None
    hero_total_bet: float = None
    hero_profit: float = None
    hand_hero_collected: float = None
    hero_equity_data: Any = None
    hero_equity_value_usd: float = None
    public_cards_match_status: str = 'unmatched'
    game_stake_level: str = None
    small_blind: float = None
    big_blind: float = None
    small_blind_stake: float = None
    big_blind_stake: float = None
    window_title: str = None
    player_marks: Any = None


def _ensure_dir(path):
    """确保目录存在"""
    os.makedirs(path, exist_ok=True)


def _get_date_dir():
    """获取当天的存储目录"""
    date_str = datetime.now().strftime('%Y%m%d')
    date_dir = os.path.join(_get_data_dir(), date_str)
    _ensure_dir(date_dir)
    return date_dir


def _generate_game_id():
    """生成毫秒级时间戳作为 game_id（线程安全，保证唯一）"""
    global _last_game_id
    with _lock:
        ts = str(int(time.time() * 1000))
        # 如果同一毫秒内生成了重复ID，末尾+1
        if ts == _last_game_id:
            ts = str(int(ts) + 1)
        _last_game_id = ts
        return ts


def _game_file_path(date_dir, game_id):
    """获取游戏数据文件路径"""
    return os.path.join(date_dir, f'game_{game_id}.json')


def _save_game_json(game_id, data: dict):
    """保存游戏数据到 JSON 文件"""
    date_dir = _get_date_dir()
    file_path = _game_file_path(date_dir, game_id)
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)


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


def _save_game_to_db(data: dict) -> Optional[int]:
    """将游戏数据写入 MySQL game 表，返回自增 ID"""
    try:
        from gto.log_db import create_connection
        query = """
            INSERT INTO game (
                table_name, game_name, pot, num_players, current_dealer,
                players_info, winner_id, winner, public_cards, hand_cards,
                create_by, create_time, update_by, update_time, game_type,
                trace_id, poker_hand_id, match_status, trace_alias,
                game_stake_level, small_blind, big_blind,
                small_blind_stake, big_blind_stake, window_title, player_marks
            ) VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s,
                %s, %s, %s, %s
            )
        """
        values = (
            data.get('table_name', ''),
            data.get('game_name', ''),
            _num(data.get('pot')),
            _num(data.get('num_players')),
            data.get('current_dealer', ''),
            _json_dumps(data.get('players_info')),
            _num(data.get('winner_id')),
            _json_dumps(data.get('winner')),
            _json_dumps(data.get('public_cards')),
            _json_dumps(data.get('hand_cards')),
            data.get('create_by', ''),
            data.get('create_time'),
            data.get('update_by', ''),
            data.get('update_time'),
            data.get('game_type', 'gg'),
            data.get('trace_id', ''),
            data.get('poker_hand_id'),
            data.get('match_status', 'unmatched'),
            data.get('trace_alias', ''),
            data.get('game_stake_level'),
            _num(data.get('small_blind')),
            _num(data.get('big_blind')),
            _num(data.get('small_blind_stake')),
            _num(data.get('big_blind_stake')),
            data.get('window_title'),
            _json_dumps(data.get('player_marks')),
        )
        with create_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, values)
                last_id = cursor.lastrowid
            conn.commit()
        logger.info(f"[DB] game 写入成功: db_id={last_id}")
        return last_id
    except Exception as e:
        logger.error(f"[DB] game 写入失败: error={e}")
        return None


def _update_game_in_db(game_id, data: dict):
    """更新 MySQL game 表中的游戏数据"""
    try:
        from gto.log_db import create_connection
        # 构建 SET 子句
        json_fields = {'players_info', 'winner', 'public_cards', 'hand_cards', 'player_marks', 'hero_equity_data'}
        set_parts = []
        values = []
        for k, v in data.items():
            if k == 'game_id':
                continue
            set_parts.append(f"{k} = %s")
            values.append(_json_dumps(v) if k in json_fields else v)
        if not set_parts:
            return
        values.append(game_id)
        query = f"UPDATE game SET {', '.join(set_parts)} WHERE game_id = %s"
        with create_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, values)
            conn.commit()
        logger.info(f"[DB] game 更新成功: game_id={game_id}")
    except Exception as e:
        logger.error(f"[DB] game 更新失败: game_id={game_id}, error={e}")


def _load_game_json(game_id) -> Optional[dict]:
    """加载游戏数据，搜索所有日期目录"""
    if not os.path.exists(_get_data_dir()):
        return None

    # 先按日期倒序搜索
    date_dirs = sorted(
        [d for d in os.listdir(_get_data_dir()) if os.path.isdir(os.path.join(_get_data_dir(), d))],
        reverse=True
    )

    for date_dir_name in date_dirs:
        file_path = _game_file_path(os.path.join(_get_data_dir(), date_dir_name), game_id)
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)

    return None


class GameService:
    def __init__(self, game_dao=None, db=None):
        """初始化 GameService（兼容旧接口签名，参数被忽略）"""
        pass

    def add_game_data(self, data: dict) -> str:
        """添加游戏数据，返回 game_id"""
        if 'game_type' not in data:
            data['game_type'] = 'gg'

        if 'create_time' not in data:
            data['create_time'] = datetime.now().isoformat()
        if 'update_time' not in data:
            data['update_time'] = datetime.now().isoformat()

        game_id = None
        if _use_db:
            db_id = _save_game_to_db(data)
            if db_id is not None:
                game_id = str(db_id)
        
        if not game_id:
            game_id = _generate_game_id()

        data['game_id'] = game_id

        _save_game_json(game_id, data)
        logger.info(f"Game data saved: game_id={game_id}")

        return game_id

    def get_game_by_id(self, game_id) -> Optional[GameData]:
        """通过 game_id 获取游戏数据"""
        data = _load_game_json(game_id)
        if data:
            try:
                return GameData(**{k: v for k, v in data.items() if hasattr(GameData, k)})
            except Exception as e:
                logger.error(f"Error converting game data: {e}")
                return None
        return None

    def get_game_data(self, filters=None, columns=None, limit=None, offset=None, order_by=None) -> List[GameData]:
        """获取游戏数据列表（简化实现，仅支持基本过滤）"""
        results = []

        if not os.path.exists(_get_data_dir()):
            return results

        date_dirs = sorted(
            [d for d in os.listdir(_get_data_dir()) if os.path.isdir(os.path.join(_get_data_dir(), d))],
            reverse=True
        )

        for date_dir_name in date_dirs:
            date_path = os.path.join(_get_data_dir(), date_dir_name)
            for fname in os.listdir(date_path):
                if not fname.startswith('game_') or not fname.endswith('.json'):
                    continue
                file_path = os.path.join(date_path, fname)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)

                    # 简单过滤
                    if filters and isinstance(filters, dict):
                        match = all(data.get(k) == v for k, v in filters.items())
                        if not match:
                            continue

                    results.append(GameData(**{k: v for k, v in data.items() if hasattr(GameData, k)}))
                except Exception as e:
                    logger.error(f"Error loading game file {file_path}: {e}")
                    continue

            if limit and len(results) >= limit:
                break

        if limit:
            results = results[:limit]

        return results

    def get_data_count(self, filters=None) -> int:
        """获取记录数"""
        return len(self.get_game_data(filters=filters))

    def update_game_data(self, filters: dict, data: dict) -> int:
        """更新游戏数据"""
        game_id = filters.get('game_id')
        if not game_id:
            logger.warning("update_game_data: no game_id in filters")
            return 0

        existing = _load_game_json(game_id)
        if not existing:
            logger.warning(f"update_game_data: game_id={game_id} not found")
            return 0

        existing.update(data)
        existing['update_time'] = datetime.now().isoformat()
        _save_game_json(game_id, existing)

        if _use_db:
            _update_game_in_db(game_id, data)

        return 1

    def update_games_batch(self, batch_updates) -> int:
        """批量更新游戏数据"""
        if not batch_updates:
            return 0

        count = 0
        for update in batch_updates:
            game_id = update.get('game_id')
            update_data = update.get('update_data', {})
            if game_id and update_data:
                result = self.update_game_data({'game_id': game_id}, update_data)
                count += result
        return count
