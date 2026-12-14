from PIL import Image

from recognition import create_recognizer


def test_compare_same_frame_is_unchanged():
    recognizer = create_recognizer()
    frame = Image.new("RGB", (520, 933), (20, 60, 30))

    is_different, details = recognizer.compare(frame, frame.copy(), "1700000000000_abc123")

    assert is_different is False
    assert details == {}  # 两帧完全相同时不逐区域比较


def test_process_blank_frame_returns_result_without_raising():
    import io

    from tools.replay import replay_game_config

    recognizer = create_recognizer()
    game = recognizer.create_game(replay_game_config("1700000000000_abc123"), False)
    assert game.image_need_resend is False
    assert game.redis is None

    buffer = io.BytesIO()
    Image.new("RGB", (520, 933), (20, 60, 30)).save(buffer, format="PNG")
    result = recognizer.process(game, buffer.getvalue(), "GVvmos_001_000", "GVvmos_001", "png", "GVvmos_001")

    assert isinstance(result, dict)
