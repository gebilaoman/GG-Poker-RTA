class GVBaseException(Exception):
    """GV项目基础异常类，所有自定义异常均应继承自此类。"""
    pass

class CommunityCardsException(GVBaseException):
    """公共牌识别逻辑异常"""
    pass

class BusinessException(GVBaseException):
    """业务逻辑异常"""
    pass

class ParameterException(GVBaseException):
    """参数校验异常"""
    pass

class PermissionException(GVBaseException):
    """权限异常"""
    pass

class NotFoundException(GVBaseException):
    """资源未找到异常"""
    pass

class DatabaseException(GVBaseException):
    """数据库操作异常"""
    pass

class ExternalServiceException(GVBaseException):
    """外部服务调用异常"""
    pass

class ConflictException(GVBaseException):
    """资源冲突异常（如唯一性约束冲突）"""
    pass

class AuthException(GVBaseException):
    """认证相关异常"""
    pass

class RateLimitException(GVBaseException):
    """限流异常"""
    pass 

class InvalidStateException(GVBaseException):
    """状态异常"""
    pass
## 计算识别有问题
class InvalidCalculationException(GVBaseException):
    """计算识别异常"""
    pass
## 增加风控异常：协商风控，分hero协商选择和hero协商确认
class HeroNegotiationSelectionException(GVBaseException):
    """Hero协商选择风控异常"""
    pass

class HeroNegotiationConfirmationException(GVBaseException):
    """Hero协商确认风控异常"""
    pass

## 增加风控异常：保险风控：位置1
class InsuranceRiskException(GVBaseException):
    """保险风控异常"""
    pass
## 增加风控异常：保险风控：位置2
class InsuranceRiskException2(GVBaseException):
    """保险风控异常"""
    pass
## 添加单位异常
class UnitException(GVBaseException):
    """单位异常"""
    pass
## 添加卡牌位置无效异常
class InvalidCardPositionException(GVBaseException):
    """卡牌位置无效异常"""
    pass

class DealerButtonException(GVBaseException):
    """庄家(Button)识别异常"""
    pass

## 添加等待更换牌桌异常
class WaitingChangeTableException(GVBaseException):
    """等待更换牌桌异常"""
    pass
