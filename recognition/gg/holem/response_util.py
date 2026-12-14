# 保持向后兼容性，直接导入通用的响应工具类
from recognition.common.response_util import ResponseUtil, ResponseStatus, BaseResponse

# 为了保持向后兼容，这里重新导出所有内容
__all__ = ['ResponseUtil', 'ResponseStatus', 'BaseResponse']
