import time
from typing import Optional, List

import cv2
import numpy as np
from cnocr import CnOcr

from recognition.gg.models import ComparisonResult, RegionType, RegionConfig
from recognition.gg.strategies.base import RegionStrategy
from recognition.gg.config_loader import ConfigLoader
from recognition.gg.holem.community_cards_util import crop_image_from_object, get_result_from_cnocr
from recognition.util.logger import setup_logger

logger = setup_logger(__name__)

# GG Care 弹窗 '关闭' 按钮的绝对坐标（用于OCR检测）
GG_CARE_CLOSE_OCR_POSITION = (219, 681, 43, 29)


class GGCareRegionStrategy(RegionStrategy):
    """GG Care 弹窗检测策略
    
    检测分两步：
    1. 检测指定点位是否从绿色变为蓝色（说明可能出现了 gg_care 弹窗）
    2. 使用 OCR 检测是否出现了 '关闭' 文字（确认弹窗存在）
    """
    
    def __init__(self):
        super().__init__(RegionType.GG_CARE)
        self._ocr = CnOcr(model_name='densenet-lite-fc')
    
    def compare(self, image1: np.ndarray, image2: np.ndarray, region_configs: List[RegionConfig], trace_id: str) -> Optional[ComparisonResult]:
        """
        比较 gg_care 区域，检测从绿色主导转为蓝色主导的变化
        
        Args:
            image1: 第一张图片（基准图）
            image2: 第二张图片（当前图）
            region_configs: 区域配置列表
            trace_id: 追踪ID
            
        Returns:
            Optional[ComparisonResult]: 比较结果，如果没有差异则返回None
        """
        if not region_configs:
            return None
        
        # 获取蓝色检查点配置
        blue_checkpoint_config = None
        
        for region_config in region_configs:
            if "blue-checkpoint" in region_config.name:
                blue_checkpoint_config = region_config
        
        if not blue_checkpoint_config:
            return None
        
        # 第一步：检测点位是否从绿色变为蓝色
        result = self._compare_region(image1, image2, blue_checkpoint_config)
        if result.is_different:
            logger.debug(f"[{trace_id}] GG_CARE 第一步检测通过: 检测到从绿色变为蓝色的变化")
            
            # 第二步：使用 OCR 检测是否出现 '关闭' 文字
            is_close_button = self._detect_close_button_by_ocr(image2.copy())
            if is_close_button:
                logger.info(f"[{trace_id}] GG_CARE 检测确认: 检测到 '关闭' 按钮，确认 GG Care 弹窗出现")
                result.details.append("OCR检测到 '关闭' 按钮，确认 GG Care 弹窗")
                return result
            else:
                logger.debug(f"[{trace_id}] GG_CARE OCR 验证失败: 未检测到 '关闭' 按钮")
                return None
        
        return None
    
    def _compare_cropped(self, cropped1: np.ndarray, cropped2: np.ndarray, region_config: RegionConfig) -> ComparisonResult:
        """
        比较裁剪后的区域，检测从绿色主导转为蓝色主导的变化
        
        Args:
            cropped1: 第一张裁剪后的图片
            cropped2: 第二张裁剪后的图片
            region_config: 区域配置
            
        Returns:
            ComparisonResult: 比较结果
        """
        total_start_time = time.time()
        details = []
        
        # 分析第一张图片的颜色特征
        is_green_dominant1 = self._is_green_channel_dominant(cropped1)
        is_blue_dominant1 = self._is_blue_channel_dominant(cropped1)
        
        # 分析第二张图片的颜色特征
        is_green_dominant2 = self._is_green_channel_dominant(cropped2)
        is_blue_dominant2 = self._is_blue_channel_dominant(cropped2)
        
        # 计算颜色占比
        green_ratio1 = self._calculate_green_ratio(cropped1)
        green_ratio2 = self._calculate_green_ratio(cropped2)
        blue_ratio1 = self._calculate_blue_ratio(cropped1)
        blue_ratio2 = self._calculate_blue_ratio(cropped2)
        
        # 记录分析结果
        details.append(f"图片1 - 绿色占比: {green_ratio1:.2f}%, 蓝色占比: {blue_ratio1:.2f}%")
        details.append(f"图片2 - 绿色占比: {green_ratio2:.2f}%, 蓝色占比: {blue_ratio2:.2f}%")
        details.append(f"图片1 - 绿色主导: {is_green_dominant1}, 蓝色主导: {is_blue_dominant1}")
        details.append(f"图片2 - 绿色主导: {is_green_dominant2}, 蓝色主导: {is_blue_dominant2}")
        
        # 判定条件: 从绿色主导转为蓝色主导
        is_critical_change = is_green_dominant1 and is_blue_dominant2
        
        # 额外的变化检测：显著的颜色变化
        green_ratio_change = abs(green_ratio1 - green_ratio2)
        blue_ratio_change = abs(blue_ratio1 - blue_ratio2)
        significant_change = green_ratio_change > 30 or blue_ratio_change > 30
        
        # 综合判断
        is_gg_care_triggered = is_critical_change or (significant_change and is_blue_dominant2)
        
        reason = f"GG_CARE区域({region_config.name})"
        if is_critical_change:
            reason += "检测到从绿色主导转为蓝色主导的关键变化"
        elif significant_change and is_blue_dominant2:
            reason += "检测到显著颜色变化且当前为蓝色主导"
        else:
            reason += "未检测到异常变化"
        
        # 计时结束
        total_end_time = time.time()
        total_time = total_end_time - total_start_time
        details.append(f"总耗时: {total_time*1000:.2f}ms")
        
        return ComparisonResult(
            is_different=is_gg_care_triggered,
            reason=reason,
            region_type=RegionType.GG_CARE,
            details=details
        )
    
    def _is_green_channel_dominant(self, image: np.ndarray) -> bool:
        """检查图片是否为绿色通道主导"""
        if len(image.shape) == 2:
            return False
        
        b, g, r = cv2.split(image)
        avg_b = np.mean(b)
        avg_g = np.mean(g)
        avg_r = np.mean(r)
        
        green_threshold = 15
        return avg_g > avg_b + green_threshold and avg_g > avg_r + green_threshold
    
    def _is_blue_channel_dominant(self, image: np.ndarray) -> bool:
        """
        检查图片是否为蓝色通道主导
        
        Args:
            image: 图片数组
            
        Returns:
            bool: 如果蓝色通道主导，返回True
        """
        if len(image.shape) == 2:
            return False
        
        b, g, r = cv2.split(image)
        avg_b = np.mean(b)
        avg_g = np.mean(g)
        avg_r = np.mean(r)
        
        # 蓝色通道主导的条件：蓝色通道明显高于其他通道
        blue_threshold = 10
        return avg_b > avg_g + blue_threshold and avg_b > avg_r + blue_threshold
    
    def _calculate_green_ratio(self, image: np.ndarray) -> float:
        """计算绿色像素的占比"""
        if len(image.shape) == 2:
            return 0.0
        
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        lower_green = np.array([40, 50, 50])
        upper_green = np.array([80, 255, 255])
        green_mask = cv2.inRange(hsv, lower_green, upper_green)
        
        total_pixels = green_mask.shape[0] * green_mask.shape[1]
        green_pixels = np.sum(green_mask > 0)
        
        return (green_pixels / total_pixels) * 100
    
    def _calculate_blue_ratio(self, image: np.ndarray) -> float:
        """
        计算蓝色像素的占比
        
        Args:
            image: 图片数组
            
        Returns:
            float: 蓝色像素占比（百分比）
        """
        if len(image.shape) == 2:
            return 0.0
        
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        # 蓝色范围（HSV）
        lower_blue = np.array([100, 50, 50])
        upper_blue = np.array([130, 255, 255])
        blue_mask = cv2.inRange(hsv, lower_blue, upper_blue)
        
        total_pixels = blue_mask.shape[0] * blue_mask.shape[1]
        blue_pixels = np.sum(blue_mask > 0)
        
        return (blue_pixels / total_pixels) * 100
    
    def _detect_close_button_by_ocr(self, image: np.ndarray) -> bool:
        """
        使用 OCR 检测图片中是否出现 '关闭' 文字
        
        Args:
            image: 图片数组 (OpenCV BGR 格式)
            
        Returns:
            bool: 如果检测到 '关闭' 文字，返回 True
        """
        try:
            x, y, w, h = GG_CARE_CLOSE_OCR_POSITION
            
            # 从 numpy 数组中裁剪（image 是 OpenCV BGR 格式）
            cropped = crop_image_from_object(image, x, y, w, h)
            if not cropped:
                return False
            
            # 转换为 NumPy 数组进行 OCR
            np_image = np.array(cropped)
            ocr_result = get_result_from_cnocr(self._ocr, np_image)
            
            if ocr_result and ocr_result.get('text'):
                text = ocr_result['text']
                text_lower = text.lower()
                logger.debug(f"GG_CARE OCR检测结果: {text}")
                keywords = ['关闭', '关', '闭']
                if any(keyword in text for keyword in keywords) or 'close' in text_lower:
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"GG_CARE OCR检测时发生错误: {e}")
            return False
    
    def check_gg_care_status(self, image: np.ndarray, trace_id: str = None) -> bool:
        """
        检查当前图片是否出现 GG Care 弹窗状态
        
        Args:
            image: 图片
            trace_id: 用于隔离不同捕获会话的ID
            
        Returns:
            bool: 如果检测到 GG Care 弹窗，返回 True，否则返回 False
        """
        # 从配置加载器获取 gg_care 区域的配置
        config_loader = ConfigLoader.get_instance()
        comparison_config = config_loader.load_config()
        
        # 获取 gg_care 区域的配置
        gg_care_configs = comparison_config.regions.get(RegionType.GG_CARE, [])
        if not gg_care_configs:
            logger.warning(f"[{trace_id}] 未找到 gg_care 区域配置")
            return False
        
        # 获取蓝色检查点配置
        blue_checkpoint_config = None
        
        for region_config in gg_care_configs:
            if "blue-checkpoint" in region_config.name:
                blue_checkpoint_config = region_config
        
        # 检查蓝色检查点是否为蓝色主导
        if blue_checkpoint_config:
            blue_cropped = self.crop_region(image, blue_checkpoint_config)
            is_blue_dominant = self._is_blue_channel_dominant(blue_cropped)
            blue_ratio = self._calculate_blue_ratio(blue_cropped)
            
            if is_blue_dominant and blue_ratio > 30:
                # 第二步: OCR 检测 '关闭' 文字
                is_close_button = self._detect_close_button_by_ocr(image.copy())
                if is_close_button:
                    logger.debug(f"[{trace_id}] 检测到 GG Care 弹窗: 蓝色区域{blue_checkpoint_config.name}(蓝色占比{blue_ratio:.2f}%), OCR确认 '关闭' 按钮存在")
                    return True
                else:
                    logger.debug(f"[{trace_id}] GG Care 状态检查: 蓝色检查点异常但 OCR 未检测到 '关闭' 按钮")
                    return False
        
        return False
