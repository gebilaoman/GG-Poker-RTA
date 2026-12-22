from app.paths import config_template_path
from infra.config import Config, load_config, parse_config


def test_load_config_copies_template(tmp_path):
    path = tmp_path / "sub" / "config.toml"
    config = load_config(path, config_template_path())
    assert path.read_text(encoding="utf-8") == config_template_path().read_text(encoding="utf-8")
    assert config.capture.window_keyword == "GVvmos"
    assert config.capture.interval_ms == 100
    assert config.app.default_mode == "SUGGEST"
    assert config.vmoscloud.api_host == "api.vmoscloud.com"
    assert config.vmoscloud.access_key == ""


def test_vmoscloud_section_same_as_old():
    config = parse_config('[vmoscloud]\naccess_key = "a"\nsecret_key = "s"\napi_host = "h"\n')
    assert (config.vmoscloud.access_key, config.vmoscloud.secret_key, config.vmoscloud.api_host) == ("a", "s", "h")


def test_invalid_mode_falls_back_to_suggest():
    config = parse_config('[app]\ndefault_mode = "FAST"\n')
    assert config.app.default_mode == "SUGGEST"


def test_unknown_keys_are_ignored():
    config = parse_config('[capture]\ninterval_ms = 200\nfoo = 1\n')
    assert config.capture.interval_ms == 200


def test_template_matches_code_defaults():
    """模板里的值和代码默认值相同。"""
    assert parse_config(config_template_path().read_text(encoding="utf-8")) == Config()


def test_existing_config_is_not_overwritten(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text('[vmoscloud]\naccess_key = "mine"\n', encoding="utf-8")
    assert load_config(path, config_template_path()).vmoscloud.access_key == "mine"
    assert "mine" in path.read_text(encoding="utf-8")


def test_switches_default_off():
    config = parse_config("")
    assert config.app.show_log is False
    assert config.capture.debug is False
    assert parse_config("[app]\nshow_log = true\n").app.show_log is True


def test_executor_click_is_off_by_default():
    assert parse_config("").executor.click_enabled is False
    cfg = parse_config("[executor]\nclick_enabled = true\nmax_task_polls = 5\n")
    assert (cfg.executor.click_enabled, cfg.executor.max_task_polls) == (True, 5)
