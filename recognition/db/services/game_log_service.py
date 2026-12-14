import json
import os
import threading
from dataclasses import dataclass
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
    return os.path.join(context.ggconf.upload_directory, 'data', 'logs')

# 线程锁
_lock = threading.Lock()


@dataclass
class GameLogData:
    log_id: int = None
    game_id: int = None
    log_type: str = ''
    log_content: str = ''
    log_detail: Any = None
    create_time: str = None
    update_time: str = None
    trace_id: str = None
    session_id: int = None


def _ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def _get_date_dir():
    date_str = datetime.now().strftime('%Y%m%d')
    date_dir = os.path.join(_get_data_dir(), date_str)
    _ensure_dir(date_dir)
    return date_dir


def _log_file_path(date_dir, game_id):
    return os.path.join(date_dir, f'log_{game_id}.json')


# 日志 ID 计数器
_log_id_counter = 0
_log_id_lock = threading.Lock()


def _get_next_log_id():
    global _log_id_counter
    with _log_id_lock:
        _log_id_counter += 1
        return _log_id_counter


def _load_logs(game_id) -> List[dict]:
    """加载某局游戏的所有日志"""
    if not os.path.exists(_get_data_dir()):
        return []

    date_dirs = sorted(
        [d for d in os.listdir(_get_data_dir()) if os.path.isdir(os.path.join(_get_data_dir(), d))],
        reverse=True
    )

    for date_dir_name in date_dirs:
        file_path = _log_file_path(os.path.join(_get_data_dir(), date_dir_name), game_id)
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)

    return []


def _save_logs(game_id, logs: list):
    """保存日志数据"""
    date_dir = _get_date_dir()
    file_path = _log_file_path(date_dir, game_id)
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(logs, f, ensure_ascii=False, indent=2, default=str)


def _json_dumps(obj):
    """安全 JSON 序列化"""
    if obj is None:
        return None
    return json.dumps(obj, ensure_ascii=False, default=str)


def _save_log_to_db(log_entry: dict):
    """将游戏日志写入 MySQL game_log 表"""
    try:
        from gto.log_db import create_connection
        query = """
            INSERT INTO game_log (
                game_id, log_type, log_content, log_detail,
                create_time, update_time, trace_id, session_id
            ) VALUES (
                %s, %s, %s, %s,
                %s, %s, %s, %s
            )
        """
        values = (
            log_entry.get('game_id'),
            log_entry.get('log_type', ''),
            log_entry.get('log_content', ''),
            _json_dumps(log_entry.get('log_detail')),
            log_entry.get('create_time'),
            log_entry.get('update_time'),
            log_entry.get('trace_id'),
            log_entry.get('session_id')
        )
        with create_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, values)
            conn.commit()
        logger.info(f"[DB] game_log 写入成功: log_id={log_entry.get('log_id')}")
    except Exception as e:
        logger.error(f"[DB] game_log 写入失败: log_id={log_entry.get('log_id')}, error={e}")


class GameLogService:
    def __init__(self, game_log_dao=None, db=None):
        """初始化（兼容旧接口签名，参数被忽略）"""
        pass

    def create_log(self, game_id: int, log_type: str, log_content: str = '',
                   log_detail: Dict[str, Any] = None, trace_id: str = None,
                   session_id: int = None) -> Optional[int]:
        """创建游戏日志记录"""
        now = datetime.now().isoformat()
        log_id = _get_next_log_id()

        log_entry = {
            'log_id': log_id,
            'game_id': game_id,
            'log_type': log_type,
            'log_content': log_content,
            'log_detail': log_detail,
            'create_time': now,
            'update_time': now,
            'trace_id': trace_id,
            'session_id': session_id,
        }

        with _lock:
            existing = _load_logs(game_id)
            existing.append(log_entry)
            _save_logs(game_id, existing)

        logger.info(f"Game log saved: game_id={game_id}, type={log_type}")
        
        if _use_db:
            _save_log_to_db(log_entry)
            
        return log_id

    def get_game_logs(self, game_id: int) -> List[GameLogData]:
        """获取指定游戏的所有日志"""
        logs = _load_logs(game_id)
        results = []
        for log in logs:
            try:
                results.append(GameLogData(**{k: v for k, v in log.items()
                                              if hasattr(GameLogData, k)}))
            except Exception as e:
                logger.error(f"Error converting log data: {e}")
        return results

    def get_logs(self, filters=None, columns=None, limit=None, offset=None, order_by=None):
        """获取日志数据（简化实现）"""
        if not filters:
            return []

        game_id = None
        if isinstance(filters, dict):
            game_id = filters.get('game_id')

        if game_id:
            return self.get_game_logs(game_id)

        return []

    def get_logs_count(self, filters=None) -> int:
        """获取日志数量"""
        return len(self.get_logs(filters=filters))
