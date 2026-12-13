import time
from typing import Tuple, Optional, List

import cv2
import numpy as np

from recognition.gg.models import ComparisonResult, RegionType, RegionConfig
from recognition.gg.strategies.base import RegionStrategy
from recognition.gg.strategies.insurance import InsuranceRegionStrategy
from recognition.gg.config_loader import ConfigLoader
from recognition.util.logger import setup_logger

logger = setup_logger(__name__)

class HandsRegionStrategy(RegionStrategy):
    def __init__(self):
        super().__init__(RegionType.HANDS)
    
    def compare(self, image1: np.ndarray, image2: np.ndarray, region_configs: List[RegionConfig], trace_id: str) -> Optional[ComparisonResult]:
        """
        比较手牌区域，只比较hands-top-right-checkpoint区域
        
        Args:
            image1: 第一张图片
            image2: 第二张图片
            region_configs: 区域配置列表
            
        Returns:
            Optional[ComparisonResult]: 比较结果，如果没有差异则返回None
        """
        # 先检查玩家筹码区域是否有遮挡
        from recognition.gg.strategies.player_chips import PlayerChipsRegionStrategy
        chips_strategy = PlayerChipsRegionStrategy()
        chips_edge_valid = chips_strategy.double_check_chips_edge(image2, trace_id)

        # 检查是否是保险牌
        insurance_strategy = InsuranceRegionStrategy()
        is_insurance_active = insurance_strategy.is_insurance(image2)
        
        if not chips_edge_valid and not is_insurance_active:
            logger.debug("筹码区域被遮挡或无效，且不是保险，不再比较")
            return None
        
        if not chips_edge_valid and is_insurance_active:
            logger.debug("筹码区域被遮挡或无效，但检测到保险，继续比较")
        
        # 找到hands-top-right-checkpoint的配置
        checkpoint_config = None
        for config in region_configs:
            if config.name == "hands-top-right-checkpoint":
                checkpoint_config = config
                break
        
        if not checkpoint_config:
            return None
            
        # 比较hands-top-right-checkpoint区域
        result = self._compare_region(image1, image2, checkpoint_config)
        if result.is_different:
            # 检查是否是从无到有的变化
            logger.debug(f"手牌区域比较结果: 从无到有变化 {result}")
            return result

        return None
    
    def double_check_hero_hands(self, image: np.ndarray) -> bool:
        """
        检查hands-top-right-checkpoint区域是否为白色
        
        Args:
            image: 图片
            
        Returns:
            bool: 如果该区域是白色的，返回True，否则返回False
        """
        # 从配置加载器获取hands区域的配置
        config_loader = ConfigLoader.get_instance()
        comparison_config = config_loader.load_config()
        
        # 获取hands区域的配置
        hands_configs = comparison_config.regions.get(RegionType.HANDS, [])
        if not hands_configs:
            logger.warning("未找到hands区域配置")
            return False
        
        # 找到hands-top-right-checkpoint的配置
        checkpoint_config = None
        for config in hands_configs:
            if config.name == "hands-top-right-checkpoint":
                checkpoint_config = config
                break
                
        if not checkpoint_config:
            logger.warning("未找到hands-top-right-checkpoint配置")
            return False
            
        # 裁剪区域
        cropped = self.crop_region(image, checkpoint_config)
        
        # 转换为灰度图
        if len(cropped.shape) == 3:
            cropped = cv2.cvtColor(cropped, cv2.COLOR_BGR2GRAY)
            
        # 计算白色区域占比
        white_ratio = self._calculate_white_ratio(cropped)
        
        # 判断是否为接近100%白色
        is_white = white_ratio >= 99.5  # 白色区域占比大于99.5%视为"接近100%白色"
        
        logger.debug(f"hands-top-right-checkpoint白色区域占比: {white_ratio:.2f}%, 是否为白色: {is_white}")
        
        return is_white
    
    def _compare_cropped(self, cropped1: np.ndarray, cropped2: np.ndarray, region_config: RegionConfig) -> ComparisonResult:
        """
        比较裁剪后的区域，基于白色区域占比判断变化
        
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
            
        # 计算白色区域占比
        white_ratio1 = self._calculate_white_ratio(cropped1)
        white_ratio2 = self._calculate_white_ratio(cropped2)
        
        # 判断是否为有效变化（从无内容到接近100%白色）
        has_no_content1 = white_ratio1 < 99.5  # 白色区域占比小于80%视为"无"
        is_white2 = white_ratio2 >= 99.5  # 白色区域占比大于90%视为"接近100%白色"

        # print(has_no_content1, is_white2, white_ratio1, white_ratio2)
        
        if has_no_content1 and is_white2:
            return ComparisonResult(
                is_different=True,
                reason=f"手牌区域[{region_config.name}]从无到有变化",
                region_type=RegionType.HANDS,
                details=[f"白色区域占比: {white_ratio1:.2f}% -> {white_ratio2:.2f}%"]
            )
            
        return ComparisonResult(
            is_different=False,
            reason="手牌区域无变化",
            region_type=RegionType.HANDS
        )
        
    def _calculate_white_ratio(self, image: np.ndarray, threshold: int = 200) -> float:
        """
        计算图片中白色区域的占比
        
        Args:
            image: 灰度图像
            threshold: 二值化阈值，高于此值视为白色
            
        Returns:
            float: 白色区域占比（0-100）
        """
        _, binary = cv2.threshold(image, threshold, 255, cv2.THRESH_BINARY)
        white_pixels = cv2.countNonZero(binary)
        total_pixels = binary.shape[0] * binary.shape[1]
        return (white_pixels / total_pixels) * 100 
    
    def is_hero_hands_animation(self, image: np.ndarray) -> bool:
        """
        检查hands-top-right-checkpoint区域是否为白色
        
        Args:
            image: 图片
            
        Returns:
            bool: 如果该区域是白色的，返回True，否则返回False
        """
        # 从配置加载器获取hands区域的配置
        config_loader = ConfigLoader.get_instance()
        comparison_config = config_loader.load_config()
        
        # 获取hands区域的配置
        hands_configs = comparison_config.regions.get(RegionType.HANDS, [])
        if not hands_configs:
            logger.warning("未找到hands区域配置")
            return False
        
        # 找到hands-top-right-checkpoint的配置
        checkpoint_config = None
        for config in hands_configs:
            if config.name == "hands-top-right-checkpoint":
                checkpoint_config = config
                break
                
        if not checkpoint_config:
            logger.warning("未找到hands-top-right-checkpoint配置")
            return False
            
        # 裁剪区域
        cropped = self.crop_region(image, checkpoint_config)
        
        # 转换为灰度图
        if len(cropped.shape) == 3:
            cropped = cv2.cvtColor(cropped, cv2.COLOR_BGR2GRAY)
            
        # 计算白色区域占比
        white_ratio = self._calculate_white_ratio(cropped)
        
        logger.info(f"hands-top-right-checkpoint白色区域占比: {white_ratio:.2f}%, 是否为白色: { white_ratio > 10 and white_ratio < 99.5}")
        if white_ratio < 99.5:
            return True
        else:
            return False

    def is_hero_hands_animation_new(self, image: np.ndarray) -> bool:
        """
        检查手牌区域动画是否正在进行

        返回True的条件：
        1. hands-top-left-checkpoint 白色占比>99.5%，但 hands-top-right-checkpoint < 99.5%
        2. is_hero_action检测到hero行动，且(hands-top-left-checkpoint < 99.5% 或 hands-top-right-checkpoint < 99.5%)

        Args:
            image: 图片

        Returns:
            bool: 如果动画正在进行返回True，否则返回False
        """
        # 从配置加载器获取hands区域的配置
        config_loader = ConfigLoader.get_instance()
        comparison_config = config_loader.load_config()

        # 获取hands区域的配置
        hands_configs = comparison_config.regions.get(RegionType.HANDS, [])
        if not hands_configs:
            logger.warning("未找到hands区域配置")
            return False

        # 找到hands-top-left-checkpoint和hands-top-right-checkpoint的配置
        left_checkpoint_config = None
        right_checkpoint_config = None
        for config in hands_configs:
            if config.name == "hands-top-left-checkpoint":
                left_checkpoint_config = config
            elif config.name == "hands-top-right-checkpoint":
                right_checkpoint_config = config

        if not left_checkpoint_config:
            logger.warning("未找到hands-top-left-checkpoint配置")
            return False
        if not right_checkpoint_config:
            logger.warning("未找到hands-top-right-checkpoint配置")
            return False

        # 裁剪左右区域
        left_cropped = self.crop_region(image, left_checkpoint_config)
        right_cropped = self.crop_region(image, right_checkpoint_config)

        # 转换为灰度图
        if len(left_cropped.shape) == 3:
            left_cropped = cv2.cvtColor(left_cropped, cv2.COLOR_BGR2GRAY)
        if len(right_cropped.shape) == 3:
            right_cropped = cv2.cvtColor(right_cropped, cv2.COLOR_BGR2GRAY)

        # 计算白色区域占比
        left_white_ratio = self._calculate_white_ratio(left_cropped)
        right_white_ratio = self._calculate_white_ratio(right_cropped)

        logger.debug(f"[手牌动画检测] left: {left_white_ratio:.2f}%, right: {right_white_ratio:.2f}%")

        # 条件1: left > 10 且 right < 99.5
        condition1 = left_white_ratio > 10 and right_white_ratio < 99.5
        if condition1:
            logger.debug("[手牌动画检测] 满足条件1: left>10 且 right<99.5，即左侧先开始白色，右侧还没有白色")
            return True

        # 条件2: hero行动 且 (left<99.5 或 right<99.5)
        from recognition.gg.holem.community_cards_util import is_hero_action_by_image
        is_hero = is_hero_action_by_image(image)
        condition2 = is_hero and (left_white_ratio < 99.5 or right_white_ratio < 99.5)
        if condition2:
            logger.debug(f"[手牌动画检测] 满足条件2: hero行动={is_hero}, left={left_white_ratio:.2f}%, right={right_white_ratio:.2f}%")

        return condition2
