import cv2
import time

from recognition.gg.strategies.base import RegionStrategy
from recognition.gg.models import ComparisonResult, RegionType, RegionConfig
import numpy as np
from typing import List, Optional, Dict

from recognition.util.logger import setup_logger
from recognition.gg.config_loader import ConfigLoader
logger = setup_logger(__name__)  # 使用新的日志配置

class CardsRegionStrategy(RegionStrategy):
    def __init__(self):
        super().__init__(RegionType.CARDS)
        self.checkpoint_configs = None
    
    def compare(self, image1: np.ndarray, image2: np.ndarray, region_configs: List[RegionConfig], trace_id: str) -> Optional[ComparisonResult]:
        """
        比较卡牌区域
        
        Args:
            image1: 第一张图片
            image2: 第二张图片
            region_configs: 区域配置列表
            
        Returns:
            Optional[ComparisonResult]: 比较结果，如果没有差异则返回None
        """
        if not region_configs:
            return None
            
        # 分离卡牌区域和校验点区域
        # self.checkpoint_configs = [config for config in region_configs if config.name == "card1-card2-gap-checkpoint"]
        card_configs = [config for config in region_configs if config.name.endswith("-checkpoint") and config.name != "card1-card2-gap-checkpoint"] 
        
        # 遍历所有卡牌区域配置
        for region_config in card_configs:
            # if region_config.name not in ["card-2", "card-3", "card-4"]:
            #     continue
                
            # 获取当前区域的比对结果
            result = self._compare_region(image1, image2, region_config)
            
            if result.is_different:
                logger.debug(f"公共牌区域校验点比较结果: 有差异 {result}")
                return result
                
        return None
    
    def _check_checkpoints(self, image1: np.ndarray, image2: np.ndarray) -> Optional[ComparisonResult]:
        """
        检查校验点区域
        
        Args:
            image1: 第一张图片
            image2: 第二张图片
            
        Returns:
            Optional[ComparisonResult]: 比较结果，如果没有差异则返回None
        """
        for checkpoint_config in self.checkpoint_configs:
            # 裁剪校验点区域
            cropped1 = self.crop_region(image1, checkpoint_config)
            cropped2 = self.crop_region(image2, checkpoint_config)
            # self._preview_images(cropped1, cropped2, f"{checkpoint_config.name}")
            
            # 转换为灰度图
            if len(cropped1.shape) == 3:
                cropped1 = cv2.cvtColor(cropped1, cv2.COLOR_BGR2GRAY)
            if len(cropped2.shape) == 3:
                cropped2 = cv2.cvtColor(cropped2, cv2.COLOR_BGR2GRAY)
            
            # 计算白色区域占比
            white_ratio1 = self._calculate_white_ratio(cropped1)
            white_ratio2 = self._calculate_white_ratio(cropped2)
            # logger.info(f"第三张牌额外校验位置区域 {checkpoint_config.name} 白色区域占比: 图片1={white_ratio1:.2f}%, 图片2={white_ratio2:.2f}%")
            
            # 判断是否有变化（从有到无）
            is_white1 = white_ratio1 > 50
            is_not_white2 = white_ratio2 < 20
            
            if is_white1 and is_not_white2:
                logger.debug(f"校验点区域 {checkpoint_config.name} 发生变化: 动画间隔扩大")
                return ComparisonResult(
                    is_different=True,
                    reason=f"校验点区域[{checkpoint_config.name}]发生变化: 动画间隔扩大",
                    region_type=RegionType.CARDS
                )
                
        return None
    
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

        # 保存预览图片
        # self._preview_images(cropped1, cropped2, f"{region_config.name}")

        # 转换为灰度图
        if len(cropped1.shape) == 3:
            cropped1 = cv2.cvtColor(cropped1, cv2.COLOR_BGR2GRAY)
        if len(cropped2.shape) == 3:
            cropped2 = cv2.cvtColor(cropped2, cv2.COLOR_BGR2GRAY)
        
        # 计算白色区域占比
        white_ratio1 = self._calculate_white_ratio(cropped1)
        white_ratio2 = self._calculate_white_ratio(cropped2)
        
        # 判断是否为有效卡牌（白色区域占比大于50%）
        is_card1 = white_ratio1 < 99    # 白色区域占比小于99%视为无牌
        is_card2 = white_ratio2 >= 99   # 白色区域占比大于99%视为有牌

        # print(f"Card white_ratio1: {white_ratio1}, white_ratio2: {white_ratio2}")
        # print(f"Card is_card1: {is_card1}, is_card2: {is_card2}")
        
        if is_card1 and is_card2:
            return ComparisonResult(
                is_different=True,
                reason=f"卡牌状态发生变化:[{region_config.name}] {'无牌' if is_card1 else '有牌'} -> {'有牌' if is_card2 else '无牌'}",
                region_type=RegionType.CARDS
            )
            
        return ComparisonResult(
            is_different=False,
            reason="卡牌状态未变化",
            region_type=RegionType.CARDS
        )
    
    def _calculate_white_ratio(self, image: np.ndarray, threshold: int = 200) -> float:
        """
        计算图片中白色区域的占比
        
        Args:
            image: 灰度图像
            threshold: 二值化阈值
            
        Returns:
            float: 白色区域占比（0-100）
        """
        _, binary = cv2.threshold(image, threshold, 255, cv2.THRESH_BINARY)
        white_pixels = cv2.countNonZero(binary)
        total_pixels = binary.shape[0] * binary.shape[1]
        return (white_pixels / total_pixels) * 100

    def is_community_cards_animation(self, image: np.ndarray) -> Dict[str, bool]:
        """
        检查公共牌区域是否有动画
        
        Args:
            image: 图片
            
        Returns:
            Dict[str, bool]: 每个卡牌checkpoint区域的动画状态，key为区域名称，value为是否有动画
        """
        # 从配置加载器获取cards区域的配置
        config_loader = ConfigLoader.get_instance()
        comparison_config = config_loader.load_config()
        
        # 获取cards区域的配置
        cards_configs = comparison_config.regions.get(RegionType.CARDS, [])
        if not cards_configs:
            logger.warning("未找到cards区域配置")
            return {}
        
        # 找到所有checkpoint配置
        checkpoint_configs = [config for config in cards_configs if config.name.endswith("-checkpoint")] 
        result = {}
        # 裁剪区域
        for config in checkpoint_configs:
            cropped = self.crop_region(image, config)
            
            # 转换为灰度图
            if len(cropped.shape) == 3:
                cropped = cv2.cvtColor(cropped, cv2.COLOR_BGR2GRAY)
                
            # 计算白色区域占比
            white_ratio = self._calculate_white_ratio(cropped)
            if white_ratio > 10 and white_ratio < 99:
                result[config.name] = True
            else:
                result[config.name] = False
        
        return result

    def is_cards_valid(self, image: np.ndarray, trace_id: str = None) -> bool:
        """
        检查卡牌区域的有效性，针对card-2-checkpoint、card-3-checkpoint、card-4-checkpoint位置
        注意：缓存逻辑已移至image_comparator中统一管理
        
        Args:
            image: 图片
            trace_id: 用于隔离不同捕获会话的ID
            
        Returns:
            bool: 如果卡牌区域有效，返回True，否则返回False
        """
        # 从配置加载器获取cards区域的配置
        config_loader = ConfigLoader.get_instance()
        comparison_config = config_loader.load_config()
        
        # 获取cards区域的配置
        cards_configs = comparison_config.regions.get(RegionType.CARDS, [])
        if not cards_configs:
            logger.warning("未找到cards区域配置")
            return True  # 如果没有配置，默认返回True以避免阻塞
        
        # 找到指定的checkpoint配置
        target_checkpoints = ["card-2-checkpoint", "card-3-checkpoint", "card-4-checkpoint"]
        checkpoint_configs = [config for config in cards_configs if config.name in target_checkpoints]
        
        if not checkpoint_configs:
            logger.warning("未找到指定的卡牌checkpoint配置")
            return True  # 如果没有找到指定配置，默认返回True
        
        for config in checkpoint_configs:
            try:
                # 裁剪区域
                cropped = self.crop_region(image, config)
                
                # 转换为灰度图
                if len(cropped.shape) == 3:
                    cropped = cv2.cvtColor(cropped, cv2.COLOR_BGR2GRAY)
                
                # 计算白色区域占比
                white_ratio = self._calculate_white_ratio(cropped)
                
                logger.debug(f"{config.name} 白色占比: {white_ratio:.2f}%")
                
                # 如果点位没有白色（占比很低），跳过这个点位
                if white_ratio < 5:
                    logger.debug(f"{config.name} 没有白色，跳过检查")
                    continue
                
                # 如果点位有白色，只有白色占比超过99%才算有效
                if white_ratio >= 99:
                    logger.debug(f"{config.name} 有效 (白色占比: {white_ratio:.2f}%)")
                else:
                    logger.warning(f"{config.name} 无效 (白色占比: {white_ratio:.2f}% < 99%)")
                    # 如果有无效位置，立即返回False
                    return False
                    
            except Exception as e:
                logger.error(f"预检查 {config.name} 时出错: {str(e)}")
                continue
        
        # 默认为True
        return True