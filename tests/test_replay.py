import json

from PIL import Image

from recognition import PlaceholderRecognizer
from tools import replay, replay_diff


def _make_case(directory, colors):
    directory.mkdir(parents=True)
    for i, color in enumerate(colors):
        Image.new("RGB", (52, 93), color).save(directory / f"GVvmos_001_{i:03d}.png")


def _frames(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_replay_writes_one_record_per_frame_in_file_order(tmp_path):
    shots = tmp_path / "shots"
    _make_case(shots / "hand_a", [(0, 0, 0), (0, 0, 0), (9, 9, 9)])
    _make_case(shots / "hand_b", [(1, 1, 1)])
    out = tmp_path / "out"

    assert replay.main([str(shots), str(out), "hand_a"], recognizer=PlaceholderRecognizer()) == 0

    frames = _frames(out / "hand_a" / "frames.jsonl")
    assert [f["file"] for f in frames] == ["GVvmos_001_000.png", "GVvmos_001_001.png", "GVvmos_001_002.png"]
    assert "compare" not in frames[0]  # 第一帧没有上一帧
    assert frames[1]["compare"]["is_different"] is False
    assert frames[2]["compare"]["is_different"] is True
    assert all("result" in f for f in frames)
    assert not (out / "hand_b").exists()  # 只回放指定的牌局


def test_replay_game_config_matches_capture_loop_fields():
    config = replay.replay_game_config("replay_x")
    assert config["game_type"] == "gg"
    assert config["trace_id"] == config["session_id"] == "replay_x"
    assert config["is_auto_service"] is False


def _write(path, records):
    path.mkdir(parents=True)
    (path / "frames.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in records), encoding="utf-8")


def test_diff_ignores_volatile_fields_and_reports_real_changes(tmp_path):
    a = [{"file": "1.png", "result": {"game_id": "111", "elapsed_time": 3, "pot": 10, "msg": "总耗时: 0.01ms"}}]
    same = [{"file": "1.png", "result": {"game_id": "999", "elapsed_time": 7, "pot": 10, "msg": "总耗时: 0.02ms"}}]
    changed = [{"file": "1.png", "result": {"game_id": "999", "elapsed_time": 7, "pot": 12, "msg": "总耗时: 0.02ms"}}]
    _write(tmp_path / "a" / "c", a)
    _write(tmp_path / "same" / "c", same)
    _write(tmp_path / "changed" / "c", changed)

    def run(other):
        try:
            import sys
            argv, sys.argv = sys.argv, ["replay_diff", str(tmp_path / "a"), str(tmp_path / other)]
            try:
                replay_diff.main()
            finally:
                sys.argv = argv
        except SystemExit as e:
            return e.code
        return 0

    assert run("same") == 0
    assert run("changed") == 1
