"""按真实窗口标题划分配置。
"""

from capture.models import WindowConfig, WindowInfo
from capture.window_config_filter import split_configs_by_live_window_titles


def _config(trace_id: str, title: str) -> WindowConfig:
    return WindowConfig(
        trace_id=trace_id,
        window_info=WindowInfo(
            title=title,
            box={"left": 0, "top": 0, "right": 100, "bottom": 100},
            position={"x": 0, "y": 0},
            size={"width": 100, "height": 100},
            alias=title,
        ),
        debug=False,
        is_auto_service=True,
        gv_server="localhost",
    )
def test_split_configs_by_live_window_titles_marks_missing_configs():
    valid_configs, missing_configs = split_configs_by_live_window_titles(
        [
            _config("trace-live", "GVvmos_001"),
            _config("trace-missing", "GVvmos_099"),
        ],
        actual_window_titles={"GVvmos_001", "Some Other Window"},
    )

    assert [config.trace_id for config in valid_configs] == ["trace-live"]
    assert [config.trace_id for config in missing_configs] == ["trace-missing"]
