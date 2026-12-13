# gg/models/__init__.py
# 兼容导出：将 region.py 和 player.py 中的类统一从 gg.models 导出
from recognition.gg.models.region import RegionType, RegionConfig, ComparisonResult, ImageComparisonConfig
from recognition.gg.models.player import Player, AllowAction, BetHistory, RecognitionStatus
