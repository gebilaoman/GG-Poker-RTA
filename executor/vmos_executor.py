"""用云手机 OpenAPI 点击按钮。

- 单个按钮：simulateClick。
- 加注、全下：simulateTouch，依次点金额输入框、键盘上的每一位数字、确认按钮。
- 提交后用 padTaskDetail 查询任务，状态 3 表示云手机已经执行完点击。
  这只说明点击已经执行，不说明牌局已经前进；牌局是否前进由截图循环判断。
"""

from __future__ import annotations

import logging
import random
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from executor.buttons import SCREEN_HEIGHT, SCREEN_WIDTH, action_point, keyboard_points
from executor.plan import ALL_IN, RAISE, ClickPlan
from vmos.cloud_api import VmosCloudApiClient

logger = logging.getLogger(__name__)

TASK_DONE = 3
TASK_WAITING = {1, 2, 9}
TASK_FAILED = {-1, -2, -3, -4}

PRESS_MS = 100   # 按下到抬起
GAP_MS = 500     # 两次点击之间


@dataclass(frozen=True)
class ClickResult:
    ok: bool
    detail: str
    task_ids: Tuple[int, ...] = ()
    statuses: Tuple[Optional[int], ...] = field(default=())


def _items(payload: Any) -> List[Dict[str, Any]]:
    data = payload.get("data") if isinstance(payload, dict) else None
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict):
        items = data.get("items")
        return [x for x in items if isinstance(x, dict)] if isinstance(items, list) else [data]
    return []


def _int(v: Any) -> Optional[int]:
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def submit_errors(response: Any) -> List[str]:
    """提交点击时云手机返回的错误。空列表表示提交成功。"""
    if not isinstance(response, dict):
        return [f"响应不是 JSON 对象: {response!r}"]
    if str(response.get("code")) != "200":
        return [f"code={response.get('code')} msg={response.get('msg')}"]
    errors = []
    for item in _items(response):
        parts = []
        if str(item.get("errMsg") or "").strip():
            parts.append(f"errMsg={item['errMsg']}")
        if item.get("vmStatus") not in (None, "", 1, "1"):
            parts.append(f"vmStatus={item['vmStatus']}")
        status = _int(item.get("taskStatus"))
        if status is not None and status < 0:
            parts.append(f"taskStatus={status}")
        if parts:
            errors.append(" ".join(parts))
    return errors


def tap_positions(points: List[Tuple[int, int]]) -> List[Dict[str, Any]]:
    """把多次点击展开成 simulateTouch 的按下 / 抬起序列。"""
    out: List[Dict[str, Any]] = []
    for i, (x, y) in enumerate(points):
        out.append({"actionType": 0, "x": x, "y": y, "pressure": 0.5, "size": 0.5,
                    "nextPositionWaitTime": PRESS_MS})
        out.append({"actionType": 1, "x": x, "y": y,
                    "nextPositionWaitTime": GAP_MS if i < len(points) - 1 else 0})
    return out


def raise_points(amount_text: str, rng: Optional[random.Random] = None) -> List[Tuple[int, int]]:
    if not amount_text or any(c not in "0123456789." for c in amount_text):
        raise ValueError(f"加注金额无效: {amount_text!r}")
    return [action_point("raise_entry", rng), *keyboard_points(amount_text, rng), action_point("raise_confirm", rng)]


class VmosExecutor:
    def __init__(self, client: VmosCloudApiClient, poll_interval_s: float = 1.0, max_polls: int = 10,
                 sleep: Callable[[float], None] = time.sleep, rng: Optional[random.Random] = None) -> None:
        self._client = client
        self._poll_interval_s = poll_interval_s
        self._max_polls = max_polls
        self._sleep = sleep
        self._rng = rng

    @property
    def client(self) -> VmosCloudApiClient:
        return self._client

    def execute(self, pad_code: str, plan: ClickPlan) -> ClickResult:
        """不抛异常；失败原因写在 ClickResult.detail。"""
        return self._run(lambda: self._submit(pad_code, plan), plan)

    def tap(self, pad_code: str, names: List[str]) -> ClickResult:
        """依次点击 ACTION_RECTS 里的按钮。一个按钮用 simulateClick，多个用 simulateTouch。不抛异常。"""
        def submit() -> Dict[str, Any]:
            points = [action_point(n, self._rng) for n in names]
            if len(points) == 1:
                x, y = points[0]
                return self._client.simulate_click([pad_code], x, y, SCREEN_WIDTH, SCREEN_HEIGHT)
            return self._client.simulate_touch([pad_code], positions=tap_positions(points),
                                               width=SCREEN_WIDTH, height=SCREEN_HEIGHT, point_count=1)
        return self._run(submit, names)

    def _run(self, submit: Callable[[], Dict[str, Any]], what: Any) -> ClickResult:
        try:
            response = submit()
        except Exception as e:  # 网络错误等
            logger.exception("[Executor] 提交点击失败 %s", what)
            return ClickResult(False, f"提交失败: {e}")
        errors = submit_errors(response)
        if errors:
            return ClickResult(False, "提交失败: " + "; ".join(errors))
        task_ids = tuple(t for t in (_int(i.get("taskId")) for i in _items(response)) if t and t > 0)
        if not task_ids:
            return ClickResult(True, "已提交（响应里没有 taskId，不查询任务状态）")
        return self._wait(task_ids)

    def _submit(self, pad_code: str, plan: ClickPlan) -> Dict[str, Any]:
        if plan.kind in (RAISE, ALL_IN):
            return self._client.simulate_touch([pad_code], positions=tap_positions(raise_points(plan.amount_text, self._rng)),
                                               width=SCREEN_WIDTH, height=SCREEN_HEIGHT, point_count=1)
        x, y = action_point(plan.kind, self._rng)
        return self._client.simulate_click([pad_code], x, y, SCREEN_WIDTH, SCREEN_HEIGHT)

    def _wait(self, task_ids: Tuple[int, ...]) -> ClickResult:
        statuses: Tuple[Optional[int], ...] = ()
        for _ in range(self._max_polls):
            self._sleep(self._poll_interval_s)
            try:
                response = self._client.query_task_detail(list(task_ids))
            except Exception as e:
                logger.warning("[Executor] 查询任务状态出错: %s", e)
                continue
            if not isinstance(response, dict) or str(response.get("code")) != "200":
                continue
            statuses = tuple(_int(i.get("taskStatus")) for i in _items(response))
            if any(s in TASK_FAILED for s in statuses):
                return ClickResult(False, f"任务失败 {statuses}", task_ids, statuses)
            if statuses and all(s == TASK_DONE for s in statuses):
                return ClickResult(True, "已执行", task_ids, statuses)
            if statuses and not all(s in TASK_WAITING or s == TASK_DONE for s in statuses):
                return ClickResult(False, f"任务状态未知 {statuses}", task_ids, statuses)
        return ClickResult(False, f"{self._max_polls} 次查询后任务还没完成 {statuses}", task_ids, statuses)
