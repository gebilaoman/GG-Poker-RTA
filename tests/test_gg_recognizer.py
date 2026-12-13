from PIL import Image

from recognition import create_recognizer


def test_compare_same_frame_is_unchanged():
    recognizer = create_recognizer()
    frame = Image.new("RGB", (520, 933), (20, 60, 30))

    is_different, details = recognizer.compare(frame, frame.copy(), "1700000000000_abc123")

    assert is_different is False
    assert details == {}  # 两帧完全相同时不逐区域比较
