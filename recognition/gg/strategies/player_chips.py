from recognition.gg.strategies.base import RegionStrategy
from recognition.gg.models import ComparisonResult, RegionType, RegionConfig
import numpy as np
import cv2
from skimage.metrics import structural_similarity as ssim
import time
from typing import Tuple, List, Optional, Dict

from recognition.util.logger import setup_logger
from recognition.gg.strategies.hands import HandsRegionStrategy
from recognition.gg.strategies.cards import CardsRegionStrategy
from recognition.gg.strategies.insurance import InsuranceRegionStrategy
from recognition.gg.config_loader import ConfigLoader
from recognition.gg.util.gg_util import detect_border_obstruction
from recognition.gg.validation_cache_manager import ValidationCacheManager
from recognition.util.global_var_manager import get_global_var_manager
from recognition.gg.holem.community_cards_util import get_active_player_stacks, get_pot_size, get_active_player_bets

logger = setup_logger(__name__)  # 使用新的日志配置

class PlayerChipsRegionStrategy(RegionStrategy):
    def __init__(self):
        super().__init__(RegionType.PLAYER_CHIPS)
        self.hands_strategy = HandsRegionStrategy()
        # 定义筹码区域的预期颜色特征配置
        self.max_edge_ratio = 0.22  # 边缘像素的最大比例
        self.h_std_threshold = 20.0  # 色相标准差阈值
        self.max_score_threshold = 30  # 最大分数阈值
        self.avg_score_threshold = 20  # 平均分数阈值
        self.cards_strategy = CardsRegionStrategy()
        self.insurance_strategy = InsuranceRegionStrategy()

    def compare(self, image1: np.ndarray, image2: np.ndarray, region_configs: List[RegionConfig], trace_id: str) -> Optional[ComparisonResult]:
        """
        比较玩家筹码区域
        
        Args:
            image1: 第一张图片
            image2: 第二张图片
            region_configs: 区域配置列表
            
        Returns:
            Optional[ComparisonResult]: 比较结果，如果没有差异则返回None
        """
        if not region_configs:
            return None
        
        # 先检查第二张图片中的筹码区域是否有效（无遮挡）
        chips_edge_valid = self.double_check_chips_edge(image2, trace_id)
        
        # 检查是否是保险牌
        is_insurance_active = self.insurance_strategy.is_insurance(image2, trace_id)
        
        if not chips_edge_valid and not is_insurance_active:
            logger.debug("筹码区域被遮挡或无效，且不是保险，不再比较")
            return None
        
        if not chips_edge_valid and is_insurance_active:
            logger.debug("筹码区域被遮挡或无效，但检测到保险，继续比较")
        
        cards_animation_ratio = self.cards_strategy.is_community_cards_animation(image2)
        for card_name, is_card_animation in cards_animation_ratio.items():
            if is_card_animation:
                logger.debug(f"底池区域比较结果: 公共牌{card_name}动画中，不再比较")
                return None
            
        # 遍历有效的玩家筹码区域
        for region_config in region_configs:
            result = self._compare_region(image1, image2, region_config)
            if result.is_different:
                # 检查新牌中，Hero手牌是否正常
                hero_hands_result = self.hands_strategy.double_check_hero_hands(image2)
                if hero_hands_result:
                    logger.debug(f"玩家筹码区域比较结果: 有差异 {result}")
                    return result
                
        return None
    
    def double_check_chips_edge(self, image: np.ndarray, trace_id: str = None) -> bool:
        """
        检查筹码区域边缘是否有效
        注意：缓存逻辑已移至image_comparator中统一管理
        """
        # 缓存中没有结果，执行检查
        config_loader = ConfigLoader.get_instance()
        comparison_config = config_loader.load_config()
        
        # 获取筹码区域的配置
        player_chips_configs = comparison_config.regions.get(RegionType.PLAYER_CHIPS, [])
        if not player_chips_configs:
            logger.warning("未找到player_chips区域配置")
            return False
        
        global_var_manager = get_global_var_manager()
        ocr = global_var_manager.get_cn_ocr_doc_246()
        
        # 检查每个区域
        for region_config in player_chips_configs:
            cropped = self.crop_region(image, region_config)
            # print(f"筹码区域 {region_config.name}")
            edge_valid = detect_border_obstruction(
                cropped, 
                self.max_score_threshold, 
                self.avg_score_threshold, 
                cover_color="red", 
                cover_threshold=0.05,
                ocr=ocr
            )
            if not edge_valid:
                logger.debug(f"筹码区域 {region_config.name} 被遮挡或无效，不再比较")
                return False
        
        # 所有区域都有效
        return True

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
        # 保存预览图片
        # self._preview_images(cropped1, cropped2, f"{region_config.name}")

        total_start_time = time.time()
        details = []
        timing_details = []
        is_different = False
        reason = "玩家筹码区域无变化"
        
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
            reason = f"玩家筹码区域({region_config.name})发生变化（二值化检测）"
            logger.debug(f"二值化检测到玩家筹码区域({region_config.name})变化，相似度: {binary_similarity:.4f}")
        
        total_end_time = time.time()
        total_time = total_end_time - total_start_time
        timing_details.append(f"总耗时: {total_time*1000:.2f}ms")
        
        # 添加时间统计到详情
        details.extend(timing_details)
        
        # logger.debug(f"玩家筹码区域({region_config.name})比较总耗时: {total_time*1000:.2f}ms, 差异: {is_different}")
        
        return ComparisonResult(
            is_different=is_different,
            reason=reason,
            region_type=RegionType.PLAYER_CHIPS,
            details=details
        )

    def _compare_binary(self, image1: np.ndarray, image2: np.ndarray, threshold: float = 0.95) -> Tuple[bool, np.floating]:
        """二值化对比"""
        _, img1_binary = cv2.threshold(image1, 127, 255, cv2.THRESH_BINARY)
        _, img2_binary = cv2.threshold(image2, 127, 255, cv2.THRESH_BINARY)
        similarity = np.mean(img1_binary == img2_binary)
        return similarity >= threshold, similarity

    def detect_chips_ocr(self, image1: np.ndarray, image2: np.ndarray, trace_id: str = None) -> bool:
        """
        使用OCR检测筹码区域是否有异常

        通过对比两张图片的底池和后手筹码来判断：
        1. 如果底池没有变化，但后手筹码有变化，则认为是异常情况（可能被遮挡）
        2. 如果底池有变化，则正常
        3. 如果底池没有变化，后手筹码也没有变化，则正常

        Args:
            image1: 第一张图片（旧图）
            image2: 第二张图片（新图）
            trace_id: 追踪ID

        Returns:
            bool: True表示有异常（底池没变但筹码变了），False表示正常
        """
        import tempfile
        import os
        from PIL import Image

        try:
            # 获取OCR实例
            global_var_manager = get_global_var_manager()
            ocr = global_var_manager.get_cn_ocr_doc_246()

            if ocr is None:
                logger.debug("OCR实例未初始化，无法进行OCR筹码检测")
                return False

            # 保存numpy数组为临时文件
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp1:
                tmp_path1 = tmp1.name
                Image.fromarray(cv2.cvtColor(image1, cv2.COLOR_BGR2RGB)).save(tmp1)

            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp2:
                tmp_path2 = tmp2.name
                Image.fromarray(cv2.cvtColor(image2, cv2.COLOR_BGR2RGB)).save(tmp2)

            try:
                # 1. 获取两张图的底池大小
                pot1 = get_pot_size(ocr, tmp_path1)
                pot2 = get_pot_size(ocr, tmp_path2)

                # 检查pot是否有效
                if pot1 is None or pot2 is None:
                    logger.info(f"OCR无法识别有效的pot数值: pot1={pot1}, pot2={pot2}")
                    return False

                try:
                    pot1_val = float(pot1)
                    pot2_val = float(pot2)
                except (ValueError, TypeError):
                    logger.info(f"Pot值转换失败: pot1={pot1}, pot2={pot2}")
                    return False

                # 2. 判断底池是否有变化
                pot_changed = pot2_val != pot1_val
                logger.info(f"底池检测: pot1={pot1_val}, pot2={pot2_val}, 是否有变化={pot_changed}")


                # 3. 底池没变化，检查后手筹码是否有变化
                # 获取有效玩家列表
                from recognition.gg.holem.community_cards_util import get_active_players
                from recognition.context.context import context

                base_resources_dir = context.ggconf.base_resources_dir
                suits_and_ranks_path = os.path.join(base_resources_dir, 'suits_and_ranks')

                active_players_old = get_active_players(tmp_path1, suits_and_ranks_path)
                # active_players2 = get_active_players(tmp_path2, suits_and_ranks_path)

                # 使用新图的有效玩家来比较
                active_players1 = active_players2 = get_active_players(tmp_path2, suits_and_ranks_path)

                # 获取后手筹码
                stacks1 = get_active_player_stacks(ocr, tmp_path1, active_players1)
                stacks2 = get_active_player_stacks(ocr, tmp_path2, active_players2)

                bets1 = get_active_player_bets(ocr, tmp_path2, active_players_old)
                bets2 = get_active_player_bets(ocr, tmp_path2, active_players2)

                logger.info(f"后手筹码检测: active_players1={active_players1}, active_players2={active_players2}")
                logger.info(f"后手筹码检测: stacks1={stacks1}, stacks2={stacks2}")
                logger.info(f"后手筹码检测: bets1={bets1}, bets2={bets2}")

                # 比较后手筹码是否有变化
                stacks_changed = stacks1 != stacks2

                bets1_all_none = True
                for b in bets1:
                    if b:
                        bets1_all_none = False
                        break
                
                bets2_has_gap = False
                for b in bets2:
                    if b:
                        bets2_has_gap = True
                
                bets_changed = bets2 != bets1

                has_exception = False

                if not pot_changed and stacks_changed:
                    if bets_changed and bets1_all_none and bets2_has_gap:
                        logger.info(f"异常检测: 底池没有变化({pot1_val})，但后手筹码有变化，原下注为空，但新下注不为空，正常初始化")
                    else:
                        # 使用bets2检查筹码变化是否由下注引起
                        if self.check_chips_vs_bets(stacks1, stacks2, bets2):
                            logger.info(f"异常检测: 底池没有变化({pot1_val})，但后手筹码有变化，判定为可能被遮挡")
                            has_exception = True
                        else:
                            logger.info(f"筹码变化检查: 底池没有变化({pot1_val})，但后手筹码有变化，变化与下注额一致，属于正常情况")

                return has_exception

            finally:
                # 清理临时文件
                # print(tmp_path1)
                # print(tmp_path2)
                if os.path.exists(tmp_path1):
                    os.unlink(tmp_path1)
                if os.path.exists(tmp_path2):
                    os.unlink(tmp_path2)

        except Exception as e:
            logger.error(f"OCR检测筹码时出错: {e}")
            return False

    def check_chips_vs_bets(self, stacks1: List, stacks2: List, bets: List) -> bool:
        """
        检查筹码变化是否由下注引起

        通过对比玩家后手筹码变化与下注额，判断变化是否正常：
        1. 如果 bets 中某位置有值（非None），则该位置的 stacks1 - bets 应该等于 stacks2
        2. 如果所有位置都符合预期，说明变化是由下注引起的，属于正常情况，返回 False
        3. 如果任何位置不符合预期，说明可能是异常情况，返回 True

        Args:
            stacks1: 变化前的后手筹码列表
            stacks2: 变化后的后手筹码列表
            bets: 当前轮的下注额列表（None表示无下注）

        Returns:
            bool: True表示异常（筹码变化不是由下注引起），False表示正常（下注引起的变化）
        """
        if len(stacks1) != len(stacks2) or len(stacks1) != len(bets):
            logger.warning(f"筹码与下注列表长度不一致: stacks1={len(stacks1)}, stacks2={len(stacks2)}, bets={len(bets)}")
            return True

        for i, (stack1, stack2, bet) in enumerate(zip(stacks1, stacks2, bets)):
            # bets中None视为0
            bet_value = bet if bet is not None else 0

            # 计算预期的新筹码值
            expected_stack2 = stack1 - bet_value

            # 允许浮点数比较有小误差（0.01）
            if abs(expected_stack2 - stack2) > 0.01:
                logger.info(f"位置{i}异常: stack1={stack1}, bet={bet_value}, expected={expected_stack2}, actual={stack2}")
                return True

        return False

