from typing import Dict, Any, Optional
import numpy as np

class ValidationCache:
    """存储图像验证结果的缓存类"""
    
    def __init__(self):
        # 存储当前图像验证结果
        self.cache: Dict[str, Any] = {}  # 改为Any类型以支持存储图像对象
        # 当前处理的图像哈希
        self.current_image_hash: Optional[str] = None
    
    def reset(self):
        """重置缓存"""
        self.cache = {}
        self.current_image_hash = None
    
    def get_validation_result(self, validation_type: str) -> Optional[Any]:
        """获取验证结果"""
        return self.cache.get(validation_type)
    
    def set_validation_result(self, validation_type: str, result: Any):
        """设置验证结果"""
        self.cache[validation_type] = result 