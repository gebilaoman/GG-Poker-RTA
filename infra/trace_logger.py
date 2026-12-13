"""追踪日志：每个捕获会话一个文件，写在 <数据目录>/logs/game_trace/。

TraceRoutingHandler 把带 trace_id 的业务日志同时写进对应的追踪日志文件。
"""

import logging
import os
from datetime import datetime
from typing import Optional
import contextvars
import re
import copy

from app import paths

class TraceRoutingHandler(logging.Handler):
    """
    将所有核心业务打出的日志（app.log）旁路输出到匹配的 trace_id 专属日志文件中。
    匹配规则：
    1. 当前执行上下文（ContextVar）中包含 trace_id（如 gg_process_util 同步流程）
    2. 或日志文本（message）中包含 trace_id（如跨模块网络请求的 gto_service）
    """
    def emit(self, record):
        # 避免递归处理 trace_ 专属 logger
        if record.name.startswith("trace_"):
            return
            
        try:
            msg = self.format(record)
        except Exception:
            msg = record.getMessage()
            
        try:
            ctx_trace_id = TraceLogger.current_trace_id.get()
        except LookupError:
            ctx_trace_id = None
            
        try:
            # 遍历所有活跃的 trace logger
            loggers = list(TraceLogger._loggers.items())
            for key, t_logger in loggers:
                parts = key.split('_', 1)
                if len(parts) < 2:
                    continue
                token = parts[1]
                if token == 'global':
                    continue
                    
                # 匹配规则：上下文中存在，或者日志字符串中包含 trace_id
                if (ctx_trace_id and ctx_trace_id == token) or (token in msg):
                    # 复制一条 Record 避免修改全局引用的内容
                    stripped_record = copy.copy(record)
                    # 清除 ANSI 颜色转义字符避免输出文件中出现乱码 [37m 等
                    if isinstance(stripped_record.msg, str):
                        stripped_record.msg = re.sub(r'\x1b\[[0-9;]*m', '', stripped_record.msg)
                        
                    for handler in t_logger.handlers:
                        # 复用 TraceLogger 的 file_handler 进行落盘
                        handler.emit(stripped_record)
        except Exception:
            pass

class TraceLogger:
    """
    追踪日志记录工具类，用于记录 _process_image_locally 及其下层调用的特定 trace_id 日志
    提供完全隔离的日志记录，不干扰性能日志或全局日志。
    """
    
    _loggers = {}  # 存储所有创建的日志记录器
    current_trace_id = contextvars.ContextVar('current_trace_id', default=None)
    
    @classmethod
    def get_logger(cls, name: str, token: Optional[str] = None) -> logging.Logger:
        """
        获取或创建指定名称的追踪日志记录器
        
        Args:
            name: 追踪日志记录器名称，例如 'process'
            token: 可选的令牌（如 trace_id），用于标识日志文件
            
        Returns:
            logging.Logger: 配置好的日志记录器
        """
        logger_key = f"{name}_{token if token else 'global'}"
        
        if logger_key in cls._loggers:
            return cls._loggers[logger_key]
        
        logger = logging.getLogger(f"trace_{name}_{logger_key}")
        logger.setLevel(logging.INFO)
        logger.propagate = False  # 防止向上传播到 app.log
        
        # 将日志目录分离开，放到 logs/game_trace 目录中
        log_dir = str(paths.logs_dir() / "game_trace")
        os.makedirs(log_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        token_suffix = f"_{token}" if token else ""
        log_file = os.path.join(log_dir, f"{name}_trace_{timestamp}{token_suffix}.log")
        
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        
        logger.info(f"====== 开始 {name} 追踪记录: {timestamp} ======")
        logger.info(f"追踪日志文件: {log_file}")
        
        cls._loggers[logger_key] = logger
        
        return logger
    
    @classmethod
    def cleanup_logger(cls, name: str, token: Optional[str] = None):
        """清理指定的追踪日志记录器"""
        logger_key = f"{name}_{token if token else 'global'}"
        
        if logger_key in cls._loggers:
            logger = cls._loggers[logger_key]
            logger.info(f"====== 结束 {name} 追踪记录 ======")
            
            for handler in logger.handlers[:]:
                handler.close()
                logger.removeHandler(handler)
                
            del cls._loggers[logger_key]