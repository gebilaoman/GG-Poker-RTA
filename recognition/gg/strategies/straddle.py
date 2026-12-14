import time
from typing import Tuple, Optional, List

import cv2
import numpy as np
from cnocr import CnOcr

from recognition.gg.holem.community_cards_util import is_straddle_button_visible_by_image
from recognition.gg.models import ComparisonResult, RegionType, RegionConfig
from recognition.gg.strategies.base import RegionStrategy
from recognition.gg.config_loader import ConfigLoader
from recognition.util.logger import setup_logger

logger = setup_logger(__name__)

class StraddleRegionStrategy(RegionStrategy):
    def __init__(self):
        super().__init__(RegionType.STRADDLE)
        self._ocr = CnOcr(model_name='densenet-lite-fc')
    
    def compare(self, image1: np.ndarray, image2: np.ndarray, region_configs: List[RegionConfig], trace_id: str) -> Optional[ComparisonResult]:
        """
        比较straddle区域，检测straddle（盲抓）弹窗的出现
        
        Args:
            image1: 第一张图片
            image2: 第二张图片
            region_configs: 区域配置列表
            trace_id: 追踪ID
            
        Returns:
            Optional[ComparisonResult]: 比较结果，如果没有差异则返回None
        """
        if not region_configs:
            return None
        
        # 检查新图中是否出现straddle弹窗
        is_straddle_now = self.is_straddle(image2, trace_id)

        if is_straddle_now:
            # 如果上一张图也已是盲抓状态，说明不是"新出现"，忽略本次检测
            is_straddle_prev = self.is_straddle(image1, trace_id)
            if is_straddle_prev:
                logger.debug(f"[{trace_id}] 上一张图也已是盲抓状态，忽略重复检测")
                return None

            logger.warning(f"[{trace_id}] 检测到straddle（盲抓）弹窗出现")
            return ComparisonResult(
                is_different=True,
                reason="检测到straddle（盲抓）弹窗",
                region_type=RegionType.STRADDLE,
                details=["straddle弹窗颜色检测和OCR验证通过"],
                should_save_image=False
            )
        
        return None
    
    def _compare_cropped(self, cropped1: np.ndarray, cropped2: np.ndarray, region_config: RegionConfig) -> ComparisonResult:
        """此策略的比较逻辑不基于裁剪区域的直接比较，因此该方法无需实现。"""
        pass

    def is_straddle(self, image: np.ndarray, trace_id: str = None) -> bool:
        """
        检查straddle（盲抓）弹窗是否出现
        
        Args:
            image: 图片
            trace_id: 用于隔离不同捕获会话的ID
            
        Returns:
            bool: 如果检测到straddle弹窗，返回True，否则返回False
        """
        # 第一步：颜色检测 - 检查黄、红、绿三个位置
        color_detected = self._check_color_positions(image, trace_id)
        if not color_detected:
            logger.debug(f"[{trace_id}] straddle颜色检测未通过")
            return False
        
        logger.debug(f"[{trace_id}] straddle颜色检测通过")
        
        # 第二步：OCR验证 - 使用 is_straddle_button_visible_by_image
        ocr_detected = is_straddle_button_visible_by_image(image, self._ocr)
        if not ocr_detected:
            logger.debug(f"[{trace_id}] straddle OCR检测未通过")
            return False
        
        logger.debug(f"[{trace_id}] straddle OCR检测通过")
        
        # 颜色和OCR都通过，返回True
        return True
    
    def _check_color_positions(self, image: np.ndarray, trace_id: str = None) -> bool:
        """
        检查straddle弹窗的颜色位置
        
        根据用户提供的坐标：
        - 黄色: {"x": 0.0788, "y": 0.8917, "w": 0.0231, "h": 0.0204}
        - 红色: {"x": 0.3423, "y": 0.8832, "w": 0.0231, "h": 0.0204}
        - 绿色: {"x": 0.6269, "y": 0.8832, "w": 0.0231, "h": 0.0204}
        
        Args:
            image: 图片
            trace_id: 追踪ID
            
        Returns:
            bool: 如果检测到至少两个颜色位置符合条件，返回True
        """
        # 从配置加载器获取straddle区域的配置
        config_loader = ConfigLoader.get_instance()
        comparison_config = config_loader.load_config()
        
        # 获取straddle区域的配置
        straddle_configs = comparison_config.regions.get(RegionType.STRADDLE, [])
        
        # 筛选出颜色检查点的配置
        color_configs = {
            'yellow': None,
            'red': None,
            'green': None
        }
        
        for config in straddle_configs:
            if 'yellow' in config.name.lower():
                color_configs['yellow'] = config
            elif 'red' in config.name.lower():
                color_configs['red'] = config
            elif 'green' in config.name.lower():
                color_configs['green'] = config
        
        # 检查每个颜色位置
        color_checks = []
        
        for color_name, config in color_configs.items():
            if config:
                cropped = self.crop_region(image, config)
                is_color_dominant = self._is_color_dominant(cropped, color_name)
                color_checks.append((color_name, is_color_dominant, config))
                
                if is_color_dominant:
                    logger.debug(f"[{trace_id}] straddle {color_name}位置检测通过")
        
        # 统计检测通过的颜色数量
        passed_colors = [check[0] for check in color_checks if check[1]]
        passed_count = len(passed_colors)
        
        logger.debug(f"[{trace_id}] straddle颜色检测: 通过的颜色数量={passed_count}, 颜色列表={passed_colors}")
        
        # 如果至少有两个颜色位置检测通过，返回True
        return passed_count >= 2
    
    def _is_color_dominant(self, img: np.ndarray, color_name: str) -> bool:
        """
        检查图像区域是否为指定颜色的主导
        
        Args:
            img: 输入图像数组（BGR格式）
            color_name: 颜色名称 ('yellow', 'red', 'green')
            
        Returns:
            bool: 如果区域以指定颜色为主导返回True，否则返回False
        """
        if len(img.shape) != 3:
            logger.warning("输入的图像不是BGR格式，无法检测颜色")
            return False
        
        # 转换到HSV色彩空间
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        
        if color_name == 'yellow':
            # 黄色在HSV中的范围（H: 15-40, S: 50-255, V: 50-255）
            lower = np.array([15, 50, 50])
            upper = np.array([40, 255, 255])
        elif color_name == 'red':
            # 红色在HSV中有两个范围（0-10和160-180）
            lower1 = np.array([0, 50, 50])
            upper1 = np.array([10, 255, 255])
            lower2 = np.array([160, 50, 50])
            upper2 = np.array([180, 255, 255])
            
            mask1 = cv2.inRange(hsv, lower1, upper1)
            mask2 = cv2.inRange(hsv, lower2, upper2)
            mask = mask1 | mask2
        elif color_name == 'green':
            # 绿色在HSV中的范围（H: 40-80, S: 50-255, V: 50-255）
            lower = np.array([40, 50, 50])
            upper = np.array([80, 255, 255])
        else:
            return False
        
        if color_name != 'red':
            mask = cv2.inRange(hsv, lower, upper)
        
        # 计算该颜色像素占比
        total_pixels = mask.shape[0] * mask.shape[1]
        color_pixels = np.sum(mask > 0)
        color_ratio = (color_pixels / total_pixels) * 100
        
        # 判定条件：颜色像素占比超过30%
        is_color_dominant = color_ratio > 30.0
        
        # 同时检查BGR通道的比例
        b_channel = img[:, :, 0].astype(float)
        g_channel = img[:, :, 1].astype(float)
        r_channel = img[:, :, 2].astype(float)
        
        b_mean = np.mean(b_channel)
        g_mean = np.mean(g_channel)
        r_mean = np.mean(r_channel)
        
        if color_name == 'yellow' and not is_color_dominant:
            # 黄色 = 红 + 绿，所以R和G都应该高，B应该低
            if r_mean > 80 and g_mean > 80 and b_mean < r_mean * 0.6 and b_mean < g_mean * 0.6:
                is_color_dominant = True
                logger.debug(f"[{color_name}] 通过BGR通道比例判断为黄色主导")
        
        elif color_name == 'red' and not is_color_dominant:
            # 红色主导：R通道应该明显高于G和B
            if r_mean > 80 and r_mean > g_mean * 1.3 and r_mean > b_mean * 1.3:
                is_color_dominant = True
                logger.debug(f"[{color_name}] 通过BGR通道比例判断为红色主导")
        
        elif color_name == 'green' and not is_color_dominant:
            # 绿色主导：G通道应该明显高于R和B
            if g_mean > 80 and g_mean > r_mean * 1.3 and g_mean > b_mean * 1.3:
                is_color_dominant = True
                logger.debug(f"[{color_name}] 通过BGR通道比例判断为绿色主导")
        
        return is_color_dominant
