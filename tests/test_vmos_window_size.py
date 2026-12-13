from vmos.window_size import STANDARD_WINDOW_SIZE, VMOSCLOUD_PROCESS, _resize_script


def test_resize_script_only_sets_size():
    script = _resize_script("GVvmos_001", *STANDARD_WINDOW_SIZE)
    assert f'tell process "{VMOSCLOUD_PROCESS}"' in script
    assert 'set win to window "GVvmos_001"' in script
    assert "set size of win to {520, 933}" in script
    assert "position" not in script
