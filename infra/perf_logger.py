"""性能日志：每个捕获会话一个文件，写在 <数据目录>/logs/perf/。"""

import getpass
import logging
import os
import re
import stat
from datetime import datetime
from typing import Optional

from app import paths


SHARED_LOG_DIR_MODE = 0o777
SHARED_LOG_FILE_MODE = 0o666


def _ensure_path_mode(path: str, mode: int):
    """尽量把共享日志目录/文件调整为多用户可读写。"""
    if not os.path.exists(path):
        return

    current_mode = stat.S_IMODE(os.stat(path).st_mode)
    if current_mode == mode:
        return

    os.chmod(path, mode)


def _get_safe_user_name() -> str:
    """返回适合用于文件名的当前系统用户名。"""
    try:
        raw_user_name = getpass.getuser()
    except Exception:
        raw_user_name = "unknown"

    safe_user_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", raw_user_name).strip("._-")
    return safe_user_name or "unknown"


class PerfLogger:
    """
    性能日志记录工具类，用于记录各种服务的性能数据
    提供统一的日志记录接口，避免代码冗余
    """
    
    _loggers = {}  # 存储所有创建的日志记录器
    
    @classmethod
    def get_logger(cls, name: str, token: Optional[str] = None) -> logging.Logger:
        """
        获取或创建指定名称的性能日志记录器
        
        Args:
            name: 性能日志记录器名称，例如 'capture', 'action'
            token: 可选的令牌，用于标识日志文件
            
        Returns:
            logging.Logger: 配置好的日志记录器
        """
        logger_key = f"{name}_{token if token else 'global'}"
        
        # 如果该日志记录器已存在，则直接返回
        if logger_key in cls._loggers:
            return cls._loggers[logger_key]
        
        # 创建新的日志记录器
        logger = logging.getLogger(f"perf_{name}_{logger_key}")
        logger.setLevel(logging.INFO)
        logger.propagate = False  # 防止日志向上传播
        
        # 确保日志目录存在
        log_dir = str(paths.logs_dir() / "perf")
        os.makedirs(log_dir, exist_ok=True)
        _ensure_path_mode(log_dir, SHARED_LOG_DIR_MODE)

        # 为日志记录器创建唯一的日志文件
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        token_suffix = f"_{token}" if token else ""
        user_suffix = _get_safe_user_name()
        log_file = os.path.join(log_dir, f"{name}_perf_{timestamp}_{user_suffix}{token_suffix}.log")

        # 添加文件处理器
        previous_umask = os.umask(0)
        try:
            file_handler = logging.FileHandler(log_file)
        finally:
            os.umask(previous_umask)
        _ensure_path_mode(log_file, SHARED_LOG_FILE_MODE)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        
        # 记录日志启动信息
        logger.info(f"====== 开始 {name} 性能记录: {timestamp} ======")
        logger.info(f"性能日志文件: {log_file}")
        
        # 存储日志记录器以便重用
        cls._loggers[logger_key] = logger
        
        return logger
    
    @classmethod
    def cleanup_logger(cls, name: str, token: Optional[str] = None):
        """
        清理指定的日志记录器
        
        Args:
            name: 性能日志记录器名称
            token: 可选的令牌，用于标识日志文件
        """
        logger_key = f"{name}_{token if token else 'global'}"
        
        if logger_key in cls._loggers:
            logger = cls._loggers[logger_key]
            logger.info(f"====== 结束 {name} 性能记录 ======")
            
            # 清理所有处理器
            for handler in logger.handlers[:]:
                handler.close()
                logger.removeHandler(handler)
                
            # 移除记录器
            del cls._loggers[logger_key] 
