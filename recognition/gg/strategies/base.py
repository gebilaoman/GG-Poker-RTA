from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
import cv2
import numpy as np
from recognition.gg.models import ComparisonResult, RegionType, RegionConfig
import time
import os

class RegionStrategy(ABC):
    def __init__(self, region_type: RegionType):
        self.region_type = region_type
        # 预览图片保存路径
        self.preview_dir = "preview_images"
        if not os.path.exists(self.preview_dir):
            os.makedirs(self.preview_dir)
    
    def _preview_images(self, image1: np.ndarray, image2: np.ndarray, prefix: str = None):
        """预览两张图片，用于调试和验证截图区域是否正确
        
        Args:
            image1: 第一张图片
            image2: 第二张图片
            prefix: 文件名前缀，如果不提供则使用区域类型
        """
        if prefix is None:
            prefix = self.region_type.value.lower()
            
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        
        # 保存原始图片
        cv2.imwrite(os.path.join(self.preview_dir, f"{prefix}_1_{timestamp}.png"), image1)
        cv2.imwrite(os.path.join(self.preview_dir, f"{prefix}_2_{timestamp}.png"), image2)
        
        # 保存二值化后的图片
        _, img1_binary = cv2.threshold(image1, 127, 255, cv2.THRESH_BINARY)
        _, img2_binary = cv2.threshold(image2, 127, 255, cv2.THRESH_BINARY)
        cv2.imwrite(os.path.join(self.preview_dir, f"{prefix}_1_binary_{timestamp}.png"), img1_binary)
        cv2.imwrite(os.path.join(self.preview_dir, f"{prefix}_2_binary_{timestamp}.png"), img2_binary)
        
        print(f"预览图片已保存到: {self.preview_dir}")
    
    def crop_region(self, image: np.ndarray, region_config: RegionConfig) -> np.ndarray:
        """
        根据配置裁剪图片区域
        
        Args:
            image: 原始图片
            region_config: 区域配置
            
        Returns:
            np.ndarray: 裁剪后的图片
        """
        height, width = image.shape[:2]
        x, y, w, h = region_config.coordinates
        
        # 将相对坐标转换为绝对坐标
        x1 = int(x * width)
        y1 = int(y * height)
        x2 = int((x + w) * width)
        y2 = int((y + h) * height)
        
        return image[y1:y2, x1:x2]
    
    @abstractmethod
    def compare(self, image1: np.ndarray, image2: np.ndarray, region_configs: List[RegionConfig], trace_id: str) -> Optional[ComparisonResult]:
        """
        比较两张图片的策略方法
        
        Args:
            image1: 第一张图片
            image2: 第二张图片
            region_configs: 区域配置列表
            
        Returns:
            Optional[ComparisonResult]: 比较结果，如果没有差异则返回None
        """
        pass
    
    def _compare_region(self, image1: np.ndarray, image2: np.ndarray, region_config: RegionConfig) -> ComparisonResult:
        """
        比较单个区域的辅助方法
        
        Args:
            image1: 第一张图片
            image2: 第二张图片
            region_config: 区域配置
            
        Returns:
            ComparisonResult: 比较结果
        """
        # 裁剪区域
        cropped1 = self.crop_region(image1, region_config)
        cropped2 = self.crop_region(image2, region_config)
        # self._preview_images(cropped1, cropped2, region_config.name)

        # 比较区域
        return self._compare_cropped(cropped1, cropped2, region_config)
    
    @abstractmethod
    def _compare_cropped(self, cropped1: np.ndarray, cropped2: np.ndarray, region_config: RegionConfig) -> ComparisonResult:
        """
        比较裁剪后的区域
        
        Args:
            cropped1: 第一张裁剪后的图片
            cropped2: 第二张裁剪后的图片
            region_config: 区域配置
            
        Returns:
            ComparisonResult: 比较结果
        """
        pass 