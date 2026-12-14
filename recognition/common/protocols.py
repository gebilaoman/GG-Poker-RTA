from typing import Protocol, Dict, Any, Optional

class GameProtocol(Protocol):
    """游戏类必须实现的协议接口"""
    
    # 使用属性注解而不是 @property，这样不会强制为只读
    game_id: Optional[str]
    has_i_back: bool
    ocr_result: Dict[str, Any]
    switch_table: bool
    switch_table_checked: bool
    trace_id: str
    trace_alias: str
    base_file_path: str

    def check_game_over(self) -> bool:
        """检查游戏是否结束"""
        ...
