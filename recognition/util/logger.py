"""识别代码的日志入口。

日志文件、终端输出、按 trace_id 分流的追踪日志，都由 infra/logging_setup.py 在根 logger 上统一配置，
这里只返回对应名称的 logger。
"""

import logging


def setup_logger(name=None, log_file=None, log_level=None):
    logger = logging.getLogger(name)
    if log_level:
        logger.setLevel(getattr(logging, log_level.upper()))
    return logger
