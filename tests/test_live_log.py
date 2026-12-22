"""实时日志的每行内容。"""

import logging

from decision_samples import BLINDS, act, six_max
from infra.live_log import click_line, decision_line, frame_summary, live_logger, setup_live_log


def test_frame_summary():
    r = six_max("MP", BLINDS + [act("UTG", "raise", 3.0, 97.0, 4.5)], game_id="1797000000001")
    line = frame_summary(r, to_call_bb=3.0)
    assert line == ("识别 #1797000000001 preflop | hero MP Qc3h 100BB | 公共牌 - | "
                    "有牌 SB BB UTG MP CO BTN | 行动 3 条 | 轮到 hero，需跟 3BB | "
                    "[preflop] SB blind 0.5 BB blind 1 UTG raise 3")
    assert frame_summary({"game_id": None}) is None


def test_decision_and_click_lines():
    assert decision_line("flop", "bet", 5.61, False, "pokerai", None, "3BET root/CHECK", 0.9) == \
        "请求 flop → pokerai 0.9s：下注到 5.61BB [3BET root/CHECK]"
    assert decision_line("turn", "check", None, False, "fallback", "CACHE_MISS", "404", 7.4) == \
        "请求 turn → 兜底 7.4s：过牌（CACHE_MISS）404"
    assert click_line("raise", "6", True, "已执行", 4.0) == "点击 加注 6BB → 成功 4.0s：已执行"
    assert click_line("", "", False, "没有 padCode，不点击", 0.0) == "不点击：没有 padCode，不点击"


def test_setup_writes_file_once(tmp_path):
    path = setup_live_log(tmp_path)
    setup_live_log(tmp_path)
    live_logger.info("识别 测试")
    for h in live_logger.handlers:
        h.flush()
    assert path.read_text(encoding="utf-8").count("识别 测试") == 1
    for h in [h for h in live_logger.handlers if getattr(h, "baseFilename", None) == str(path)]:
        live_logger.removeHandler(h)
        h.close()
