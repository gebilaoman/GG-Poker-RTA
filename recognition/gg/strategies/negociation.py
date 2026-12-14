import os
import numpy as np
from typing import List, Optional
from datetime import datetime
import cv2

from recognition.gg.models import ComparisonResult, RegionType, RegionConfig
from recognition.gg.strategies.base import RegionStrategy
from recognition.gg.config_loader import ConfigLoader
from recognition.util.logger import setup_logger
from recognition.context.context import context

logger = setup_logger(__name__)


class NegociationRegionStrategy(RegionStrategy):
    def __init__(self):
        super().__init__(RegionType.NEGOCIATION)

    def compare(self, image1: np.ndarray, image2: np.ndarray, region_configs: List[RegionConfig], trace_id: str) -> Optional[ComparisonResult]:
        """
        比较negotiation区域，只检测是否为绿色。
        当状态从“非绿”变为“绿色”时，返回比较结果。

        Args:
            image1: 第一张图片（旧状态）
            image2: 第二张图片（新状态）
            region_configs: 区域配置列表
            trace_id: 追踪ID

        Returns:
            Optional[ComparisonResult]: 如果检测到协商状态出现，则返回比较结果。
        """
        # 检查当前是否为绿色
        has_negociation_now = self.is_negociation(image2, trace_id)
        # 检查之前是否为绿色
        had_negociation_before = self.is_negociation(image1, trace_id)

        # 核心逻辑：从无到有时触发
        if has_negociation_now and not had_negociation_before:
            logger.info(f"[{trace_id}] 检测到协商区域变绿。")
            return ComparisonResult(
                is_different=True,
                reason="检测到协商区域变绿",
                region_type=self.region_type,
                details=["协商区域检测为绿色主导"],
                should_save_image=False
            )

        return None

    def _compare_cropped(self, cropped1: np.ndarray, cropped2: np.ndarray, region_config: RegionConfig) -> ComparisonResult:
        """此策略的比较逻辑不基于裁剪区域的直接比较，因此该方法无需实现。"""
        pass

    def is_negociation(self, image: np.ndarray, trace_id: str = None) -> bool:
        """
        检查negotiation区域是否为绿色通道主导

        Args:
            image: 图片
            trace_id: 用于隔离不同捕获会话的ID

        Returns:
            bool: 如果negotiation区域是绿色通道主导，返回True，否则返回False
        """
        # 从配置加载器获取negotiation区域的配置
        config_loader = ConfigLoader.get_instance()
        comparison_config = config_loader.load_config()

        # 获取negotiation区域的配置
        negociation_configs = comparison_config.regions.get(RegionType.NEGOCIATION, [])
        if not negociation_configs:
            logger.warning("未找到negotiation区域配置")
            return False  # 如果没有配置，默认返回False

        # 筛选出checkpoint配置
        checkpoint_configs = [config for config in negociation_configs if config.name.endswith("checkpoint")]

        if not checkpoint_configs:
            logger.warning("未找到negotiation的checkpoint区域配置")
            return False  # 如果没有checkpoint配置，默认返回False

        for checkpoint_config in checkpoint_configs:
            cropped = self.crop_region(image, checkpoint_config)
            green_dominated = self._is_green_channel_dominant(cropped)

            if green_dominated:
                return True

        return False

    def _is_green_channel_dominant(self, img: np.ndarray, threshold: float = 15.0) -> bool:
        """
        检查图像区域是否以绿色通道为主导

        Args:
            img: 输入图像数组（BGR格式）
            threshold: 绿色主导的阈值百分比（绿色通道值要比其他通道高出多少）

        Returns:
            bool: 如果区域以绿色通道为主导返回True，否则返回False
        """
        # 确保图像是BGR格式
        if len(img.shape) != 3:
            logger.warning("输入的图像不是BGR格式，无法检测绿色通道")
            return False

        # 提取BGR通道
        b_channel = img[:,:,0].astype(float)
        g_channel = img[:,:,1].astype(float)
        r_channel = img[:,:,2].astype(float)

        # 计算绿色通道与其他通道的差值
        green_red_diff = g_channel - r_channel
        green_blue_diff = g_channel - b_channel

        # 针对深绿色的检测：
        # 1. 绿色通道值高于红色和蓝色通道
        # 2. 适当降低绿色通道的最小值要求，以检测深绿色
        green_dominant_pixels = (green_red_diff > threshold) & (green_blue_diff > threshold) & (g_channel > 30)

        # 额外检测深绿色：绿色占比较大但绝对值不高的情况
        dark_green_pixels = (g_channel > r_channel * 1.5) & (g_channel > b_channel * 1.5) & (g_channel > 30) & (g_channel < 100)

        # 合并两种绿色检测结果
        combined_green_pixels = green_dominant_pixels | dark_green_pixels

        # 计算绿色像素占比
        green_ratio = np.sum(combined_green_pixels) / (img.shape[0] * img.shape[1]) * 100

        # 绿色通道画面信息
        bgr_mean = np.mean(img, axis=(0,1))
        b_mean, g_mean, r_mean = bgr_mean

        # 输出调试信息
        logger.debug(f"BGR均值: B={b_mean:.1f}, G={g_mean:.1f}, R={r_mean:.1f}, G/R比={g_mean/r_mean if r_mean > 0 else 0:.2f}, G/B比={g_mean/b_mean if b_mean > 0 else 0:.2f}")

        # 设置判定阈值
        # 绿色主导像素占比超过40%则认为是以绿色通道为主导
        is_green_dominant = green_ratio > 40.0

        # 或者绿色通道均值明显高于其他通道也可判定为绿色主导
        if not is_green_dominant and g_mean > 0:
            if g_mean > r_mean * 1.3 and g_mean > b_mean * 1.3:
                is_green_dominant = True
                logger.debug("通过通道均值比例判断为绿色主导")

        return is_green_dominant
