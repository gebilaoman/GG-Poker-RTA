from threading import Lock
from typing import Dict

from recognition.gg.util.validation_cache import ValidationCache
from recognition.util.logger import setup_logger

logger = setup_logger(__name__)

class ValidationCacheManager:
    """管理不同trace_id的ValidationCache实例"""
    _instance = None
    _caches: Dict[str, ValidationCache] = {}
    _lock = Lock()

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ValidationCacheManager, cls).__new__(cls)
        return cls._instance

    @classmethod
    def get_cache(cls, trace_id: str) -> ValidationCache:
        """获取指定trace_id的缓存实例
        
        Args:
            trace_id: 用于隔离不同捕获会话的ID
            
        Returns:
            ValidationCache: 缓存实例
        """
        with cls._lock:
            if trace_id not in cls._caches:
                cls._caches[trace_id] = ValidationCache()
                logger.debug(f"[Cache] 为trace_id[{trace_id[-4:]}]创建新的缓存实例")
            return cls._caches[trace_id]

    @classmethod
    def clear_cache(cls, trace_id: str):
        """清理指定trace_id的缓存实例
        
        Args:
            trace_id: 要清理的trace_id
        """
        with cls._lock:
            if trace_id in cls._caches:
                del cls._caches[trace_id]
                logger.debug(f"[Cache] 清理trace_id[{trace_id[-4:]}]的缓存实例")

    @classmethod
    def clear_all_caches(cls):
        """清理所有缓存实例"""
        with cls._lock:
            cls._caches.clear()
            logger.debug("[Cache] 清理所有缓存实例") 