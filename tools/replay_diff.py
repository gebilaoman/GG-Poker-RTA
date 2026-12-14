"""比较两次回放的输出（frames.jsonl），列出不一致的帧和字段。

用法：uv run python -m tools.replay_diff <目录A> <目录B> [--part compare|ocr|result ...]

会变的字段（时间戳、耗时、game_id 等）先归一化再比较，见 VOLATILE。
"""
import json
import os
import sys

# 每次运行都会变的字段：只比较“有没有”，不比较值
VOLATILE = {"elapsed_time", "create_time", "update_time", "timestamp", "game_id", "base_name",
            "file_name", "base_file_path", "duration", "process_time", "batch_num"}


import re

_TIME_TEXT = re.compile(r"\d+(\.\d+)?\s*ms")


def _is_volatile(k):
    k = str(k)
    return k in VOLATILE or k == "id" or k.endswith(("_timestamp", "_time")) or "hash" in k


def normalize(v, ids):
    if isinstance(v, str) and v.startswith("Traceback (most recent call last)"):
        # 文件路径因代码位置不同而不同，只比较最后一行（异常类型和信息）
        return "Traceback ... " + v.strip().splitlines()[-1].replace("recognition.", "")
    if isinstance(v, str) and "耗时" in v:
        return _TIME_TEXT.sub("<ms>", v)
    if isinstance(v, dict):
        out = {}
        for k, x in v.items():
            if _is_volatile(k):
                if k == "game_id" and x is not None:
                    out[k] = ids.setdefault(str(x), f"G{len(ids)}")  # game_id 按出现顺序编号
                elif k == "id" and x is not None:
                    out[k] = ids.setdefault(f"id:{x}", f"I{len(ids)}")  # 进程内计数的 id，按出现顺序编号
                else:
                    out[k] = "<volatile>" if x is not None else None
            else:
                out[k] = normalize(x, ids)
        return out
    if isinstance(v, list):
        return [normalize(x, ids) for x in v]
    return v


def diff_paths(a, b, path=""):
    if type(a) != type(b):
        yield path or "/", a, b
    elif isinstance(a, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                yield f"{path}/{k}", a.get(k, "<无>"), b.get(k, "<无>")
            else:
                yield from diff_paths(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list):
        if len(a) != len(b):
            yield path, a, b
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                yield from diff_paths(x, y, f"{path}[{i}]")
    elif a != b:
        yield path, a, b


def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def main():
    a_root, b_root = sys.argv[1], sys.argv[2]
    parts = sys.argv[sys.argv.index("--part") + 1:] if "--part" in sys.argv else ["compare", "compare_side_calls", "ocr", "result", "error", "side_calls"]
    total = bad = 0
    for d, _, files in sorted(os.walk(a_root)):
        if "frames.jsonl" not in files:
            continue
        case = os.path.relpath(d, a_root)
        b_file = os.path.join(b_root, case, "frames.jsonl")
        if not os.path.exists(b_file):
            print(f"[缺少] {case}")
            continue
        ra, rb = load(os.path.join(d, "frames.jsonl")), load(b_file)
        ids_a, ids_b = {}, {}
        case_bad = 0
        for x, y in zip(ra, rb):
            total += 1
            assert x["file"] == y["file"], (case, x["file"], y["file"])
            diffs = []
            for p in parts:
                va, vb = x.get(p), y.get(p)
                if p.endswith("side_calls"):
                    # 飞书通知按真实时间计时（行动超时告警），回放快慢不同，触发的帧也不同
                    va = [c for c in va or [] if not c.startswith("feishu.")]
                    vb = [c for c in vb or [] if not c.startswith("feishu.")]
                diffs += list(diff_paths(normalize(va, ids_a), normalize(vb, ids_b), p))
            if diffs:
                bad += 1
                case_bad += 1
                if case_bad <= 3:
                    print(f"[不一致] {case} {x['file']}")
                    for path, va, vb in diffs[:5]:
                        print(f"    {path}: {str(va)[:80]}  ≠  {str(vb)[:80]}")
        if len(ra) != len(rb):
            print(f"[帧数不同] {case}: {len(ra)} ≠ {len(rb)}")
        print(f"{case}: {len(ra)} 帧, 不一致 {case_bad}")
    print(f"合计 {total} 帧, 不一致 {bad}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
