import time
from typing import Tuple, Optional, List

import cv2
import numpy as np
from cnocr import CnOcr

from recognition.gg.holem.community_cards_util import is_i_back_button_visible_by_image
from recognition.gg.models import ComparisonResult, RegionType, RegionConfig
from recognition.gg.strategies.base import RegionStrategy
from recognition.gg.config_loader import ConfigLoader
from recognition.util.logger import setup_logger

logger = setup_logger(__name__)

class IBackRegionStrategy(RegionStrategy):
    def __init__(self):
        super().__init__(RegionType.I_BACK)
        self._ocr = CnOcr(model_name='densenet-lite-fc')
    
    def compare(self, image1: np.ndarray, image2: np.ndarray, region_configs: List[RegionConfig], trace_id: str) -> Optional[ComparisonResult]:
        """
        比较i_back区域，检测从绿色主导转为黑色主导的变化
        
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
            
        # 分别获取黑色检查点和绿色检查点的配置
        black_checkpoint_config = None
        green_checkpoint_config = None
        
        for region_config in region_configs:
            if "black-checkpoint" in region_config.name:
                black_checkpoint_config = region_config
            elif "green-checkpoint" in region_config.name:
                green_checkpoint_config = region_config
        
        # 如果找到了黑色检查点配置，进行从绿变黑的检测
        if black_checkpoint_config:
            result = self._compare_region(image1, image2, black_checkpoint_config)
            if result.is_different:
                # 如果检测到从绿变黑的变化，还需要检查绿色检查点
                if green_checkpoint_config:
                    # 检查新图中绿色检查点是否为绿色主导
                    green_cropped2 = self.crop_region(image2, green_checkpoint_config)
                    is_green_dominant_in_new = self._is_green_channel_dominant(green_cropped2)
                    green_ratio_in_new = self._calculate_green_ratio(green_cropped2)
                    
                    if is_green_dominant_in_new:
                        result.details.append(f"绿色检查点验证通过: 绿色占比{green_ratio_in_new:.2f}%")
                        logger.debug(f"[{trace_id}] I_BACK区域比较结果: 检测到有效变化 {result}")

                        ## 增加一下ocr识别
                        is_i_back = is_i_back_button_visible_by_image(image2.copy(),self._ocr)
                        if is_i_back:
                            return result
                        else:
                            return None
                    else:
                        result.details.append(f"绿色检查点验证失败: 绿色占比{green_ratio_in_new:.2f}%，不是绿色主导")
                        result.is_different = False
                        result.reason += "，但绿色检查点验证失败"
                        logger.debug(f"[{trace_id}] I_BACK区域比较: 检测到颜色变化但绿色检查点验证失败")
                        return None
                else:
                    # 如果没有绿色检查点配置，按原逻辑处理
                    logger.info(f"[{trace_id}] I_BACK区域比较结果: 检测到异常变化 {result}")
                    return result

        return None
    
    def _compare_cropped(self, cropped1: np.ndarray, cropped2: np.ndarray, region_config: RegionConfig) -> ComparisonResult:
        """
        比较裁剪后的区域，检测从绿色主导转为黑色主导的变化
        
        Args:
            cropped1: 第一张裁剪后的图片
            cropped2: 第二张裁剪后的图片
            region_config: 区域配置
            
        Returns:
            ComparisonResult: 比较结果
        """
        total_start_time = time.time()
        details = []
        timing_details = []
        
        # 分析第一张图片的颜色特征
        is_green_dominant1 = self._is_green_channel_dominant(cropped1)
        is_black_dominant1 = self._is_black_dominant(cropped1)
        
        # 分析第二张图片的颜色特征
        is_green_dominant2 = self._is_green_channel_dominant(cropped2)
        is_black_dominant2 = self._is_black_dominant(cropped2)
        
        # 计算绿色和黑色的占比
        green_ratio1 = self._calculate_green_ratio(cropped1)
        green_ratio2 = self._calculate_green_ratio(cropped2)
        black_ratio1 = self._calculate_black_ratio(cropped1)
        black_ratio2 = self._calculate_black_ratio(cropped2)
        
        # 记录分析结果
        details.append(f"图片1 - 绿色占比: {green_ratio1:.2f}%, 黑色占比: {black_ratio1:.2f}%")
        details.append(f"图片2 - 绿色占比: {green_ratio2:.2f}%, 黑色占比: {black_ratio2:.2f}%")
        details.append(f"图片1 - 绿色主导: {is_green_dominant1}, 黑色主导: {is_black_dominant1}")
        details.append(f"图片2 - 绿色主导: {is_green_dominant2}, 黑色主导: {is_black_dominant2}")
        
        # 判定条件: 从绿色主导转为黑色主导
        is_critical_change = is_green_dominant1 and is_black_dominant2
        
        # 额外的变化检测：显著的颜色变化
        green_ratio_change = abs(green_ratio1 - green_ratio2)
        black_ratio_change = abs(black_ratio1 - black_ratio2)
        significant_change = green_ratio_change > 30 or black_ratio_change > 30
        
        # 综合判断
        is_i_back_triggered = is_critical_change or (significant_change and is_black_dominant2)
        
        reason = f"I_BACK区域({region_config.name})"
        if is_critical_change:
            reason += "检测到从绿色主导转为黑色主导的关键变化"
        elif significant_change and is_black_dominant2:
            reason += "检测到显著颜色变化且当前为黑色主导"
        else:
            reason += "未检测到异常变化"
        
        # 计时结束
        total_end_time = time.time()
        total_time = total_end_time - total_start_time
        timing_details.append(f"总耗时: {total_time*1000:.2f}ms")
        
        # 添加时间统计到详情
        details.extend(timing_details)
        
        return ComparisonResult(
            is_different=is_i_back_triggered,
            reason=reason,
            region_type=RegionType.I_BACK,
            details=details
        )
    
    def _is_green_channel_dominant(self, image: np.ndarray) -> bool:
        """
        检查图片是否为绿色通道主导
        
        Args:
            image: 图片数组
            
        Returns:
            bool: 如果绿色通道主导，返回True
        """
        if len(image.shape) == 2:
            # 灰度图无法判断颜色，返回False
            return False
        
        # 分离BGR通道
        b, g, r = cv2.split(image)
        
        # 计算各通道的平均值
        avg_b = np.mean(b)
        avg_g = np.mean(g)
        avg_r = np.mean(r)
        
        # 绿色通道主导的条件：绿色通道明显高于其他通道
        green_threshold = 15  # 绿色通道需要比其他通道高出的最小值
        return avg_g > avg_b + green_threshold and avg_g > avg_r + green_threshold
    
    def _is_black_dominant(self, image: np.ndarray) -> bool:
        """
        检查图片是否为黑色主导
        
        Args:
            image: 图片数组
            
        Returns:
            bool: 如果黑色主导，返回True
        """
        # 转换为灰度图
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        
        # 计算平均亮度
        avg_brightness = np.mean(gray)
        
        # 黑色主导的条件：平均亮度低于阈值
        black_threshold = 50  # 黑色阈值
        # print(f"i_back avg_brightness: {avg_brightness}, black_threshold: {black_threshold}")
        return avg_brightness < black_threshold
    
    def _calculate_green_ratio(self, image: np.ndarray) -> float:
        """
        计算绿色像素的占比
        
        Args:
            image: 图片数组
            
        Returns:
            float: 绿色像素占比（百分比）
        """
        if len(image.shape) == 2:
            return 0.0
        
        # 转换到HSV色彩空间
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        
        # 定义绿色范围（HSV）
        lower_green = np.array([40, 50, 50])
        upper_green = np.array([80, 255, 255])
        
        # 创建绿色掩码
        green_mask = cv2.inRange(hsv, lower_green, upper_green)
        
        # 计算绿色像素占比
        total_pixels = green_mask.shape[0] * green_mask.shape[1]
        green_pixels = np.sum(green_mask > 0)
        
        return (green_pixels / total_pixels) * 100
    
    def _calculate_black_ratio(self, image: np.ndarray) -> float:
        """
        计算黑色像素的占比
        
        Args:
            image: 图片数组
            
        Returns:
            float: 黑色像素占比（百分比）
        """
        # 转换为灰度图
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        
        # 定义黑色阈值
        black_threshold = 50
        
        # 创建黑色掩码
        black_mask = gray < black_threshold
        
        # 计算黑色像素占比
        total_pixels = black_mask.shape[0] * black_mask.shape[1]
        black_pixels = np.sum(black_mask)
        
        return (black_pixels / total_pixels) * 100

    def check_i_back_status(self, image: np.ndarray, trace_id: str = None) -> bool:
        """
        检查当前图片是否出现I_BACK异常状态
        
        Args:
            image: 图片
            trace_id: 用于隔离不同捕获会话的ID
            
        Returns:
            bool: 如果检测到I_BACK异常状态，返回True，否则返回False
        """
        # 从配置加载器获取i_back区域的配置
        config_loader = ConfigLoader.get_instance()
        comparison_config = config_loader.load_config()
        
        # 获取i_back区域的配置
        i_back_configs = comparison_config.regions.get(RegionType.I_BACK, [])
        if not i_back_configs:
            logger.warning(f"[{trace_id}] 未找到i_back区域配置")
            return False  # 如果没有配置，默认返回False
        
        # 分别获取黑色检查点和绿色检查点的配置
        black_checkpoint_config = None
        green_checkpoint_config = None
        
        for region_config in i_back_configs:
            if "black-checkpoint" in region_config.name:
                black_checkpoint_config = region_config
            elif "green-checkpoint" in region_config.name:
                green_checkpoint_config = region_config
        
        # 检查黑色检查点是否为黑色主导
        if black_checkpoint_config:
            black_cropped = self.crop_region(image, black_checkpoint_config)
            is_black_dominant = self._is_black_dominant(black_cropped)
            black_ratio = self._calculate_black_ratio(black_cropped)
            
            # 如果黑色占比很高，说明可能出现了I_BACK弹窗
            if is_black_dominant and black_ratio > 70:
                # 如果有绿色检查点配置，还需要验证绿色检查点
                if green_checkpoint_config:
                    green_cropped = self.crop_region(image, green_checkpoint_config)
                    is_green_dominant = self._is_green_channel_dominant(green_cropped)
                    green_ratio = self._calculate_green_ratio(green_cropped)
                    
                    if is_green_dominant:
                        logger.debug(f"[{trace_id}] 检测到I_BACK异常状态: 黑色区域{black_checkpoint_config.name}(黑色占比{black_ratio:.2f}%), 绿色区域{green_checkpoint_config.name}(绿色占比{green_ratio:.2f}%)验证通过")
                        return True
                    else:
                        logger.debug(f"[{trace_id}] I_BACK状态检查: 黑色检查点异常但绿色检查点验证失败，绿色占比{green_ratio:.2f}%")
                        return False
                else:
                    # 如果没有绿色检查点配置，按原逻辑处理
                    logger.info(f"[{trace_id}] 检测到I_BACK异常状态: 区域{black_checkpoint_config.name}, 黑色占比{black_ratio:.2f}%")
                    return True
        
        return False
