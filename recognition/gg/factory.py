from typing import Optional
from recognition.gg.image_comparator import ImageComparator
from recognition.gg.config_loader import ConfigLoader
from recognition.gg.strategies import (
    CardsRegionStrategy,
    PotRegionStrategy,
    BetAreaRegionStrategy,
    PlayerChipsRegionStrategy,
    # WinRegionStrategy, 
    HandsRegionStrategy,
    # BlindRegionStrategy,
    # BadBeatRegionStrategy,
    InsuranceRegionStrategy,
    IBackRegionStrategy,
    NegociationRegionStrategy,
    BoxingRegionStrategy,
    MaskAnimationStrategy,
    GGCareRegionStrategy, 
    StraddleRegionStrategy,
    DealCardRegionStrategy
)

class ImageComparatorFactory:
    _instance: Optional[ImageComparator] = None
    
    @classmethod
    def get_instance(cls) -> ImageComparator:
        """
        获取图片比较器实例
        
        Returns:
            ImageComparator: 图片比较器实例
        """
        if cls._instance is None:
            # 加载配置
            config_loader = ConfigLoader.get_instance()
            config = config_loader.load_config()
            
            # 创建策略列表
            strategies = [
                PotRegionStrategy(),
                CardsRegionStrategy(),
                BetAreaRegionStrategy(),
                PlayerChipsRegionStrategy(),
                # WinRegionStrategy(),
                HandsRegionStrategy(),
                # BlindRegionStrategy(),
                # BadBeatRegionStrategy(),
                InsuranceRegionStrategy(),
                IBackRegionStrategy(),
                StraddleRegionStrategy(),
                NegociationRegionStrategy(),
                BoxingRegionStrategy(),
                MaskAnimationStrategy(),
                GGCareRegionStrategy(),
                DealCardRegionStrategy()
            ]
            
            # 创建比较器实例
            cls._instance = ImageComparator(config=config, strategies=strategies)
        
        return cls._instance 