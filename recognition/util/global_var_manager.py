from cnocr import CnOcr

from recognition.db.redis import ThreadSafeRedisManager
from recognition.util.logger import setup_logger


logger = setup_logger(__name__)


class GlobalVarManager:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(GlobalVarManager, cls).__new__(cls)
            cls._instance._global_dict = {}
        return cls._instance

    def set_value(self, key, value):
        """ 定义一个全局变量 """
        self._global_dict[key] = value

    def get_value(self, key, defValue=None):
        """ 获得一个全局变量,不存在则返回默认值 """
        try:
            return self._global_dict[key]
        except KeyError:
            print(f'KeyError---->{key}')
            return defValue

    def set_model(self, model):
        self.set_value('model', model)

    def get_model(self):
        return self.get_value('model')

    def set_tokenizer(self, tokenizer):
        self.set_value('tokenizer', tokenizer)

    def get_tokenizer(self):
        return self.get_value('tokenizer')

    def set_db(self, db):
        self.set_value('db', db)

    def get_db(self):
        return self.get_value('db')

    def set_redis(self, redis: ThreadSafeRedisManager):
        self.set_value('redis', redis)

    def get_redis(self) -> ThreadSafeRedisManager:
        return self.get_value('redis')

    def set_cn_ocr(self, cn_ocr: CnOcr):
        self.set_value('cn_ocr', cn_ocr)

    def set_cn_ocr_doc_136(self, cn_ocr_doc_136: CnOcr):
        self.set_value('cn_ocr_doc_136', cn_ocr_doc_136)

    def get_cn_ocr_en(self) -> CnOcr:
        return self.get_value('set_cn_ocr_en')

    def get_cn_ocr_lite_fc(self) -> CnOcr:
        return self.get_value('cn_ocr_lite_fc')

    def set_cn_ocr_en(self, cn_ocr_en: CnOcr):
        self.set_value('cn_ocr_en', cn_ocr_en)

    def get_cn_ocr(self) -> CnOcr:
        return self.get_value('cn_ocr')

    def get_cn_ocr_doc_136(self) -> CnOcr:
        return self.get_value('cn_ocr_doc_136')

    def set_cn_ocr_lite_fc(self, cn_ocr_lite_fc: CnOcr):
        self.set_value('cn_ocr_lite_fc', cn_ocr_lite_fc)

    def set_cn_ocr_doc_246(self, cn_ocr_doc_246: CnOcr):
        self.set_value('cn_ocr_doc_246', cn_ocr_doc_246)
    
    def get_cn_ocr_doc_246(self) -> CnOcr:
        return self.get_value('cn_ocr_doc_246')

    def set_all(self, keys, values):
        if keys and values:
            if len(keys) != len(values):
                print("Warning: keys and values length mismatch")
            for key, value in zip(keys, values):
                self.set_value(key, value)

    def set_vmos_mapping(self, mapping):
        self.set_value("vmos_mapping", mapping or {})

    def get_vmos_mapping(self):
        return self.get_value("vmos_mapping", {})

    def get_vmos_pad_code(self, pad_name: str, default=None):
        if not pad_name:
            return default
        return self.get_vmos_mapping().get(pad_name, default)


# 在模块级别创建单例实例
global_var_manager_instance = GlobalVarManager()
print("在模块级别创建单例实例 global_var_manager_instance+++>")


def get_global_var_manager():
    # print("get_global_var_manager+++>")
    return global_var_manager_instance


def initialize_global_var_manager():
    """Initialize the global variable manager with necessary components."""
    from recognition.context.context import context
    from dataclasses import asdict

    # 初始化 Redis 连接（使用线程安全版本）
    redis_info = asdict(context.redis_config)
    redis_instance = ThreadSafeRedisManager(redis_info=redis_info)

    ## 初始化ocr实例
    cn_ocr =  CnOcr(model_name='densenet-lite-fc')
    cn_ocr_en = CnOcr(det_model_name='en_PP-OCRv3_det', rec_model_name='en_PP-OCRv3', )
    cn_ocr_doc_136 = CnOcr(rec_model_name='doc-densenet_lite_136-gru', cand_alphabet='0123456789.B 全押', det_more_configs={'rotated_bbox': False})
    cn_ocr_lite_fc = CnOcr(model_name='densenet-lite-fc', cand_alphabet='0123456789.B 全押')
    cn_ocr_doc_246 = CnOcr(rec_model_name='doc-densenet_lite_246-gru_base', cand_alphabet='0123456789.B 全押', det_more_configs={'rotated_bbox': False})

    # Create a global variable manager instance
    global_var_manager = get_global_var_manager()
    global_var_manager.set_redis(redis_instance)
    global_var_manager.set_cn_ocr(cn_ocr)  ## 中英文
    global_var_manager.set_cn_ocr_en(cn_ocr_en)  ## 中英文
    global_var_manager.set_cn_ocr_doc_136(cn_ocr_doc_136)  ## 玩家筹码专用
    global_var_manager.set_cn_ocr_lite_fc(cn_ocr_lite_fc)  ## 玩家筹码专用
    global_var_manager.set_cn_ocr_doc_246(cn_ocr_doc_246)  ## 玩家筹码专用

    return global_var_manager
