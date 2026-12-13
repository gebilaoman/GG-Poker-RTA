import cv2
import numpy as np
from typing import List, Optional

from recognition.gg.models import ComparisonResult, RegionType, RegionConfig
from recognition.gg.strategies.base import RegionStrategy
from recognition.gg.config_loader import ConfigLoader
from recognition.util.logger import setup_logger

logger = setup_logger(__name__)


class BoxingRegionStrategy(RegionStrategy):
    """Boxing表情检测策略 - 检测红色拳套特征"""
    
    def __init__(self):
        super().__init__(RegionType.EMOJI)
    
    def compare(self, image1: np.ndarray, image2: np.ndarray, region_configs: List[RegionConfig], trace_id: str) -> Optional[ComparisonResult]:
        """
        比较emoji区域，检测boxing表情状态是否从"无"变为"有"。
        
        Args:
            image1: 第一张图片（旧状态）
            image2: 第二张图片（新状态）
            region_configs: 区域配置列表
            trace_id: 追踪ID
            
        Returns:
            Optional[ComparisonResult]: 如果检测到boxing状态出现，则返回比较结果，否则返回None。
        """
        # 检查旧图片是否符合boxing特征
        had_boxing = self.is_boxing_available(image1, trace_id)
        
        # 检查新图片是否符合boxing特征
        has_boxing = self.is_boxing_available(image2, trace_id)
        
        # 核心逻辑：当boxing状态从"无"变为"有"时，报告差异
        if not had_boxing and has_boxing:
            logger.info(f"[{trace_id}] 检测到boxing表情状态出现。")
            return ComparisonResult(
                is_different=True,
                reason="Boxing表情状态从无到有",
                region_type=self.region_type,
                details=[f"检测到boxing-red-checkpoint区域出现红色主导特征。"]
            )
            
        # 其他情况（一直有、一直没有、从有到无）不视为需要处理的差异
        return None
    
    def _compare_cropped(self, cropped1: np.ndarray, cropped2: np.ndarray, region_config: RegionConfig) -> ComparisonResult:
        """此策略的比较逻辑不基于裁剪区域的直接比较，因此该方法无需实现。"""
        pass
    
    def is_boxing_available(self, image: np.ndarray, trace_id: str = None) -> bool:
        """
        检查boxing-red-checkpoint区域是否为红色通道主导，同时boxing-white-checkpoint区域为白色主导（拳套+底色组合特征）
        
        Args:
            image: 图片
            trace_id: 用于隔离不同捕获会话的ID
            
        Returns:
            bool: 如果boxing-red-checkpoint区域是红色通道主导，返回True，否则返回False
        """
        # 从配置加载器获取emoji区域的配置
        config_loader = ConfigLoader.get_instance()
        comparison_config = config_loader.load_config()
        
        # 获取emoji区域的配置
        emoji_configs = comparison_config.regions.get(RegionType.EMOJI, [])
        if not emoji_configs:
            logger.warning("未找到emoji区域配置")
            return False
        
        # 筛选出boxing-red-checkpoint与boxing-white-checkpoint配置
        red_configs = [config for config in emoji_configs if "boxing-red-checkpoint" in config.name]
        white_configs = [config for config in emoji_configs if "boxing-white-checkpoint" in config.name]
        
        if not red_configs:
            logger.warning("未找到boxing-red-checkpoint区域配置")
            return False
        if not white_configs:
            logger.warning("未找到boxing-white-checkpoint区域配置")
            return False
        
        red_detected = False
        for select_config in red_configs:
            cropped = self.crop_region(image, select_config)
            red_dominated = self._is_red_channel_dominant(cropped)
            if red_dominated:
                red_detected = True
                logger.debug(f"[{trace_id}] boxing-red-checkpoint区域检测到红色主导")
                break
        
        white_detected = False
        for select_config in white_configs:
            cropped = self.crop_region(image, select_config)
            white_dominated = self._is_white_dominant(cropped)
            if white_dominated:
                white_detected = True
                logger.debug(f"[{trace_id}] boxing-white-checkpoint区域检测到白色主导")
                break
        
        return red_detected and white_detected
    
    def _is_red_channel_dominant(self, img: np.ndarray, threshold: float = 15.0) -> bool:
        """
        检查图像区域是否以红色通道为主导
        
        Args:
            img: 输入图像数组（BGR格式）
            threshold: 红色主导的阈值（红色通道值要比其他通道高出多少）
            
        Returns:
            bool: 如果区域以红色通道为主导返回True，否则返回False
        """
        # 确保图像是BGR格式
        if len(img.shape) != 3:
            logger.warning("输入的图像不是BGR格式，无法检测红色通道")
            return False
        
        # 提取BGR通道
        b_channel = img[:, :, 0].astype(float)
        g_channel = img[:, :, 1].astype(float)
        r_channel = img[:, :, 2].astype(float)
        
        # 计算红色通道与其他通道的差值
        red_green_diff = r_channel - g_channel
        red_blue_diff = r_channel - b_channel
        
        # 针对红色的检测：
        # 1. 红色通道值高于绿色和蓝色通道
        # 2. 红色通道需要有一定的亮度
        red_dominant_pixels = (red_green_diff > threshold) & (red_blue_diff > threshold) & (r_channel > 50)
        
        # 额外检测深红色：红色占比较大但绝对值不高的情况
        dark_red_pixels = (r_channel > g_channel * 1.5) & (r_channel > b_channel * 1.5) & (r_channel > 25) & (r_channel < 170)
        
        # 非常暗的深红（接近黑红）检测：亮度更低但红色比例更高
        very_dark_red_pixels = (
            (r_channel > g_channel * 1.8) &
            (r_channel > b_channel * 1.8) &
            (r_channel >= 15) & (r_channel <= 90)
        )
        
        # 合并三种红色检测结果
        combined_red_pixels = red_dominant_pixels | dark_red_pixels | very_dark_red_pixels
        
        # 计算红色像素占比
        red_ratio = np.sum(combined_red_pixels) / (img.shape[0] * img.shape[1]) * 100
        
        # 红色通道画面信息
        bgr_mean = np.mean(img, axis=(0, 1))
        b_mean, g_mean, r_mean = bgr_mean
        
        # 输出调试信息
        logger.debug(f"BGR均值: B={b_mean:.1f}, G={g_mean:.1f}, R={r_mean:.1f}, 红色像素占比={red_ratio:.1f}%")
        
        # 设置判定阈值
        # 红色主导像素占比超过40%则认为是以红色通道为主导
        is_red_dominant = red_ratio > 40.0
        
        # 或者红色通道均值明显高于其他通道也可判定为红色主导
        if not is_red_dominant and r_mean > 0:
            if (r_mean > g_mean * 1.3 and r_mean > b_mean * 1.3):
                is_red_dominant = True
                logger.debug("通过通道均值比例判断为红色主导")
        
        return is_red_dominant

    def _is_white_dominant(self, img: np.ndarray, brightness_threshold: float = 200.0, saturation_threshold: float = 40.0, ratio_threshold: float = 35.0) -> bool:
        """
        检查图像区域是否以白色为主导（高亮度+低饱和度）
        """
        if len(img.shape) != 3:
            logger.warning("输入的图像不是BGR格式，无法检测白色主导")
            return False
        
        hsv_img = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        h_channel, s_channel, v_channel = cv2.split(hsv_img)
        
        white_pixels = (v_channel >= brightness_threshold) & (s_channel <= saturation_threshold)
        white_ratio = np.sum(white_pixels) / (img.shape[0] * img.shape[1]) * 100
        
        v_mean = float(np.mean(v_channel))
        s_mean = float(np.mean(s_channel))
        
        logger.debug(f"HSV均值: H={np.mean(h_channel):.1f}, S={s_mean:.1f}, V={v_mean:.1f}, 白色像素占比={white_ratio:.1f}%")
        
        if white_ratio >= ratio_threshold:
            return True
        
        # 亮度较高且饱和度较低时也认为白色主导
        if v_mean >= brightness_threshold and s_mean <= saturation_threshold * 1.2:
            logger.debug("通过HSV均值判断为白色主导")
            return True
        
        return False
