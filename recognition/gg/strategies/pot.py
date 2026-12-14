from recognition.gg.strategies.base import RegionStrategy
from recognition.gg.models import ComparisonResult, RegionType, RegionConfig
import numpy as np
import cv2
from skimage.metrics import structural_similarity as ssim
import time
from typing import Tuple, List, Optional
from recognition.gg.config_loader import ConfigLoader
from recognition.gg.holem.community_cards_util import get_pot_size
from recognition.util.logger import setup_logger
from recognition.util.global_var_manager import get_global_var_manager
from recognition.gg.strategies.player_chips import PlayerChipsRegionStrategy
from recognition.gg.strategies.insurance import InsuranceRegionStrategy
from recognition.gg.util.gg_util import detect_border_obstruction
from recognition.gg.strategies.hands import HandsRegionStrategy
from recognition.gg.strategies.cards import CardsRegionStrategy
logger = setup_logger(__name__)  # 使用新的日志配置

class PotRegionStrategy(RegionStrategy):
    def __init__(self):
        super().__init__(RegionType.POT)
        # 定义筹码区域的预期颜色特征配置
        self.max_edge_ratio = 0.22  # 边缘像素的最大比例
        self.h_std_threshold = 22.0  # 色相标准差阈值
        self.max_score_threshold = 45  # 最大分数阈值
        self.avg_score_threshold = 18  # 平均分数阈值
        self.hands_strategy = HandsRegionStrategy()
        self.cards_strategy = CardsRegionStrategy()

    def compare(self, image1: np.ndarray, image2: np.ndarray, region_configs: List[RegionConfig], trace_id: str) -> Optional[ComparisonResult]:
        """
        比较底池区域
        
        Args:
            image1: 第一张图片
            image2: 第二张图片
            region_configs: 区域配置列表
            
        Returns:
            Optional[ComparisonResult]: 比较结果，如果没有差异则返回None
        """
        # 底池区域只有一个配置
        if not region_configs:
            return None
        
        # 检查底池区域是否被遮挡
        image2_cropped = self.crop_region(image2, region_configs[0])
        # print("底池 pot 遮盖检查")
        # self._preview_images(image2_cropped, image2_cropped, f"POT遮挡")
        edge_valid = detect_border_obstruction(image2_cropped, 
                                               self.max_score_threshold, 
                                               self.avg_score_threshold,
                                                cover_color="red", 
                                                cover_threshold=0.4)
        if not edge_valid:
            logger.debug(f"底池区域被遮挡，不再比较")
            return None
        
        # 检查玩家筹码区域是否有效 - 使用缓存结果
        player_chips_strategy = PlayerChipsRegionStrategy()
        player_chips_valid = player_chips_strategy.double_check_chips_edge(image2, trace_id)
            
        # 检查是否是保险牌
        insurance_strategy = InsuranceRegionStrategy()
        is_insurance_active = insurance_strategy.is_insurance(image2)
        
        if not player_chips_valid and not is_insurance_active:
            logger.debug("筹码区域被遮挡或无效，且不是保险，不再比较")
            return None
        
        if not player_chips_valid and is_insurance_active:
            logger.debug("筹码区域被遮挡或无效，但检测到保险，继续比较")
        
        # 检查Hero手牌动画
        is_hero_hands_animation = self.hands_strategy.is_hero_hands_animation_new(image2)
        if is_hero_hands_animation:
            logger.info(f"底池区域比较结果: Hero动画中，不再比较")
            return None
            
        cards_animation_ratio = self.cards_strategy.is_community_cards_animation(image2)
        for card_name, is_card_animation in cards_animation_ratio.items():
            if is_card_animation:
                logger.debug(f"底池区域比较结果: 公共牌{card_name}动画中，不再比较")
                return None

        result = self._compare_region(image1, image2, region_configs[0])
        logger.debug(f"底池区域比较结果: {result}")
        if result.is_different:
            logger.debug(f"底池区域比较结果: 有差异 {result}")
            return result
        else:
            logger.debug("底池区域比较结果: 无差异")
            # 图像比对无差异时，使用OCR进行二次比较
            ocr_result = self.pot_ocr_compare(image1, image2)
            if ocr_result:
                logger.debug(f"OCR检测到底池变化: {ocr_result}")
                return ocr_result
        return None
    
    def _compare_cropped(self, cropped1: np.ndarray, cropped2: np.ndarray, region_config: RegionConfig) -> ComparisonResult:
        """
        比较裁剪后的区域 - 优化版本
        采用顺序执行的策略，从计算成本低的方法开始，有差异时提前返回
        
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
        is_different = False
        reason = "底池区域无变化"
        
        # 转换为彩色图用于后续处理
        color1 = cropped1.copy()
        color2 = cropped2.copy()
        
        # 将图像转换为灰度图
        if len(cropped1.shape) == 3:
            gray1 = cv2.cvtColor(cropped1, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(cropped2, cv2.COLOR_BGR2GRAY)
        else:
            gray1 = cropped1.copy()
            gray2 = cropped2.copy()
            
        # 确保图像大小相同
        if gray1.shape != gray2.shape:
            min_height = min(gray1.shape[0], gray2.shape[0])
            min_width = min(gray1.shape[1], gray2.shape[1])
            gray1 = cv2.resize(gray1, (min_width, min_height))
            gray2 = cv2.resize(gray2, (min_width, min_height))
            color1 = cv2.resize(color1, (min_width, min_height))
            color2 = cv2.resize(color2, (min_width, min_height))

        # 步骤1: 首先尝试二值化比对（最快）
        step_start_time = time.time()
        is_similar, binary_similarity = self._compare_binary(gray1, gray2)
        binary_time = time.time() - step_start_time
        details.append(f"二值化相似度: {binary_similarity:.4f}")
        timing_details.append(f"二值化对比耗时: {binary_time*1000:.2f}ms")
        
        if not is_similar:  # 如果二值化检测到差异，直接返回结果
            is_different = True
            reason = "底池区域发生变化（二值化检测）"
            logger.debug(f"二值化检测到底池区域变化，相似度: {binary_similarity:.4f}")
        else:
            # 步骤2: 如果二值化没检测到差异，尝试SSIM
            step_start_time = time.time()
            ssim_score = self._compare_ssim(gray1, gray2)
            ssim_time = time.time() - step_start_time
            details.append(f"SSIM相似度: {ssim_score:.4f}")
            timing_details.append(f"SSIM耗时: {ssim_time*1000:.2f}ms")
            
            # if ssim_score < 0.97:  # SSIM检测到差异
            #     is_different = True
            #     reason = "底池区域发生变化（SSIM检测）"
            #     logger.debug(f"SSIM检测到底池区域变化，相似度: {ssim_score:.4f}")
            # else:
            #     logger.debug(f"底池区域无变化，二值化相似度: {binary_similarity:.4f}, SSIM相似度: {ssim_score:.4f}")
        
        total_end_time = time.time()
        total_time = total_end_time - total_start_time
        timing_details.append(f"总耗时: {total_time*1000:.2f}ms")
        
        # 添加时间统计到详情
        details.extend(timing_details)
        
        # logger.debug(f"底池区域比较总耗时: {total_time*1000:.2f}ms, 差异: {is_different}")
        
        return ComparisonResult(
            is_different=is_different,
            reason=reason,
            region_type=RegionType.POT,
            details=details  # 总是返回详情，包括时间统计
        )

    def _compare_binary(self, image1: np.ndarray, image2: np.ndarray, threshold: float = 0.97) -> Tuple[bool, np.floating]:
        """二值化对比"""
        start_time = time.time()
        _, img1_binary = cv2.threshold(image1, 127, 255, cv2.THRESH_BINARY)
        _, img2_binary = cv2.threshold(image2, 127, 255, cv2.THRESH_BINARY)
        similarity = np.mean(img1_binary == img2_binary)
        end_time = time.time()
        # print(f"二值化对比耗时: {(end_time - start_time) * 1000:.2f}ms")
        return similarity >= threshold, similarity
    
    def _compare_ssim(self, image1: np.ndarray, image2: np.ndarray) -> float:
        """使用结构相似性指数(SSIM)比较两个图像"""
        return ssim(image1, image2)

    def pot_ocr_compare(self, image1: np.ndarray, image2: np.ndarray) -> Optional[ComparisonResult]:
        """
        使用OCR比较两张图片的底池大小

        Args:
            image1: 第一张图片（旧图）
            image2: 第二张图片（新图）

        Returns:
            Optional[ComparisonResult]: 如果OCR能识别出有效的pot数值且新图pot大于旧图pot，返回比较结果；否则返回None
        """
        import tempfile
        import os
        from PIL import Image

        try:
            # 获取OCR实例
            global_var_manager = get_global_var_manager()
            ocr = global_var_manager.get_cn_ocr_doc_136()

            if ocr is None:
                logger.debug("OCR实例未初始化，无法进行OCR比较")
                return None

            # 保存numpy数组为临时文件，以便get_pot_size使用
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp1:
                tmp_path1 = tmp1.name
                Image.fromarray(image1).save(tmp1)

            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp2:
                tmp_path2 = tmp2.name
                Image.fromarray(image2).save(tmp2)

            try:
                # 使用OCR识别底池大小
                pot1 = get_pot_size(ocr, tmp_path1)
                pot2 = get_pot_size(ocr, tmp_path2)

                # 检查是否都是有效数值
                if pot1 is None or pot2 is None:
                    logger.debug(f"OCR无法识别有效的pot数值: pot1={pot1}, pot2={pot2}")
                    return None

                # 确保是数值类型
                try:
                    pot1_val = float(pot1)
                    pot2_val = float(pot2)
                except (ValueError, TypeError):
                    logger.debug(f"Pot值转换失败: pot1={pot1}, pot2={pot2}")
                    return None

                # 比较pot值 - 只在新图pot大于旧图pot时认为有变化
                if pot2_val > pot1_val:
                    logger.debug(f"OCR检测到底池变化: {pot1_val} -> {pot2_val}")
                    return ComparisonResult(
                        is_different=True,
                        reason=f"底池OCR变化: {pot1_val} -> {pot2_val}",
                        region_type=RegionType.POT,
                        details=[f"旧图pot: {pot1_val}", f"新图pot: {pot2_val}"]
                    )
                else:
                    logger.debug(f"OCR检测到底池无有效变化: {pot1_val} -> {pot2_val}")
                    return None

            finally:
                # 清理临时文件
                if os.path.exists(tmp_path1):
                    os.unlink(tmp_path1)
                if os.path.exists(tmp_path2):
                    os.unlink(tmp_path2)

        except Exception as e:
            logger.error(f"OCR比较pot时出错: {e}")
            return None
    