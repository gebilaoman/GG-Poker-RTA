import pytest


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    """每个测试用独立的数据目录；SettingService 是单例，要重置。"""
    import capture.setting_service as setting_module

    monkeypatch.setenv("GV_VMOS_DATA_DIR", str(tmp_path))
    setting_module.SettingService._instance = None
    yield tmp_path
    setting_module.SettingService._instance = None
