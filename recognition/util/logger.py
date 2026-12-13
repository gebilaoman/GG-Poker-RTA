import getpass
import logging
import os
import re
import stat
from logging.handlers import TimedRotatingFileHandler
import colorama
from colorama import Fore, Style

from recognition.context.context import context

# 初始化colorama
colorama.init()

# 添加自定义的SUCCESS级别
SUCCESS_LEVEL = 25
logging.addLevelName(SUCCESS_LEVEL, 'SUCCESS')

def success(self, message, *args, **kwargs):
    if self.isEnabledFor(SUCCESS_LEVEL):
        self._log(SUCCESS_LEVEL, message, args, **kwargs)

logging.Logger.success = success

SHARED_LOG_DIR_MODE = 0o777
SHARED_LOG_FILE_MODE = 0o666


def _ensure_path_mode(path: str, mode: int):
    """
    尽量把共享日志目录/文件调整为多用户可读写。
    如果当前进程不是 owner，chmod 可能失败，此时交由调用方决定是否继续。
    """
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


def _append_user_suffix_to_log_file(log_file: str) -> str:
    """
    为日志文件追加当前用户名后缀。
    例如 logs/app.log -> logs/app_shadow.log
    """
    user_name = _get_safe_user_name()
    base_name, extension = os.path.splitext(log_file)
    expected_suffix = f"_{user_name}"

    if base_name.endswith(expected_suffix):
        return log_file

    if extension:
        return f"{base_name}{expected_suffix}{extension}"

    return f"{log_file}{expected_suffix}"


def _resolve_base_log_file(log_dir: str, log_file: str | None) -> str:
    """
    生成最终日志文件路径。
    无论是否显式传入 log_file，都按当前系统用户名拆分，避免多用户共享同一个日志文件。
    """
    if log_file:
        return _append_user_suffix_to_log_file(log_file)

    return _append_user_suffix_to_log_file(os.path.join(log_dir, "app.log"))


class SharedPermissionTimedRotatingFileHandler(TimedRotatingFileHandler):
    """确保日志文件在多用户共享目录中可读写。"""

    def __init__(self, filename, *args, delay=False, **kwargs):
        self._target_filename = os.path.abspath(filename)
        self._target_dir = os.path.dirname(self._target_filename)

        if self._target_dir and not os.path.exists(self._target_dir):
            os.makedirs(self._target_dir, exist_ok=True)

        # 目录需要可写，其他账号后续才能继续创建/追加日志。
        if self._target_dir:
            _ensure_path_mode(self._target_dir, SHARED_LOG_DIR_MODE)

        # 旧文件若权限过严，尽量在打开前修复；若不是当前 owner，这里会抛错，外层会给出明确异常。
        if os.path.exists(self._target_filename):
            _ensure_path_mode(self._target_filename, SHARED_LOG_FILE_MODE)

        # 先 delay，避免父类在我们还没接管 _open 之前立刻打开文件。
        super().__init__(filename, *args, delay=True, **kwargs)

        if not delay:
            self.stream = self._open()

    def _open(self):
        previous_umask = os.umask(0)
        try:
            stream = super()._open()
        finally:
            os.umask(previous_umask)

        _ensure_path_mode(self.baseFilename, SHARED_LOG_FILE_MODE)
        return stream

def setup_logger(name=None, log_file=None, log_level=None):
    """
    配置并返回logger实例
    :param name: logger名称，默认为None（使用root logger）
    :param log_file: 自定义日志文件路径，如果提供则使用此路径
    :param log_level: 自定义日志级别，如果提供则使用此级别
    :return: logger实例
    """
    logger_config = context.logger
    
    # 从配置获取日志级别，如果提供了自定义级别则使用自定义级别
    log_level = getattr(logging, (log_level or logger_config.log_level).upper())
    
    # 获取日志目录
    log_dir = logger_config.log_file_path
    try:
        if not os.path.exists(log_dir):
            print(f"日志目录不存在，尝试创建目录: {log_dir}")
            os.makedirs(log_dir, exist_ok=True)
            _ensure_path_mode(log_dir, SHARED_LOG_DIR_MODE)
        if not os.path.exists(log_dir):
            raise OSError(f"无法创建日志目录: {log_dir}")
        if not os.access(log_dir, os.W_OK):
            raise OSError(f"日志目录没有写入权限: {log_dir}")
    except OSError as e:
        # 如果无法创建目录，使用临时目录
        import tempfile
        log_dir = tempfile.gettempdir()
        print(f"警告：原始日志目录创建失败 ({str(e)})，使用临时目录：{log_dir}")
    
    # 获取基础日志文件名（不包含日期）。
    # 所有日志文件都按当前系统用户名拆分，例如 app_fusion.log / monitor_shadow.log。
    base_log_file = _resolve_base_log_file(log_dir, log_file)
    
    # 获取logger实例
    logger = logging.getLogger(name)
    
    # 如果logger已经有处理器，说明已经被配置过，直接返回
    if logger.handlers:
        return logger
        
    # 配置日志格式
    formatter = logging.Formatter(
        logger_config.format, 
        logger_config.date_format
    )
    
    # 使用支持共享权限的 TimedRotatingFileHandler。
    try:
        file_handler = SharedPermissionTimedRotatingFileHandler(
            base_log_file,
            when='midnight',      # 每天午夜切换新文件
            interval=1,           # 间隔为1天
            backupCount=30,       # 保留30天的日志文件
            encoding='utf-8',
            delay=False          # 立即创建文件
        )
    except PermissionError as e:
        raise PermissionError(
            f"日志文件权限不足，无法打开 {base_log_file}。"
            " 如果该文件由其他账号创建，请先手动 chmod 666 或删除旧日志文件。"
        ) from e
    
    # 设置日志文件名后缀格式
    file_handler.namer = lambda name: name.replace(".log", "") + ".log"
    file_handler.rotator = lambda source, dest: os.rename(source, dest)
    
    # 设置日志滚动时间
    file_handler.suffix = "%Y-%m-%d"
    file_handler.extMatch = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    file_handler.setFormatter(formatter)
    
    # 控制台处理器
    console_handler = logging.StreamHandler()
    
    # 创建彩色格式化器
    class ColoredFormatter(logging.Formatter):
        def format(self, record):
            if record.levelno == SUCCESS_LEVEL:
                color = Fore.GREEN
            elif record.levelno >= logging.ERROR:
                color = Fore.RED
            elif record.levelno >= logging.WARNING:
                color = Fore.YELLOW
            else:
                color = Fore.WHITE
            record.msg = f"{color}{record.msg}{Style.RESET_ALL}"
            return super().format(record)
    
    colored_formatter = ColoredFormatter(
        logger_config.format,
        logger_config.date_format
    )
    console_handler.setFormatter(colored_formatter)
    
    # 设置日志级别
    logger.setLevel(log_level)
    
    # 添加处理器
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)  # 启用控制台输出
    
    # 添加 TraceRoutingHandler，实现旁路追踪记录
    try:
        from recognition.util.trace_logger import TraceRoutingHandler
        if not any(isinstance(h, TraceRoutingHandler) for h in logger.handlers):
            routing_handler = TraceRoutingHandler()
            routing_handler.setFormatter(colored_formatter)
            logger.addHandler(routing_handler)
    except Exception:
        pass
    
    # 防止日志重复
    logger.propagate = False
    
    logger.info("Logger 初始化完成，日志文件已创建。")
    
    return logger 
