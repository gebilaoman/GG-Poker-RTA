import os
import numpy as np
from typing import List, Optional
from datetime import datetime
import cv2
from cnocr import CnOcr

from recognition.gg.models import ComparisonResult, RegionType, RegionConfig
from recognition.gg.strategies.base import RegionStrategy
from recognition.gg.config_loader import ConfigLoader
from recognition.util.logger import setup_logger
from recognition.context.context import context

logger = setup_logger(__name__)

class InsuranceRegionStrategy(RegionStrategy):
    def __init__(self):
        super().__init__(RegionType.INSURANCE)

    def compare(self, image1: np.ndarray, image2: np.ndarray, region_configs: List[RegionConfig], trace_id: str) -> Optional[ComparisonResult]:
        """
        比较insurance区域，检测是否出现黄色。
        当状态从"非黄色"变为"黄色"时，返回比较结果。

        Args:
            image1: 第一张图片（旧状态）
            image2: 第二张图片（新状态）
            region_configs: 区域配置列表
            trace_id: 追踪ID

        Returns:
            Optional[ComparisonResult]: 如果检测到保险状态出现，则返回比较结果。
        """
        # 检查当前是否为黄色
        has_insurance_now = self.is_insurance(image2, trace_id)
        # 检查之前是否为黄色
        had_insurance_before = self.is_insurance(image1, trace_id)

        # 核心逻辑：从无到有时触发
        if has_insurance_now and not had_insurance_before:
            logger.info(f"[{trace_id}] 检测到保险区域变黄。")
            return ComparisonResult(
                is_different=True,
                reason="检测到保险区域变黄",
                region_type=self.region_type,
                details=["保险区域检测为黄色主导"],
                should_save_image=False
            )

        return None

    def _compare_cropped(self, cropped1: np.ndarray, cropped2: np.ndarray, region_config: RegionConfig) -> ComparisonResult:
        """此策略的比较逻辑不基于裁剪区域的直接比较，因此该方法无需实现。"""
        pass

    def is_insurance(self, image: np.ndarray, trace_id: str = None) -> bool:
        """
        检查insurance区域是否为黄色主导

        Args:
            image: 图片
            trace_id: 用于隔离不同捕获会话的ID

        Returns:
            bool: 如果insurance区域是黄色主导，返回True，否则返回False
        """
        # 从配置加载器获取insurance区域的配置
        config_loader = ConfigLoader.get_instance()
        comparison_config = config_loader.load_config()

        # 获取insurance区域的配置
        insurance_configs = comparison_config.regions.get(RegionType.INSURANCE, [])
        if not insurance_configs:
            logger.warning("未找到insurance区域配置")
            return False

        # 筛选出checkpoint配置
        checkpoint_configs = [config for config in insurance_configs if config.name.endswith("checkpoint")]

        if not checkpoint_configs:
            logger.warning("未找到insurance的checkpoint区域配置")
            return False

        for checkpoint_config in checkpoint_configs:
            cropped = self.crop_region(image, checkpoint_config)
            yellow_dominated = self._is_yellow_channel_dominant(cropped)

            if yellow_dominated:
                return True

        return False

    def _is_yellow_channel_dominant(self, img: np.ndarray) -> bool:
        """
        检查图像区域是否以黄色为主导
        
        黄色在BGR中的特征：R和G通道都较高，B通道较低
        在HSV中黄色的H值大约在20-35范围

        Args:
            img: 输入图像数组（BGR格式）

        Returns:
            bool: 如果区域以黄色为主导返回True，否则返回False
        """
        if len(img.shape) != 3:
            logger.warning("输入的图像不是BGR格式，无法检测黄色通道")
            return False

        # 方法1：HSV颜色空间检测黄色
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        # 黄色在HSV中的范围（H: 15-40, S: 50-255, V: 50-255）
        lower_yellow = np.array([15, 50, 50])
        upper_yellow = np.array([40, 255, 255])
        yellow_mask = cv2.inRange(hsv, lower_yellow, upper_yellow)

        total_pixels = yellow_mask.shape[0] * yellow_mask.shape[1]
        yellow_pixels = np.sum(yellow_mask > 0)
        yellow_ratio = (yellow_pixels / total_pixels) * 100

        # 方法2：BGR通道比例检测黄色（R和G高，B低）
        b_channel = img[:, :, 0].astype(float)
        g_channel = img[:, :, 1].astype(float)
        r_channel = img[:, :, 2].astype(float)

        b_mean = np.mean(b_channel)
        g_mean = np.mean(g_channel)
        r_mean = np.mean(r_channel)

        logger.debug(
            f"Insurance黄色检测 - BGR均值: B={b_mean:.1f}, G={g_mean:.1f}, R={r_mean:.1f}, "
            f"黄色占比: {yellow_ratio:.1f}%"
        )

        # 判定条件1：HSV黄色像素占比超过40%
        is_yellow_dominant = yellow_ratio > 40.0

        # 判定条件2：R和G通道都明显高于B通道（黄色 = 红 + 绿）
        if not is_yellow_dominant:
            if r_mean > 80 and g_mean > 80 and b_mean < r_mean * 0.6 and b_mean < g_mean * 0.6:
                is_yellow_dominant = True
                logger.debug("通过BGR通道比例判断为黄色主导")

        return is_yellow_dominant
