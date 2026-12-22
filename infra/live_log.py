"""实时日志：识别结果、决策请求、点击，每条一行。

写到 logs/live/live.log（每天零点轮换），可以用 tail -f 实时查看。
同时也进入 app.log。
"""

from __future__ import annotations

import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from typing import Any, Dict, Optional

LIVE_LOGGER = "live"

ACTION_NAMES = {"fold": "弃牌", "check": "过牌", "call": "跟注", "bet": "下注", "raise": "加注"}
CLICK_NAMES = {"fold": "弃牌", "check_fold": "让牌/弃牌", "check_call": "过牌/跟注", "raise": "加注", "all_in": "全下"}

live_logger = logging.getLogger(LIVE_LOGGER)


def setup_live_log(log_dir: Path) -> Path:
    """给 live 日志加文件输出，返回文件路径。重复调用只加一次。"""
    path = log_dir / "live" / "live.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    live_logger.setLevel(logging.INFO)
    if not any(getattr(h, "baseFilename", None) == str(path) for h in live_logger.handlers):
        handler = TimedRotatingFileHandler(path, when="midnight", backupCount=14, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(message)s", datefmt="%H:%M:%S"))
        live_logger.addHandler(handler)
    return path


def _cards(cards: Any) -> str:
    return "".join(str(c) for c in (cards or []))


def frame_summary(result: Dict[str, Any], to_call_bb: Optional[float] = None) -> Optional[str]:
    """一帧识别结果的摘要。没有牌局时返回 None。"""
    game_id = result.get("game_id")
    if not game_id:
        return None
    detail = result.get("action_history_detail") or {}
    inner = result.get("result") or {}
    street = detail.get("current_round_flag") or result.get("current_round_flag") or "?"
    hero = detail.get("hero_player_position_flag") or "?"
    stacks = {p.get("position_flag"): p.get("chips") for p in inner.get("players") or []}
    with_cards = [p.get("position_flag") for p in inner.get("players") or [] if p.get("has_hands")]
    hero_stack = stacks.get(hero)
    parts = [
        f"识别 #{game_id} {street}",
        f"hero {hero} {_cards(inner.get('hero_hands')) or '-'}" + (f" {hero_stack:g}BB" if isinstance(hero_stack, (int, float)) else ""),
        f"公共牌 {_cards(inner.get('community_cards')) or '-'}",
        f"有牌 {' '.join(with_cards) or '-'}",
        f"行动 {len(detail.get('update_action_history') or [])} 条",
    ]
    if result.get("hero_my_turn"):
        parts.append("轮到 hero" + (f"，需跟 {to_call_bb:g}BB" if to_call_bb is not None else ""))
        parts.append(actions_text(detail.get("update_action_history") or []))
    return " | ".join(parts)


def actions_text(actions: Any) -> str:
    """例如：SB blind 0.5, BB blind 1, UTG raise 3；街变化时加街名。"""
    out, street = [], None
    for a in actions:
        if a.get("street") != street:
            street = a.get("street")
            out.append(f"[{street}]")
        amount = a.get("amount")
        out.append(f"{a.get('position')} {a.get('action')}" + (f" {amount:g}" if isinstance(amount, (int, float)) and amount else ""))
    return " ".join(out)


def decision_line(street: str, action: str, amount_bb: Optional[float], allin: bool, source: str,
                  fallback_reason: Optional[str], detail: str, elapsed_s: float) -> str:
    text = ACTION_NAMES.get(action, action)
    if amount_bb is not None:
        text += f"到 {amount_bb:g}BB"
    if allin:
        text += "（全下）"
    if source == "fallback":
        return f"请求 {street} → 兜底 {elapsed_s:.1f}s：{text}（{fallback_reason}）{detail}"
    return f"请求 {street} → pokerai {elapsed_s:.1f}s：{text} [{detail}]"


def click_line(kind: str, amount_text: str, ok: bool, detail: str, elapsed_s: float) -> str:
    if not kind:
        return f"不点击：{detail}"
    name = CLICK_NAMES.get(kind, kind) + (f" {amount_text}BB" if amount_text else "")
    return f"点击 {name} → {'成功' if ok else '失败'} {elapsed_s:.1f}s：{detail}"
