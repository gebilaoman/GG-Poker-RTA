from typing import List, Dict, Any, cast
import cv2
import numpy as np
import hashlib
from recognition.gg.models import ComparisonResult, RegionType, ImageComparisonConfig
from recognition.gg.strategies import RegionStrategy, \
    PlayerChipsRegionStrategy, InsuranceRegionStrategy, CardsRegionStrategy, MaskAnimationStrategy, GGCareRegionStrategy
from recognition.gg.validation_cache_manager import ValidationCacheManager
from recognition.util.logger import setup_logger
from recognition.gg.holem.community_cards_util import (
    get_button_position_by_image
)

logger = setup_logger(__name__)

class ImageComparator:
    def __init__(self, config: ImageComparisonConfig, strategies: List[RegionStrategy]):
        """
        初始化图片比较器
        
        Args:
            config: 图片比较配置
            strategies: 比较策略列表
        """
        self.config = config
        self.strategies = {strategy.region_type: strategy for strategy in strategies}
    
    def _get_image_hash(self, image: Any) -> str:
        """
        生成图片的哈希值，用于缓存键
        
        Args:
            image: 图片数组
            
        Returns:
            str: 图片的MD5哈希值
        """
        try:
            # 计算图片数据的MD5哈希
            image_bytes = image.tobytes()
            hash_md5 = hashlib.md5(image_bytes)
            return hash_md5.hexdigest()[:16]  # 使用前16个字符作为缓存键
        except Exception as e:
            logger.warning(f"生成图片哈希失败: {str(e)}, 使用时间戳作为回退")
            import time
            return str(int(time.time() * 1000) % 100000000)  # 回退到时间戳
    
    def compare_images(self, image1_path: str, image2_path: str, trace_id: str = None) -> List[ComparisonResult]:
        """
        比较两张图片
        
        Args:
            image1_path: 第一张图片路径
            image2_path: 第二张图片路径
            trace_id: 用于隔离不同捕获会话的ID
            
        Returns:
            List[ComparisonResult]: 比较结果列表
        """
        # 读取图片
        image1 = cv2.imread(image1_path)
        image2 = cv2.imread(image2_path)
        
        if image1 is None or image2 is None:
            raise ValueError("无法读取图片")
        
        results = []
        
        # 对每个区域类型进行比较
        for region_type, region_configs in self.config.regions.items():
            if region_type not in self.strategies:
                continue
                
            strategy = self.strategies[region_type]
            # 让策略自行决定如何处理区域配置
            result = strategy.compare(image1, image2, region_configs, trace_id)
            if result:
                results.append(result)
                # 如果发现不同，立即返回结果
                if result.is_different:
                    return results
        
        return results
    
    def is_new_image(self, image1_path: str, image2_path: str, trace_id: str = None) -> bool:
        """
        判断是否为新的图片
        
        Args:
            image1_path: 第一张图片路径
            image2_path: 第二张图片路径
            trace_id: 用于隔离不同捕获会话的ID
            
        Returns:
            bool: 是否为新的图片
        """
        results = self.compare_images(image1_path, image2_path, trace_id)
        return any(result.is_different for result in results)

    def compare_region(self, region_type: RegionType, image1: Any, image2: Any, trace_id: str) -> ComparisonResult:
        """
        比较特定区域的两张图片
        
        Args:
            region_type: 区域类型
            image1: 第一张图片
            image2: 第二张图片
            
        Returns:
            ComparisonResult: 比较结果
        """
        if region_type not in self.strategies:
            return ComparisonResult(
                is_different=False,
                reason=f"未找到区域 {region_type.value} 的比较策略",
                region_type=region_type
            )
        
        strategy = self.strategies[region_type]
        return strategy.compare(image1, image2, trace_id)

    def _pre_check_chips_edge(self, image: Any, base_image: Any, trace_id: str) -> bool:
        """
        预先检查玩家筹码区域是否有遮挡，结果将被缓存

        Args:
            image: 新图图片
            base_image: 基准图片
            trace_id: 用于隔离不同捕获会话的ID

        Returns:
            bool: 如果筹码区域没有遮挡，返回True，否则返回False
        """
        # 从策略字典中获取玩家筹码策略
        if RegionType.PLAYER_CHIPS in self.strategies:
            player_chips_strategy = cast(PlayerChipsRegionStrategy, self.strategies[RegionType.PLAYER_CHIPS])
            # 获取缓存实例
            cache = ValidationCacheManager.get_cache(trace_id)

            # 生成基于图片内容的缓存键
            image_hash = self._get_image_hash(image)
            cache_key = f"player_chips_edge_{image_hash}"

            # 检查缓存中是否已有结果
            cached_result = cache.get_validation_result(cache_key)
            if cached_result is not None:
                logger.debug(f"[{trace_id}] 使用缓存的筹码区域检查结果: {cached_result} (图片hash: {image_hash[:8]})")
                return cached_result

            # 1. 先做边缘遮挡检查
            result = player_chips_strategy.double_check_chips_edge(image, trace_id)

            if not result:
                # 边缘检查已判定为遮挡，直接返回
                cache.set_validation_result(cache_key, False)
                logger.debug(f"[{trace_id}] 预先检查筹码区域边缘，结果: {result} (图片hash: {image_hash[:8]})")
                return result

            # 2. 边缘检查通过后，做OCR异常检查（底池没变但筹码变了，视为遮挡）
            # chips_ocr_abnormal = player_chips_strategy.detect_chips_ocr(base_image, image, trace_id)
            # if chips_ocr_abnormal:
            #     logger.info(f"[{trace_id}] OCR检测到筹码异常（底池没变但筹码变了），视为遮挡")
            #     cache.set_validation_result(cache_key, False)
            #     return False

            # 将结果存入缓存
            cache.set_validation_result(cache_key, result)
            logger.debug(f"[{trace_id}] 预先检查筹码区域边缘+OCR检查，结果: {result} (图片hash: {image_hash[:8]})")
            return result
        return True

    def _pre_check_bad_beat(self, image: Any, trace_id: str) -> bool:
        """
        检查bad-beat区域是否为绿色通道主导
        
        Args:
            image: 图片
            trace_id: 用于隔离不同捕获会话的ID
            
        Returns:
            bool: 如果bad-beat区域是绿色通道主导，返回True，否则返回False
        """
        # 获取缓存实例
        cache = ValidationCacheManager.get_cache(trace_id)
        
        # 生成基于图片内容的缓存键
        image_hash = self._get_image_hash(image)
        cache_key = f"bad_beat_check_{image_hash}"
        
        # 检查缓存中是否已有结果
        cached_result = cache.get_validation_result(cache_key)
        if cached_result is not None:
            logger.debug(f"[{trace_id}] 使用缓存的bad-beat区域检查结果: {cached_result} (图片hash: {image_hash[:8]})")
            return cached_result
        
        # 使用BadBeatRegionStrategy中的is_bad_beat方法检查
        # if RegionType.BAD_BEAT in self.strategies:
        #     bad_beat_strategy = cast(BadBeatRegionStrategy, self.strategies[RegionType.BAD_BEAT])
        #     result = bad_beat_strategy.is_bad_beat(image)
            
            # 存储结果到缓存
            cache.set_validation_result(cache_key, result)
            logger.debug(f"[{trace_id}] 检查bad-beat区结果: {result} (图片hash: {image_hash[:8]})")
            
            return result
        else:
            logger.warning(f"[{trace_id}] 未找到bad-beat区域策略")
            return True  # 如果没有策略，默认返回True以避免阻塞
            
    def _pre_check_insurance(self, image: Any, trace_id: str) -> bool:
        """
        检查insurance区域是否为绿色通道主导
        
        Args:
            image: 图片
            trace_id: 用于隔离不同捕获会话的ID
            
        Returns:
            bool: 如果insurance区域是绿色通道主导，返回True，否则返回False
        """
        # 获取缓存实例
        cache = ValidationCacheManager.get_cache(trace_id)
        
        # 生成基于图片内容的缓存键
        image_hash = self._get_image_hash(image)
        cache_key = f"insurance_check_{image_hash}"
        
        # 检查缓存中是否已有结果
        cached_result = cache.get_validation_result(cache_key)
        if cached_result is not None:
            logger.debug(f"[{trace_id}] 使用缓存的insurance区域检查结果: {cached_result} (图片hash: {image_hash[:8]})")
            return cached_result

        # 使用InsuranceRegionStrategy中的is_insurance方法检查
        if RegionType.INSURANCE in self.strategies:
            insurance_strategy = cast(InsuranceRegionStrategy, self.strategies[RegionType.INSURANCE])
            result = insurance_strategy.is_insurance(image, trace_id)
            
            # 存储结果到缓存
            cache.set_validation_result(cache_key, result)
            logger.debug(f"[{trace_id}] 检查insurance区结果: {result} (图片hash: {image_hash[:8]})")
            
            return result
        else:
            logger.warning(f"[{trace_id}] 未找到insurance区域策略")
            return True  # 如果没有策略，默认返回True以避免阻塞

    def _pre_check_cards(self, image: Any, trace_id: str) -> bool:
        """
        检查卡牌区域的有效性，针对card-2-checkpoint、card-3-checkpoint、card-4-checkpoint位置
        
        Args:
            image: 图片
            trace_id: 用于隔离不同捕获会话的ID
            
        Returns:
            bool: 如果卡牌区域有效，返回True，否则返回False
        """
        # 获取缓存实例
        cache = ValidationCacheManager.get_cache(trace_id)
        
        # 生成基于图片内容的缓存键
        image_hash = self._get_image_hash(image)
        cache_key = f"cards_check_{image_hash}"
        
        # 检查缓存中是否已有结果
        cached_result = cache.get_validation_result(cache_key)
        if cached_result is not None:
            logger.debug(f"[{trace_id}] 使用缓存的卡牌区域检查结果: {cached_result} (图片hash: {image_hash[:8]})")
            return cached_result

        # 使用CardsRegionStrategy中的is_cards_valid方法检查
        if RegionType.CARDS in self.strategies:
            cards_strategy = cast(CardsRegionStrategy, self.strategies[RegionType.CARDS])
            result = cards_strategy.is_cards_valid(image, trace_id)
            
            # 存储结果到缓存
            cache.set_validation_result(cache_key, result)
            logger.debug(f"[{trace_id}] 检查卡牌区域结果: {result} (图片hash: {image_hash[:8]})")
            
            return result
        else:
            logger.warning(f"[{trace_id}] 未找到卡牌区域策略")
            return True  # 如果没有策略，默认返回True以避免阻塞

    def _pre_check_i_back(self, base_image: Any, current_image: Any, trace_id: str) -> tuple[bool, ComparisonResult]:
        """
        优先检查i_back区域的变化，这是一个关键的异常检测

        Args:
            base_image: 基准图片
            current_image: 当前图片
            trace_id: 追踪ID

        Returns:
            tuple[bool, ComparisonResult]: (是否检测到i_back变化, 比较结果)
        """
        if RegionType.I_BACK not in self.strategies:
            logger.debug(f"[{trace_id}] 未找到i_back区域策略")
            return False, None

        i_back_strategy = self.strategies[RegionType.I_BACK]
        i_back_configs = self.config.regions.get(RegionType.I_BACK, [])

        if not i_back_configs:
            logger.debug(f"[{trace_id}] 未找到i_back区域配置")
            return False, None

        try:
            result = i_back_strategy.compare(base_image, current_image, i_back_configs, trace_id)
            if result and result.is_different:
                logger.warning(f"[{trace_id}] I_BACK优先检查：检测到异常变化 - {result.reason}")
                return True, result
            else:
                logger.debug(f"[{trace_id}] I_BACK优先检查：未检测到异常变化")
                return False, None
        except Exception as e:
            logger.error(f"[{trace_id}] I_BACK优先检查时出错: {str(e)}")
            return False, None

    def _pre_check_negotiation(self, base_image: Any, current_image: Any, trace_id: str) -> tuple[bool, ComparisonResult]:
        """
        优先检查negotiation区域的变化，检测协商状态是否出现

        Args:
            base_image: 基准图片
            current_image: 当前图片
            trace_id: 追踪ID

        Returns:
            tuple[bool, ComparisonResult]: (是否检测到协商状态变化, 比较结果)
        """
        if RegionType.NEGOCIATION not in self.strategies:
            logger.debug(f"[{trace_id}] 未找到negotiation区域策略")
            return False, None
        # logger.info('优先检查negotiation区域的变化，检测协商状态是否出现')

        negotiation_strategy = self.strategies[RegionType.NEGOCIATION]
        negotiation_configs = self.config.regions.get(RegionType.NEGOCIATION, [])

        # negotiation策略可能不需要配置，因为它使用哈希匹配

        try:
            result = negotiation_strategy.compare(base_image, current_image, negotiation_configs, trace_id)
            if result and result.is_different:
                logger.warning(f"[{trace_id}] NEGOTIATION优先检查：检测到协商状态变化 - {result.reason}")
                return True, result
            else:
                logger.debug(f"[{trace_id}] NEGOTIATION优先检查：未检测到协商状态变化")
                return False, None
        except Exception as e:
            logger.error(f"[{trace_id}] NEGOTIATION优先检查时出错: {str(e)}")
            return False, None

    def _pre_check_insurance(self, base_image: Any, current_image: Any, trace_id: str) -> tuple[bool, ComparisonResult]:
        """
        优先检查insurance区域的变化，检测保险位置是否出现

        Args:
            base_image: 基准图片
            current_image: 当前图片
            trace_id: 追踪ID

        Returns:
            tuple[bool, ComparisonResult]: (是否检测到保险, 比较结果)
        """
        if RegionType.INSURANCE not in self.strategies:
            logger.debug(f"[{trace_id}] 未找到insurance区域策略")
            return False, None

        insurance_strategy = self.strategies[RegionType.INSURANCE]
        insurance_configs = self.config.regions.get(RegionType.INSURANCE, [])

        try:
            result = insurance_strategy.compare(base_image, current_image, insurance_configs, trace_id)
            if result and result.is_different:
                logger.warning(f"[{trace_id}] INSURANCE优先检查：检测到保险状态变化 - {result.reason}")
                return True, result
            else:
                logger.debug(f"[{trace_id}] INSURANCE优先检查：未检测到保险状态变化")
                return False, None
        except Exception as e:
            logger.error(f"[{trace_id}] INSURANCE优先检查时出错: {str(e)}")
            return False, None

    def _pre_check_deal_card(self, base_image: Any, current_image: Any, trace_id: str) -> tuple[bool, ComparisonResult]:
        """
        检查发牌按钮是否出现，检测到则触发点击继续游戏

        Args:
            base_image: 基准图片
            current_image: 当前图片
            trace_id: 追踪ID

        Returns:
            tuple[bool, ComparisonResult]: (是否检测到发牌变化, 比较结果)
        """
        if RegionType.DEAL_CARD not in self.strategies:
            logger.debug(f"[{trace_id}] 未找到 deal_card 区域策略")
            return False, None

        deal_card_strategy = self.strategies[RegionType.DEAL_CARD]
        deal_card_configs = self.config.regions.get(RegionType.DEAL_CARD, [])

        if not deal_card_configs:
            logger.debug(f"[{trace_id}] 未找到 deal_card 区域配置")
            return False, None

        try:
            result = deal_card_strategy.compare(base_image, current_image, deal_card_configs, trace_id)
            if result and result.is_different:
                logger.warning(f"[{trace_id}] DEAL_CARD检测：检测到发牌按钮 - {result.reason}")
                return True, result
            else:
                logger.debug(f"[{trace_id}] DEAL_CARD检测：未检测到发牌按钮")
                return False, None
        except Exception as e:
            logger.error(f"[{trace_id}] DEAL_CARD检测时出错: {str(e)}")
            return False, None

    def _pre_check_mask_animation(self, image: Any, trace_id: str) -> tuple[bool, ComparisonResult]:
        """
        调用策略检查遮罩动画，如果检测到可点击特征，则返回结果
        """
        if RegionType.MASK_ANIMATION not in self.strategies:
            return False, None
        strategy = cast(MaskAnimationStrategy, self.strategies[RegionType.MASK_ANIMATION])
        try:
            result = strategy.compare(None, image, [], trace_id)
            if result and result.is_different:
                return True, result
            return False, None
        except Exception as e:
            logger.error(f"[{trace_id}] MASK_ANIMATION检查时出错: {str(e)}")
            return False, None

    def _pre_check_gg_care(self, base_image: Any, current_image: Any, trace_id: str) -> tuple[bool, ComparisonResult]:
        """
        优先检查 gg_care 区域的变化，检测 GG Care 弹窗是否出现

        Args:
            base_image: 基准图片
            current_image: 当前图片
            trace_id: 追踪ID

        Returns:
            tuple[bool, ComparisonResult]: (是否检测到 gg_care 变化, 比较结果)
        """
        if RegionType.GG_CARE not in self.strategies:
            logger.debug(f"[{trace_id}] 未找到 gg_care 区域策略")
            return False, None

        gg_care_strategy = self.strategies[RegionType.GG_CARE]
        gg_care_configs = self.config.regions.get(RegionType.GG_CARE, [])

        if not gg_care_configs:
            logger.debug(f"[{trace_id}] 未找到 gg_care 区域配置")
            return False, None

        try:
            result = gg_care_strategy.compare(base_image, current_image, gg_care_configs, trace_id)
            if result and result.is_different:
                logger.warning(f"[{trace_id}] GG_CARE优先检查：检测到 GG Care 弹窗 - {result.reason}")
                return True, result
            else:
                logger.debug(f"[{trace_id}] GG_CARE优先检查：未检测到 GG Care 弹窗")
                return False, None
        except Exception as e:
            logger.error(f"[{trace_id}] GG_CARE优先检查时出错: {str(e)}")
            return False, None

    def _pre_check_straddle(self, base_image: Any, current_image: Any, trace_id: str) -> tuple[bool, ComparisonResult]:
        """
        优先检查 straddle 区域的变化，检测盲抓弹窗是否出现

        Args:
            base_image: 基准图片
            current_image: 当前图片
            trace_id: 追踪ID

        Returns:
            tuple[bool, ComparisonResult]: (是否检测到盲抓变化, 比较结果)
        """
        if RegionType.STRADDLE not in self.strategies:
            logger.debug(f"[{trace_id}] 未找到 straddle 区域策略")
            return False, None

        straddle_strategy = self.strategies[RegionType.STRADDLE]
        straddle_configs = self.config.regions.get(RegionType.STRADDLE, [])

        if not straddle_configs:
            logger.debug(f"[{trace_id}] 未找到 straddle 区域配置")
            return False, None

        try:
            result = straddle_strategy.compare(base_image, current_image, straddle_configs, trace_id)
            if result and result.is_different:
                logger.warning(f"[{trace_id}] STRADDLE优先检查：检测到盲抓弹窗 - {result.reason}")
                return True, result
            else:
                logger.debug(f"[{trace_id}] STRADDLE优先检查：未检测到盲抓弹窗")
                return False, None
        except Exception as e:
            logger.error(f"[{trace_id}] STRADDLE优先检查时出错: {str(e)}")
            return False, None

    def compare_images_direct(self, image1: Any, image2: Any, trace_id: str) -> List[ComparisonResult]:
        """
        直接比较两张图片对象
        
        Args:
            image1: 第一张图片对象
            image2: 第二张图片对象
            trace_id: 用于隔离不同捕获会话的ID
            
        Returns:
            List[ComparisonResult]: 比较结果列表
        """
        if image1 is None or image2 is None:
            raise ValueError("图片对象不能为空")
            
        # 1. 检查并执行遮罩动画关闭（旁路独立逻辑，不干扰业务对比）
        try:
            self._pre_check_mask_animation(image2, trace_id)
        except Exception as e:
            logger.error(f"[{trace_id}] 执行遮罩动画旁路检查失败: {str(e)}")

        # 2. 获取指定trace_id的缓存实例并确定基准图
        cache = ValidationCacheManager.get_cache(trace_id)
        last_diff_image = cache.get_validation_result("last_diff_image")
        
        base_image = image1
        if last_diff_image is not None:
            base_image = last_diff_image
            logger.debug(f"[{trace_id}] 使用最后一张差异图作为比较基准")
        else:
            # 首次比较，将第一张图片作为基准缓存下来
            cache.set_validation_result("last_diff_image", image1.copy())
            logger.debug(f"[{trace_id}] 首次比较，将第一张图片缓存为基准图")
            self._clear_precheck_cache(cache, trace_id)
        
        # 3. 优先检查 I_BACK 区域（在常规预检查之前）
        i_back_detected, i_back_result = self._pre_check_i_back(base_image, image2, trace_id)
        if i_back_detected:
            # 如果检测到I_BACK异常，立即返回结果，不需要进行其他检查
            cache.set_validation_result("last_diff_image", image2.copy())
            self._clear_precheck_cache(cache, trace_id)
            logger.warning(f"[{trace_id}] I_BACK异常检测触发，跳过常规预检查和其他区域比较")
            return [i_back_result]

        # 4. 优先检查 GG_CARE 区域（在 I_BACK 之后）
        gg_care_detected, gg_care_result = self._pre_check_gg_care(base_image, image2, trace_id)
        if gg_care_detected:
            # 如果检测到 GG Care 弹窗，立即返回结果
            cache.set_validation_result("last_diff_image", image2.copy())
            self._clear_precheck_cache(cache, trace_id)
            logger.warning(f"[{trace_id}] GG_CARE检测触发，跳过常规预检查和其他区域比较")
            return [gg_care_result]

        # 5. 优先检查 STRADDLE 区域（检测盲抓弹窗）
        straddle_detected, straddle_result = self._pre_check_straddle(base_image, image2, trace_id)
        if straddle_detected:
            # 如果检测到盲抓弹窗，立即返回结果
            cache.set_validation_result("last_diff_image", image2.copy())
            self._clear_precheck_cache(cache, trace_id)
            logger.warning(f"[{trace_id}] STRADDLE检测触发，跳过常规预检查和其他区域比较")
            return [straddle_result]

        # 优先检查INSURANCE区域（在预检查之前）
        insurance_detected, insurance_result = self._pre_check_insurance(base_image, image2, trace_id)
        if insurance_detected:
            # 如果检测到保险状态变化，立即返回结果
            cache.set_validation_result("last_diff_image", image2.copy())
            self._clear_precheck_cache(cache, trace_id)
            logger.warning(f"[{trace_id}] INSURANCE优先检查触发，跳过常规预检查和其他区域比较")
            return [insurance_result]

        # 优先检查NEGOTIATION区域（在预检查之前）
        negotiation_detected, negotiation_result = self._pre_check_negotiation(base_image, image2, trace_id)
        if negotiation_detected:
            # 如果检测到协商状态变化，立即返回结果
            cache.set_validation_result("last_diff_image", image2.copy())
            self._clear_precheck_cache(cache, trace_id)
            logger.warning(f"[{trace_id}] NEGOTIATION优先检查触发，跳过常规预检查和其他区域比较")
            return [negotiation_result]

        # 优先检查DEAL_CARD区域（发牌按钮，在常规检查之前）
        deal_card_detected, deal_card_result = self._pre_check_deal_card(base_image, image2, trace_id)
        if deal_card_detected:
            cache.set_validation_result("last_diff_image", image2.copy())
            self._clear_precheck_cache(cache, trace_id)
            logger.warning(f"[{trace_id}] DEAL_CARD检测触发，跳过常规预检查和其他区域比较")
            return [deal_card_result]

        precheck_passed, precheck_reason = self._perform_precheck(image2, base_image, trace_id)
        logger.debug(f"[{trace_id}] 预检查结果: {precheck_passed}, 原因: {precheck_reason}")
        if not precheck_passed:
            logger.debug(f"[{trace_id}] 预检查未通过: {precheck_reason}")
            return []
        
        results = []

        for region_type, strategy in self.strategies.items():
            # 跳过I_BACK、GG_CARE、NEGOCIATION、INSURANCE和STRADDLE区域，因为已经在优先检查中处理过了
            if region_type in (RegionType.I_BACK, RegionType.GG_CARE, RegionType.NEGOCIATION, RegionType.INSURANCE, RegionType.STRADDLE, RegionType.DEAL_CARD):
                continue


            region_configs = self.config.regions.get(region_type, [])
            
            if region_configs:
                try:
                    result = strategy.compare(base_image, image2, region_configs, trace_id)
                    logger.debug(f"[{trace_id}] 区域 {region_type.value}, {result} ")
                    if precheck_passed and 'insurance' in precheck_reason and region_type == RegionType.INSURANCE:
                        logger.debug(f"[{trace_id}] 保险预检查通过: {region_configs} {result}")
                    if result and result.is_different:
                        results.append(result)
                        logger.debug(f"[{trace_id}] 区域 {region_type.value} 检测到变化: {result.reason}")
                except Exception as e:
                    logger.error(f"[{trace_id}] 比较区域 {region_type.value} 时出错: {str(e)}")
        
        if results:
            cache.set_validation_result("last_diff_image", image2.copy())
            self._clear_precheck_cache(cache, trace_id)
            logger.debug(f"[{trace_id}] 检测到变化，更新基准图并清除预检查缓存")
        
        return results
    
    def _clear_precheck_cache(self, cache, trace_id: str):
        """
        清除预检查相关的缓存
        注意：由于现在使用基于图片内容的缓存键，每张图片都有唯一的缓存键，
        不再需要主动清除预检查缓存，因为不同图片会自然产生不同的缓存条目
        """
        logger.debug(f"[{trace_id}] 预检查缓存基于图片内容，无需主动清除")
        # 可选：清除过期的缓存条目来避免内存泄漏
        # 但由于ValidationCache可能有自己的管理策略，这里暂时不实现
    
    def _perform_precheck(self, image: Any, base_image: Any, trace_id: str) -> tuple[bool, str]:
        """
        执行预检查，优化后的逻辑更加宽松

        Args:
            image: 要检查的图片（新图）
            base_image: 基准图片（旧图）
            trace_id: 追踪ID

        Returns:
            tuple[bool, str]: (是否通过预检查, 未通过的原因)
        """
        chips_valid = self._pre_check_chips_edge(image, base_image, trace_id)

        # bad_beat_valid = self._pre_check_bad_beat(image, trace_id)

        cards_valid = self._pre_check_cards(image, trace_id) # 检查卡牌区域

        button_valid = get_button_position_by_image(image)

        # 检查所有位置的关键点位是否匹配
        # checkpoints_match, match_reason = check_all_position_checkpoints_match_from_object(image)
        # if not checkpoints_match:
        #     return False, f"关键点位不匹配: {match_reason}"

        # if button_valid is None:
        #     return False, "BTN找不到，跳过当前图片。"

        # print(f"chips_valid: {chips_valid}, cards_valid: {cards_valid}, button_valid: {button_valid}")

        
        # if not chips_valid and not bad_beat_valid:
        #     return False, "筹码区域和bad-beat区域都无效"
        
        if not chips_valid:
            return False, "筹码区域无效"

        if not cards_valid:
            return False, "卡牌区域无效"

        if chips_valid:
            reason_parts = []
            if chips_valid:
                reason_parts.append("筹码区域有效")
            # if bad_beat_valid:
            #     reason_parts.append("bad-beat区域有效")
            return True, " 且 ".join(reason_parts)
        
        return True, "默认通过"

    def is_new_image_direct(self, image1: Any, image2: Any, trace_id: str) -> bool:
        """
        直接判断两张图片对象是否不同
        
        Args:
            image1: 第一张图片对象
            image2: 第二张图片对象
            trace_id: 用于隔离不同捕获会话的ID
            
        Returns:
            bool: 是否为新的图片
        """
        results = self.compare_images_direct(image1, image2, trace_id)
        return any(result.is_different for result in results)
        
    def reset_last_diff_image(self, trace_id: str):
        """
        重置最后差异图缓存
        
        Args:
            trace_id: 要重置的trace_id
        """
        cache = ValidationCacheManager.get_cache(trace_id)
        last_diff_image = cache.get_validation_result("last_diff_image")
        if last_diff_image is not None:
            def get_image_hash(img):
                return hash(str(img.mean()))
            img_hash = get_image_hash(last_diff_image)
            logger.info(f"[{trace_id}] 重置最后差异图缓存，清除基准图({img_hash})")
            cache.set_validation_result("last_diff_image", None)
        else:
            logger.info(f"[{trace_id}] 重置最后差异图缓存，但当前没有缓存的基准图")