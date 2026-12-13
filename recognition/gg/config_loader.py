import json
import os
from pathlib import Path
from typing import Dict, List
from recognition.context.context import context
from recognition.gg.models import RegionType, RegionConfig, ImageComparisonConfig


class ConfigLoader:
    _instance = None
    
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    def __init__(self):
        """
        初始化配置加载器
        """
        self._config = None
    
    def load_config(self) -> ImageComparisonConfig:
        """
        加载配置文件
        
        Returns:
            ImageComparisonConfig: 图片比较配置
        """
        if self._config is not None:
            return self._config
            
        # 从context获取配置路径
        resolution_ratio = context.ggconf.resolution_ratio
        base_resources_dir = context.ggconf.base_resources_dir
        
        # 获取项目根目录
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        # 构建配置文件的绝对路径
        region_path = os.path.join(
            project_root,
            base_resources_dir,
            'region',
            resolution_ratio,
            f'{context.ggconf.players}.json'
        )
        
        if not os.path.exists(region_path):
            raise FileNotFoundError(f"配置文件不存在: {region_path}")
        
        with open(region_path, 'r', encoding='utf-8') as f:
            config_data = json.load(f)
        
        regions = {}
        for region_type in RegionType:
            if region_type.value in config_data:
                regions[region_type] = [
                    RegionConfig(name, coords)
                    for item in config_data[region_type.value]
                    for name, coords in item.items()
                ]
        
        self._config = ImageComparisonConfig(regions=regions)
        return self._config 