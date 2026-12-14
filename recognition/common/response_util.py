from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum

from recognition.common.protocols import GameProtocol
from recognition.util.logger import setup_logger

logger = setup_logger(__name__)


class ResponseStatus(Enum):
    SUCCESS = "success"
    ERROR = "error"
    INVALID = "invalid"


@dataclass
class BaseResponse:
    status: str
    message: str
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class ResponseUtil:
    @staticmethod
    def success(data: Optional[Dict[str, Any]] = None, message: str = "操作成功") -> Dict[str, Any]:
        """
        生成成功响应
        
        Args:
            data: 响应数据
            message: 成功消息
            
        Returns:
            Dict[str, Any]: 标准化的成功响应
        """
        return {
            "status": ResponseStatus.SUCCESS.value,
            "message": message,
            "data": data or {}
        }

    @staticmethod
    def error(message: str, error: Optional[str] = None) -> Dict[str, Any]:
        """
        生成错误响应
        
        Args:
            message: 错误消息
            error: 详细错误信息
            
        Returns:
            Dict[str, Any]: 标准化的错误响应
        """
        return {
            "status": ResponseStatus.ERROR.value,
            "message": message,
            "error": error
        }

    @staticmethod
    def invalid_data(
            message: str,
            invalid_reason: str,
            game: GameProtocol,
            action_history_detail: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        生成无效数据响应
        
        Args:
            message: 错误消息
            invalid_reason: 无效原因
            game: 实现了 GameProtocol 的游戏对象
            action_history_detail: 动作历史详情
            
        Returns:
            Dict[str, Any]: 标准化的无效数据响应
        """
        is_end_game = game.check_game_over()
        game_id = game.game_id
        has_i_back = game.has_i_back
        is_preview = not game_id
        logger.warning(f"无效数据响应: {message}, {invalid_reason}")
        return {
            "status": ResponseStatus.INVALID.value,
            "message": message,
            "game_id": game.game_id,
            "result": game.ocr_result,
            'action_history_detail': action_history_detail,
            "poker_data": [],
            "hands_json": {},
            "poker_flow_data": {},
            "duplicate": True,
            "duplicate_reason": invalid_reason,
            "is_start_game": False,
            "is_end_game": is_end_game,
            "is_preview": is_preview,
            "has_i_back": has_i_back,
            "switch_table": game.switch_table,
            "switch_table_checked": game.switch_table_checked,
        }

    @staticmethod
    def game_response(
            game_id: str,
            result: Dict[str, Any],
            players: List[Dict[str, Any]],
            current_round_flag: str,
            real_round_flag: str,
            poker_flow_data: List[Dict[str, Any]],
            is_start_game: bool = False,
            is_end_game: bool = False
    ) -> Dict[str, Any]:
        """
        生成游戏相关响应
        
        Args:
            game_id: 游戏ID
            result: 原始结果数据
            players: 玩家列表
            current_round_flag: 当前回合标志
            real_round_flag: 实际回合标志
            poker_flow_data: 扑克流程数据
            is_start_game: 是否为游戏开始
            is_end_game: 是否为游戏结束
            
        Returns:
            Dict[str, Any]: 标准化的游戏响应
        """
        return {
            "status": ResponseStatus.SUCCESS.value,
            "game_id": game_id,
            "result": result,
            "players": players,
            "current_round_flag": current_round_flag,
            "real_round_flag": real_round_flag,
            "poker_flow_data": poker_flow_data,
            "duplicate": False,
            "is_start_game": is_start_game,
            "is_end_game": is_end_game
        }
