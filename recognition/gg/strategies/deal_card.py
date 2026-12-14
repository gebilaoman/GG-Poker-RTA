import time
from typing import Optional, List

import cv2
import numpy as np
from cnocr import CnOcr

from recognition.gg.models import ComparisonResult, RegionType, RegionConfig
from recognition.gg.strategies.base import RegionStrategy
from recognition.gg.holem.community_cards_util import is_deal_card_button_shown_by_image
from recognition.util.logger import setup_logger

logger = setup_logger(__name__)


class DealCardRegionStrategy(RegionStrategy):
    """发牌按钮检测策略

    检测分两步：
    1. 检测指定点位是否有显著像素变化（说明可能出现了发牌按钮）
    2. 使用 OCR 检测是否出现了 '发牌' 文字（确认按钮存在）
    """

    def __init__(self):
        super().__init__(RegionType.DEAL_CARD)
        self._ocr = CnOcr(model_name='densenet-lite-fc')

    def compare(self, image1: np.ndarray, image2: np.ndarray, region_configs: List[RegionConfig], trace_id: str) -> Optional[ComparisonResult]:
        if not region_configs:
            return None

        for region_config in region_configs:
            cropped1 = self.crop_region(image1, region_config)
            cropped2 = self.crop_region(image2, region_config)

            result = self._compare_cropped(cropped1, cropped2, region_config)
            if result.is_different:
                # 第二步：使用 OCR 确认发牌按钮
                is_deal = is_deal_card_button_shown_by_image(self._ocr, image2.copy())
                if is_deal:
                    logger.info(f"[{trace_id}] 发牌检测确认: OCR检测到 '发牌' 按钮")
                    result.details.append("OCR检测到 '发牌' 按钮，确认发牌状态")
                    return result
                else:
                    logger.debug(f"[{trace_id}] 发牌 OCR 验证失败: 未检测到 '发牌' 文字")
                    return None

        return None

    def _compare_cropped(self, cropped1: np.ndarray, cropped2: np.ndarray, region_config: RegionConfig) -> ComparisonResult:
        total_start_time = time.time()
        details = []

        if cropped1.shape != cropped2.shape:
            return ComparisonResult(
                is_different=False,
                reason=f"发牌区域({region_config.name})尺寸不匹配",
                region_type=RegionType.DEAL_CARD,
                details=details
            )

        # 计算像素差异比例
        diff = cv2.absdiff(cropped1, cropped2)
        gray_diff = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)
        _, thresh = cv2.threshold(gray_diff, 30, 255, cv2.THRESH_BINARY)
        diff_ratio = np.sum(thresh > 0) / thresh.size

        total_end_time = time.time()
        total_time = total_end_time - total_start_time
        details.append(f"总耗时: {total_time*1000:.2f}ms")
        details.append(f"像素差异比例: {diff_ratio:.4f}")

        is_different = diff_ratio > 0.15

        reason = f"发牌区域({region_config.name})"
        if is_different:
            reason += f"检测到显著变化 (差异比例: {diff_ratio:.4f})"
        else:
            reason += f"未检测到显著变化 (差异比例: {diff_ratio:.4f})"

        return ComparisonResult(
            is_different=is_different,
            reason=reason,
            region_type=RegionType.DEAL_CARD,
            details=details
        )
