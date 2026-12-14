from pathlib import Path

from app import paths


def test_init_recognition_sets_paths_and_loads_ocr_models(tmp_path):
    from recognition.runtime import init_recognition
    from recognition.context.context import context
    from recognition.util.global_var_manager import get_global_var_manager

    init_recognition(paths.recognition_resources_dir(), tmp_path / "work")
    ggconf = context.ggconf
    work_dir = ggconf.upload_directory
    init_recognition(paths.recognition_resources_dir(), tmp_path / "other")  # 只初始化一次

    assert ggconf.base_resources_dir == str(paths.recognition_resources_dir())
    assert ggconf.upload_directory == work_dir != str(tmp_path / "other")
    region = Path(ggconf.base_resources_dir) / "region" / ggconf.resolution_ratio / f"{ggconf.players}.json"
    assert region.is_file()

    manager = get_global_var_manager()
    for model in (manager.get_cn_ocr(), manager.get_cn_ocr_doc_136(), manager.get_cn_ocr_doc_246()):
        assert model is not None
    assert manager.get_value('gto_setting') == {}


def test_recognition_core_imports():
    from recognition.gg.holem import community_cards_util

    assert callable(community_cards_util.get_pot_size)
    assert not hasattr(community_cards_util, "get_active_player_names")
