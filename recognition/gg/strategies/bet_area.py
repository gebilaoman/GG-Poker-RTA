import time
from typing import Tuple, Optional, List

import cv2
import numpy as np

from recognition.gg.models import ComparisonResult, RegionType, RegionConfig
from recognition.gg.strategies.base import RegionStrategy
from recognition.util.logger import setup_logger
from recognition.gg.strategies.hands import HandsRegionStrategy
from recognition.gg.holem.community_cards_util import is_hero_action_by_image

logger = setup_logger(__name__)  # 使用新的日志配置

class BetAreaRegionStrategy(RegionStrategy):
    def __init__(self):
        super().__init__(RegionType.BET_AREA)
        self.hands_strategy = HandsRegionStrategy()
    
    def compare(self, image1: np.ndarray, image2: np.ndarray, region_configs: List[RegionConfig], trace_id: str) -> Optional[ComparisonResult]:
        """
        比较下注区域，只比较bet-checkpoint区域
        
        Args:
            image1: 第一张图片
            image2: 第二张图片
            region_configs: 区域配置列表
            
        Returns:
            Optional[ComparisonResult]: 比较结果，如果没有差异则返回None
        """
        # 找到bet-fold-name的配置
        checkpoint_config = None
        for config in region_configs:
            if config.name == "bet-checkpoint":
                checkpoint_config = config
                break
        
        if not checkpoint_config:
            return None
            
        # 比较bet-checkpoint区域
        result = self._compare_hero_action(image1, image2)
        # print("bet-area", result)
        if result.is_different:
            # 检查新牌中，Hero手牌是否正常
            hero_hands_result = self.hands_strategy.double_check_hero_hands(image2)
            if hero_hands_result:
                logger.debug(f"下注区域比较结果: 从无到有变化，且玩家手牌位置正常 {result}")
                return result

        return None
    
    def _compare_cropped(self, cropped1: np.ndarray, cropped2: np.ndarray, region_config: RegionConfig) -> ComparisonResult:
        """
        比较裁剪后的区域，基于黑色区域占比判断变化
        
        Args:
            cropped1: 第一张裁剪后的图片
            cropped2: 第二张裁剪后的图片
            region_config: 区域配置
            
        Returns:
            ComparisonResult: 比较结果
        """
        # 转换为灰度图
        if len(cropped1.shape) == 3:
            cropped1 = cv2.cvtColor(cropped1, cv2.COLOR_BGR2GRAY)
        if len(cropped2.shape) == 3:
            cropped2 = cv2.cvtColor(cropped2, cv2.COLOR_BGR2GRAY)
            
        # 计算黑色区域占比
        black_ratio1 = self._calculate_black_ratio(cropped1)
        black_ratio2 = self._calculate_black_ratio(cropped2)
        
        # 判断是否为有效变化（从黑到有内容）
        is_black1 = black_ratio1 > 80  # 黑色区域占比超过80%视为"无"
        has_content2 = black_ratio2 < 60  # 黑色区域占比小于60%视为"有内容"
        
        if is_black1 and has_content2:
            return ComparisonResult(
                is_different=True,
                reason=f"下注区域[{region_config.name}]从无到有变化",
                region_type=RegionType.BET_AREA,
                details=[f"黑色区域占比: {black_ratio1:.2f}% -> {black_ratio2:.2f}%"]
            )
            
        # 检查从有内容到黑的变化
        has_content1 = black_ratio1 < 60
        is_black2 = black_ratio2 > 80
        
        if has_content1 and is_black2:
            return ComparisonResult(
                is_different=True,
                reason=f"下注区域[{region_config.name}]从有到无变化",
                region_type=RegionType.BET_AREA,
                details=[f"黑色区域占比: {black_ratio1:.2f}% -> {black_ratio2:.2f}%"]
            )
            
        return ComparisonResult(
            is_different=False,
            reason="下注区域无变化",
            region_type=RegionType.BET_AREA
        )
        
    def _calculate_black_ratio(self, image: np.ndarray, threshold: int = 50) -> float:
        """
        计算图片中黑色区域的占比
        
        Args:
            image: 灰度图像
            threshold: 二值化阈值，低于此值视为黑色
            
        Returns:
            float: 黑色区域占比（0-100）
        """
        _, binary = cv2.threshold(image, threshold, 255, cv2.THRESH_BINARY)
        black_pixels = binary.shape[0] * binary.shape[1] - cv2.countNonZero(binary)
        total_pixels = binary.shape[0] * binary.shape[1]
        return (black_pixels / total_pixels) * 100

    def _compare_hero_action(self, image1: np.ndarray, image2: np.ndarray) -> ComparisonResult:
        """
        比较两张图片的Hero行动状态
        如果旧图不是Hero行动，新图是Hero行动，则视为有变化
        
        Args:
            image1: 第一张图片（旧图）
            image2: 第二张图片（新图）
            
        Returns:
            ComparisonResult: 比较结果
        """
        is_hero_action1 = is_hero_action_by_image(image1)
        is_hero_action2 = is_hero_action_by_image(image2)
        
        logger.debug(f"Hero行动检测: image1={is_hero_action1}, image2={is_hero_action2}")
        
        if (not is_hero_action1 and is_hero_action2) or (is_hero_action1 and not is_hero_action2):
            return ComparisonResult(
                is_different=True,
                reason="Hero行动状态有变化",
                region_type=RegionType.BET_AREA,
                details=[f"is_hero_action: {is_hero_action1} -> {is_hero_action2}"]
            )
        
        return ComparisonResult(
            is_different=False,
            reason="Hero行动状态无变化",
            region_type=RegionType.BET_AREA
        )