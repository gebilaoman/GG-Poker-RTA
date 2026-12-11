from infra.config import DEFAULT_CONFIG_TEXT, load_config, parse_config


def test_load_config_writes_default_file(tmp_path):
    path = tmp_path / "sub" / "config.toml"
    config = load_config(path)
    assert path.read_text(encoding="utf-8") == DEFAULT_CONFIG_TEXT
    assert config.capture.window_keyword == "GVvmos"
    assert config.capture.interval_ms == 100
    assert config.app.default_mode == "SUGGEST"
    assert config.vmos.pad_codes == {}


def test_pad_codes_table():
    config = parse_config(
        """
[vmos.pad_codes]
"GVvmos_013" = "AC001"
"GVvmos_中文" = "AC002"
"""
    )
    assert config.vmos.pad_codes == {"GVvmos_013": "AC001", "GVvmos_中文": "AC002"}


def test_invalid_mode_falls_back_to_suggest():
    config = parse_config('[app]\ndefault_mode = "FAST"\n')
    assert config.app.default_mode == "SUGGEST"


def test_unknown_keys_are_ignored():
    config = parse_config('[capture]\ninterval_ms = 200\nfoo = 1\n')
    assert config.capture.interval_ms == 200
