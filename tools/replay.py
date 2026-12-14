"""回放截图：用识别接口按顺序处理截图目录，输出每帧结果，用来检查识别有没有变化。

用法：
    uv run python -m tools.replay <截图根目录> <输出目录> [牌局目录名...]

- 每个含图片的目录是一个牌局，按文件名顺序处理。
- 每帧和截图循环的调用方式一样：先和上一帧比较（compare），再处理这一帧（process）。
  为了得到每一帧的结果，回放时每一帧都处理，不管比较结果。
- 输出：<输出目录>/<牌局目录>/frames.jsonl，每行一帧：
  file、compare（is_different、details）、compare_side_calls（比较时触发的动作）、
  result（process 的返回值）、ocr（这一帧的原始识别结果）、side_calls（处理时触发的动作）、error。
- 回放时不执行动作：console_handler 的动作只记录名称。
- 用 tools.replay_diff 比较两次回放的输出。
"""

from __future__ import annotations

import copy
import json
import os
import sys
import time
import traceback
from pathlib import Path
from typing import Any, Iterator

from PIL import Image

IMAGE_EXTS = (".png", ".jpg", ".jpeg")
REPLAY_WINDOW_TITLE = "GVvmos_001"


def replay_game_config(trace_id: str, players: int = 6) -> dict[str, Any]:
    """回放用的 game_config，字段和截图循环创建 game 时一样。"""
    return {
        'game_type': 'gg',
        'game_name': 'GG-Poker',
        'table_name': REPLAY_WINDOW_TITLE,
        'pad_name': None,
        'pad_code': None,
        'trace_id': trace_id,
        'trace_alias': REPLAY_WINDOW_TITLE,
        'is_auto_service': False,
        'players': players,
        'session_id': trace_id,
        'create_by': REPLAY_WINDOW_TITLE,
    }


def find_cases(root: Path) -> list[tuple[str, Path, list[str]]]:
    """找出所有含图片的目录：(相对路径, 目录, 排好序的图片文件名)。"""
    cases = []
    for d, _, files in os.walk(root):
        images = sorted(f for f in files if f.lower().endswith(IMAGE_EXTS))
        if images:
            cases.append((os.path.relpath(d, root), Path(d), images))
    return sorted(cases)


def _json_default(o: Any) -> Any:
    try:
        import numpy as np
        if isinstance(o, np.generic):
            return o.item()
        if isinstance(o, np.ndarray):
            return o.tolist()
    except ImportError:
        pass
    if isinstance(o, (set, tuple)):
        return list(o)
    return str(o)


_side_calls: list[str] = []


def record_actions() -> None:
    """把 console_handler 的动作换成只记录名称，回放时不执行。识别实现没有动作入口时跳过。"""
    try:
        from recognition.gg.holem.console_handler import console_handler_instance
    except ImportError:
        return

    def recorder(name: str):
        def _record(*args: Any, **kwargs: Any) -> None:
            _side_calls.append(f"console.{name}")
        return _record

    for name in dir(console_handler_instance):
        if name.startswith(("handle_", "notify_", "release_")):
            setattr(console_handler_instance, name, recorder(name))


_raw_ocr: dict[str, Any] = {}


def record_raw_ocr() -> None:
    """记录每一帧的原始识别结果（结果整理之前）。识别实现没有这一步时跳过。"""
    try:
        import recognition.gg.holem.gg_process_util as process_util
    except ImportError:
        return
    real = process_util.ocr_decompose_full_image_serial

    def wrapper(game: Any, path: Any, file_binary: Any = None) -> Any:
        result = real(game, path, file_binary)
        _raw_ocr["value"] = copy.deepcopy(result)
        return result

    process_util.ocr_decompose_full_image_serial = wrapper


def replay_case(recognizer: Any, case: str, directory: Path, images: list[str]) -> Iterator[dict[str, Any]]:
    trace_id = "replay_" + case.replace(os.sep, "_")
    game = recognizer.create_game(replay_game_config(trace_id), False)
    last_image = None
    for name in images:
        path = directory / name
        record: dict[str, Any] = {"file": name}
        image = Image.open(path)
        if image.mode != "RGB":
            image = image.convert("RGB")
        _side_calls.clear()
        if last_image is not None:
            try:
                result = recognizer.compare(last_image, image, trace_id)
                is_different, details = result if isinstance(result, tuple) else (result, {})
                record["compare"] = {"is_different": bool(is_different), "details": details}
            except Exception as e:
                record["compare"] = {"error": repr(e)}
        last_image = image
        record["compare_side_calls"] = list(_side_calls)

        stem, ext = os.path.splitext(name)
        _raw_ocr.pop("value", None)
        _side_calls.clear()
        try:
            record["result"] = recognizer.process(
                game=game,
                file_binary=path.read_bytes(),
                file_base_name=stem,
                user_name=REPLAY_WINDOW_TITLE,
                file_ext=ext.lstrip(".").lower() or "png",
                trace_alias=REPLAY_WINDOW_TITLE,
            )
        except Exception as e:
            record["error"] = repr(e)
            record["traceback"] = traceback.format_exc()
        record["ocr"] = _raw_ocr.get("value")
        record["side_calls"] = list(_side_calls)
        yield record


def main(argv: list[str], recognizer: Any = None) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    root, out_root = Path(argv[0]), Path(argv[1])
    only = set(argv[2:])

    if recognizer is None:
        from recognition import create_recognizer
        recognizer = create_recognizer()
    record_actions()
    record_raw_ocr()

    for case, directory, images in find_cases(root):
        if only and case not in only and case.split(os.sep)[0] not in only:
            continue
        out_dir = out_root / case
        out_dir.mkdir(parents=True, exist_ok=True)
        started = time.time()
        errors = 0
        with open(out_dir / "frames.jsonl", "w", encoding="utf-8") as out:
            for record in replay_case(recognizer, case, directory, images):
                errors += "error" in record
                out.write(json.dumps(record, ensure_ascii=False, default=_json_default) + "\n")
        print(f"{case}: {len(images)} 帧, 异常 {errors}, 用时 {time.time() - started:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
