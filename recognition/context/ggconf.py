import os
import os.path
from dataclasses import dataclass, field


@dataclass
class GGConfig:
    interval: int = 1
    card_interval: int = 1
    players: int = 6  # 牌局类型，默认6人桌
    player_interval: int = 1
    window_info: dict = field(default_factory=dict)
    base_resources_dir: str = None
    upload_directory: str = 'upload'  # 上传图片/切片/日志的存储目录
    prompt_dir: str = field(init=False)  # 不在 __init__ 中初始化
    resolution_ratio: str = None

    def __post_init__(self):
        if self.base_resources_dir is not None:
            self.prompt_dir = os.path.join(self.base_resources_dir, 'prompt')
        else:
            self.prompt_dir = ''  # 或者您可以设置一个默认值


