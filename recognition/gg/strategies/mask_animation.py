import os
import hashlib
import cv2
import numpy as np
import time
from typing import List, Optional, Dict
from datetime import datetime
from PIL import Image

from recognition.gg.models import ComparisonResult, RegionType, RegionConfig
from recognition.gg.strategies.base import RegionStrategy
from recognition.util.logger import setup_logger
from recognition.config import SCREENSHOTS_DIR

logger = setup_logger(__name__)

class MaskAnimationStrategy(RegionStrategy):
    _seen_unknown_hashes = set()
    _last_click_times: Dict[str, float] = {}  # trace_id -> timestamp
    
    # 存放收集阶段发现的非有效、需要过滤的hash，避免重复识别和保存这些图片
    INVALID_HASHES = {
        "2ef44f84", "6ad5722a", "009b267e", "66bc4c1c", 
        "176c56ec", "9920d47b", "f4c412ca", "fbaf48ec",
        "fbaf48ec","88f47a7d","83612329","2d5a3c55"
        ##############################################
        "61fc941a","61fc941a","dd3c56ea","ea3f9556","7dcb1f00",
        "1eb29d02"
    }
    
    # 存放真正的、需要进行点击操作的遮罩动画hash
    VALID_CLICK_HASHES = {
        "0a8dc0a3",  # 烟雾
        "74c6c07b",  # 烟雾
        "0c9b2c29",  # 烟雾
        "e17615fb",  # 烟雾
        "75ce0147",  # 烟雾
        "0c72633b",  # 烟雾
        "0a9997e6",  # 烟雾
        "0a8b5326",  # 烟雾
        "0d733d1f",  # 烟雾
        "0d1d1003",  # 烟雾
        "0daf85d7",  # 烟雾
        "0dfc98fc",  # 烟雾
        "0e7b740b",  # 烟雾
        "0e74c9a3",  # 烟雾
        "0f395f44",  # 烟雾
        "90c5e674",  # 烟雾
        "74c6c07b",  # 烟雾
        "5989bddd",  # 烟雾
        "9466b315",  # 烟雾
        "a33d796a",  # 烟雾
        "b0d10900",  # 烟雾
        "000fa1f3",  # 烟雾
        "1a4d0e46",  # 烟雾
        "1a325ac6",  # 烟雾
        "1a790a34",  # 烟雾
        "1a103365",  # 烟雾
        "1d3a11d2",  # 烟雾
        "1db3abe9",  # 烟雾
        "1e8140b6",  # 烟雾
        "3e8907c4",  # 烟雾
        "3e85498d",  # 烟雾
        "03ef8797",  # 烟雾
        "3ef64596",  # 烟雾
        "33c370c0",  # 烟雾
        "36bafbf8",  # 烟雾
        "38d86b0b",  # 烟雾
        "39bc8221",  # 烟雾
        "40b91b09",  # 烟雾
        "40f729d2",  # 烟雾
        "40f46238",  # 烟雾
        "44daf48b",  # 烟雾
        "50ecb25e",  # 烟雾
        "53c2a572",  # 烟雾
        "67bab4b6",  # 烟雾
        "67f60d26",  # 烟雾
        "068c8385",  # 烟雾
        "69b43935",  # 烟雾
        "75ec0a89",  # 烟雾
        "75ef1169",  # 烟雾
        "76a0e0af",  # 烟雾
        "81c04b05",  # 烟雾
        "82fc4fd5",  # 烟雾
        "85d227cc",  # 烟雾
        "89ba0cfa",  # 烟雾
        "89cffc0e",  # 烟雾
        "90c5e674",  # 烟雾
        "94a846e6",  # 烟雾
        "95d3e1c0",  # 烟雾
        "98aa6a9b",  # 烟雾
        "99bc2618",  # 烟雾
        "106ae535",  # 烟雾
        "144c6085",  # 烟雾
        "148a0e13",  # 烟雾
        "172ff82e",  # 烟雾
        "197dea4b",  # 烟雾
        "273a64d3",  # 烟雾
        "313bc65c",  # 烟雾
        "426fe228",  # 烟雾
        "0646da32",  # 烟雾
        "838e2dfe",  # 烟雾
        "2025ce82",  # 烟雾
        "4422dcf3",  # 烟雾
        "9466b315",  # 烟雾
        "d4abd764",  # 烟雾
        "a2496bf7",  # 烟雾
        "b2435cdf",  # 烟雾
        "2d1d6c04",  # 烟雾
        "3a482e57",  # 烟雾
        "4a7f6d4a",  # 烟雾
        "04dc592b",  # 烟雾
        "6c3e4daf",  # 烟雾
        "6d2ede21",  # 烟雾
        "d836f015",  # 烟雾 一点点
        "7acf136f",  # 烟雾 一点点
        "7bc5c19c",  # 烟雾 空
        "9b7f1235",  # 烟雾
        "8ac0ba58",  # 烟雾
        "9ea203d5",  # 烟雾
        "25e1d4cf",  # 烟雾

        "c8a49b06",  # 拳头一点点 重点
        "042f45df",  # 拳头
        "8600189f",  # 拳头
        "d41a0696",  # 拳头
        "e927a1a9",  # 拳头
        "b9cfbe57",  # 拳头
        "fc8a3228",  # 拳头
        "66d19659",  # 拳头

        "7531a185",  # 鸡蛋

        "049688bf",  # 水滴/鸡蛋 重点
        "02f9b885",  # Vmos X

        # "d9d210da",## test
        # "64cf3b1d",## test
        # "480d5a4a",## test
        # "9b888da7",## test
    }

    def __init__(self):
        super().__init__(RegionType.MASK_ANIMATION)

    def _perform_click(self, trace_id: str, crop_hash: str, image_path: Optional[str] = None):
        """通过接口触发关闭遮罩动作，带冷却时间"""
        now = time.time()
        last_click = self.__class__._last_click_times.get(trace_id, 0)
        if now - last_click < 1.0:  # 1秒冷却
            return
            
        self.__class__._last_click_times[trace_id] = now
        
        try:
            # 延迟导入以避免循环依赖
            from recognition.gg.holem.console_handler import console_handler_instance
            
            logger.info(f"[{trace_id}] 遮罩策略发现特征(hash:{crop_hash})，准备通过接口触发。")
            
            # 1. 发送飞书通知 (通过接口异步发送，无需 token)
            data = {"遮罩 Hash": crop_hash}
            if image_path:
                data["图片路径"] = image_path
                
            console_handler_instance.notify_feishu(
                trace_id=trace_id, 
                title="🎬 遮罩动画自动关闭触发", 
                data=data
            )

            # 2. 通过 ConsoleHandler 异步调用接口触发 Action (无需传入 token)
            console_handler_instance.handle_mask_animation_close(trace_id, crop_hash, 'demo_token')
            
        except Exception as e:
            logger.error(f"[{trace_id}] 遮罩策略触发接口失败: {str(e)}")

    def _save_mask_image(self, trace_id: str, crop_hash: str, image: np.ndarray, matched: bool = False) -> str:
        """保存遮罩图片，matched=True 时添加后缀"""
        try:
            # 按日期创建目录结构
            now = datetime.now()
            date_str = now.strftime("%Y_%m_%d")
            detection_dir = os.path.join(SCREENSHOTS_DIR, date_str, "mask_animation_detection")
            os.makedirs(detection_dir, exist_ok=True)
            
            suffix = "_matched" if matched else ""
            filename = f"{crop_hash}{suffix}.png"
            filepath = os.path.join(detection_dir, filename)
            
            cv2.imwrite(filepath, image)
            msg_type = "已匹配" if matched else "未知"
            logger.info(f"[{trace_id}] 记录{msg_type}的遮罩特征(hash:{crop_hash})，保存路径: {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"[{trace_id}] 保存遮罩图片失败: {str(e)}")
            return ""

    def compare(self, image1: np.ndarray, image2: np.ndarray, region_configs: List[RegionConfig], trace_id: str) -> Optional[ComparisonResult]:
        """
        检查遮罩动画哈希，分三类：
        1. 已知无效哈希：直接过滤并忽略
        2. 已知有效动画哈希：保存图片（带后缀）、执行点击并返回比较结果
        3. 未知哈希：收集图片，不点击，不返回触发状态
        """
        try:
            x, y, w, h = 443, 112, 21, 25
            
            if image2 is None or image2.shape[0] < y+h or image2.shape[1] < x+w:
                return None
                
            # 获取统一的 hash
            cropped_bgr = image2[y:y+h, x:x+w]
            cropped_rgb = cv2.cvtColor(cropped_bgr, cv2.COLOR_BGR2RGB)
            cropped_pil = Image.fromarray(cropped_rgb)
            
            gray = cropped_pil.convert('L')
            binary = gray.point(lambda p: 255 if p > 128 else 0)
            crop_hash = hashlib.md5(binary.tobytes()).hexdigest()[:8]
            
            # 1. 如果是已知无效哈希，直接过滤
            if crop_hash in self.INVALID_HASHES:
                return None

            # 2. 如果是已知有效的动画哈希，执行点击行为
            if crop_hash in self.VALID_CLICK_HASHES:
                # 保存匹配到的图片，并获取路径
                image_path = self._save_mask_image(trace_id, crop_hash, image2, matched=True)
                
                self._perform_click(trace_id, crop_hash, image_path)
                return ComparisonResult(
                    is_different=True,
                    reason=f"检测到已知遮罩动画 (hash: {crop_hash})",
                    region_type=self.region_type,
                    details=[f"Hash: {crop_hash}", f"Path: {image_path}"],
                    should_save_image=False
                )
                
            # 3. 未知哈希：收集阶段，记录图片，但不点击也不返回触发状态
            if crop_hash not in self.__class__._seen_unknown_hashes:
                self.__class__._seen_unknown_hashes.add(crop_hash)
                # 防止集合无限增长
                if len(self.__class__._seen_unknown_hashes) > 10000:
                    self.__class__._seen_unknown_hashes.clear()
                    self.__class__._seen_unknown_hashes.add(crop_hash)
                
                self._save_mask_image(trace_id, crop_hash, image2, matched=False)
            
            # 未知哈希不返回触发状态，允许主流程继续
            return None
            
        except Exception as e:
            logger.error(f"[{trace_id}] 检查遮罩动画时出错: {str(e)}")
            return None

    def _compare_cropped(self, cropped1: np.ndarray, cropped2: np.ndarray, region_config: RegionConfig) -> ComparisonResult:
        """此策略的比较逻辑不基于裁剪区域的直接比较，因此该方法无需实现。"""
        pass
