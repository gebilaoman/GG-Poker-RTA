import traceback
from recognition.util.logger import setup_logger

logger = setup_logger(__name__)

# 调试模式配置
DEBUG_MODE = True  # 这里可以根据需要设置为 True 或 False


## 构建正常的错误请求
def build_normal_error_response(e, include_debug_info=DEBUG_MODE):
    """构建统一的错误响应"""
    error_response = {
        'errorSource': 'gvserver',
        'errorType': type(e).__name__,
        'errorMessage': str(e),
        'errorDetails': {
            'args': getattr(e, 'args', None),
            'doc': getattr(e, '__doc__', None),
        }
    }
    if include_debug_info:
        error_response.update({
            'debug_info': {
                'traceback': traceback.format_exc(),
                'error_details': {
                    'args': getattr(e, 'args', None),
                    'doc': getattr(e, '__doc__', None),
                }
            }
        })

    return error_response
