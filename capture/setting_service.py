"""窗口配置管理：读写 <数据目录>/settings/autoconfig.json。
"""

import json
import os
import shutil
from typing import List, Optional, Dict
import uuid
from datetime import datetime

import logging

from app import paths
from capture.models import WindowConfig, WindowInfo

logger = logging.getLogger(__name__)

class SettingService:
    """配置管理服务，负责读写autoconfig.json文件"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SettingService, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self._initialized = True
        # 打包后项目目录不能写，所以放数据目录
        self.config_path = str(paths.data_dir() / "settings" / "autoconfig.json")
        logger.info(f"[Settings] SettingService 单例初始化完成，配置文件路径: {self.config_path}")
    
    def get_all_configs(self) -> List[WindowConfig]:
        """获取全部窗口配置"""
        try:
            if not os.path.exists(self.config_path):
                logger.warning(f"[Settings] 配置文件不存在: {self.config_path}，将创建空配置")
                self._save_config({"windows": []})
                return []
                
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
                
            windows_config = []
            for window_data in config_data.get("windows", []):
                windows_config.append(WindowConfig(**window_data))
                
            logger.info(f"[Settings] 成功读取配置，共 {len(windows_config)} 个窗口配置")
            return windows_config
        except Exception as e:
            logger.error(f"[Settings] 读取配置文件出错: {str(e)}")
            return []
    
    def add_window_config(self, window_config: WindowConfig) -> bool:
        """添加窗口配置"""
        try:
            # 读取当前配置
            current_config = self._load_config()
            windows = current_config.get("windows", [])
            
            # 检查trace_id是否存在
            if not window_config.trace_id:
                window_config.trace_id = self._generate_trace_id(window_config.window_info)
            
            # 检查是否存在相同trace_id的配置
            for existing in windows:
                if existing.get("trace_id") == window_config.trace_id:
                    logger.warning(f"[Settings] 已存在相同trace_id的窗口配置: {window_config.trace_id}")
                    return False
            
            # 添加新配置
            windows.append(window_config.dict())
            current_config["windows"] = windows
            
            # 保存配置
            self._save_config(current_config)
            logger.info(f"[Settings] 成功添加窗口配置: {window_config.window_info.title}")
            return True
        except Exception as e:
            logger.error(f"[Settings] 添加窗口配置出错: {str(e)}")
            return False
    
    def update_window_config(self, trace_id: str, window_config: WindowConfig) -> bool:
        """更新窗口配置"""
        try:
            # 读取当前配置
            current_config = self._load_config()
            windows = current_config.get("windows", [])
            
            # 查找并更新指定的配置
            found = False
            for i, existing in enumerate(windows):
                if existing.get("trace_id") == trace_id:
                    # 保持原始trace_id
                    window_config.trace_id = trace_id
                    windows[i] = window_config.dict()
                    found = True
                    break
            
            if not found:
                logger.warning(f"[Settings] 未找到指定trace_id的窗口配置: {trace_id}")
                return False
            
            # 保存配置
            current_config["windows"] = windows
            self._save_config(current_config)
            logger.info(f"[Settings] 成功更新窗口配置: {trace_id}")
            return True
        except Exception as e:
            logger.error(f"[Settings] 更新窗口配置出错: {str(e)}")
            return False
    
    def delete_window_config(self, trace_id: str) -> bool:
        """删除窗口配置"""
        try:
            # 读取当前配置
            current_config = self._load_config()
            windows = current_config.get("windows", [])
            
            # 查找并删除指定的配置
            original_length = len(windows)
            windows = [w for w in windows if w.get("trace_id") != trace_id]
            
            if len(windows) == original_length:
                logger.warning(f"[Settings] 未找到指定trace_id的窗口配置: {trace_id}")
                return False
            
            # 保存配置
            current_config["windows"] = windows
            self._save_config(current_config)
            logger.info(f"[Settings] 成功删除窗口配置: {trace_id}")
            return True
        except Exception as e:
            logger.error(f"[Settings] 删除窗口配置出错: {str(e)}")
            return False
    
    def get_window_config(self, trace_id: str) -> Optional[WindowConfig]:
        """获取指定窗口配置"""
        try:
            all_configs = self.get_all_configs()
            for config in all_configs:
                if config.trace_id == trace_id:
                    return config
            return None
        except Exception as e:
            logger.error(f"[Settings] 获取窗口配置出错: {str(e)}")
            return None
    
    def _load_config(self) -> Dict:
        """加载配置文件"""
        if not os.path.exists(self.config_path):
            logger.warning(f"[Settings] 配置文件不存在: {self.config_path}，将创建空配置")
            return {"windows": []}
            
        with open(self.config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _save_config(self, config_data: Dict) -> None:
        """保存配置文件"""
        # 确保目录存在
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        
        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, indent=4, ensure_ascii=False)
        
        logger.info(f"[Settings] 配置文件已保存: {self.config_path}")
    
    def _generate_trace_id(self, window_info: WindowInfo) -> str:
        """生成trace_id"""
        # 使用窗口位置和UUID生成唯一标识
        random_part = str(uuid.uuid4())[:16].replace('-', '')
        position_part = f"{window_info.position['x']}_{window_info.position['y']}"
        return f"{random_part}_{position_part}"
    
    def get_players_config(self) -> int:
        """获取全局玩家数量配置"""
        try:
            current_config = self._load_config()
            return current_config.get("players", 6)  # 默认6人桌
        except Exception as e:
            logger.error(f"[Settings] 获取players配置出错: {str(e)}")
            return 6
    
    def set_players_config(self, players: int) -> bool:
        """设置全局玩家数量配置"""
        try:
            current_config = self._load_config()
            current_config["players"] = players
            self._save_config(current_config)
            logger.info(f"[Settings] 成功设置players配置: {players}")
            return True
        except Exception as e:
            logger.error(f"[Settings] 设置players配置出错: {str(e)}")
            return False
    
    def clear_all_configs(self) -> bool:
        """清空所有窗口配置"""
        try:
            # 获取当前的 players 配置
            current_config = self._load_config()
            players = current_config.get("players", 6)
            
            # 创建一个只保留 players 的配置
            empty_config = {"windows": [], "players": players}
            
            # 保存配置
            self._save_config(empty_config)
            logger.info(f"[Settings] 成功清空所有窗口配置，保留players配置: {players}")
            return True
        except Exception as e:
            logger.error(f"[Settings] 清空配置出错: {str(e)}")
            return False

    def backup_config(self) -> Optional[str]:
        """
        备份当前配置文件，生成带时间戳的副本
        
        Returns:
            str | None: 成功时返回备份文件路径，失败时返回None
        """
        try:
            if not os.path.exists(self.config_path):
                logger.warning(f"[Settings] 配置文件不存在，无法创建备份: {self.config_path}")
                return None

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            config_dir = os.path.dirname(self.config_path)
            os.makedirs(config_dir, exist_ok=True)
            backup_filename = f"autoconfig_bak_{timestamp}.json"
            backup_path = os.path.join(config_dir, backup_filename)

            shutil.copy2(self.config_path, backup_path)
            logger.info(f"[Settings] 已创建配置备份: {backup_path}")
            return backup_path
        except Exception as e:
            logger.error(f"[Settings] 创建配置备份出错: {str(e)}")
            return None
