from screen.discovery import filter_windows


def _raw(name, owner="VMOSCloud", bounds=None, pid=1, number=10):
    return {
        "kCGWindowName": name,
        "kCGWindowOwnerName": owner,
        "kCGWindowOwnerPID": pid,
        "kCGWindowNumber": number,
        "kCGWindowBounds": bounds or {"X": 10.0, "Y": 110.0, "Width": 540.0, "Height": 960.4},
    }


def test_filter_by_keyword_and_sort():
    raw = [
        _raw("GVvmos_013"),
        _raw("Finder", owner="Finder"),
        _raw("GVvmos_000"),
        _raw(""),
        {"kCGWindowOwnerName": "NoName"},
    ]
    windows = filter_windows(raw, "GVvmos")
    assert [w.title for w in windows] == ["GVvmos_000", "GVvmos_013"]


def test_bounds_are_converted_to_int():
    (window,) = filter_windows([_raw("GVvmos_001")], "GVvmos")
    assert (window.x, window.y, window.width, window.height) == (10, 110, 540, 960)
    assert window.owner == "VMOSCloud"
    assert window.window_id == 10


def test_missing_bounds():
    raw = [{"kCGWindowName": "GVvmos_002"}]
    (window,) = filter_windows(raw, "GVvmos")
    assert (window.x, window.y, window.width, window.height) == (0, 0, 0, 0)
