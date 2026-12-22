"""云手机点击：请求内容和任务状态。"""

import random

from executor.buttons import ACTION_RECTS, KEYBOARD_RECTS
from executor.plan import ALL_IN, CHECK_CALL, FOLD, RAISE, ClickPlan
from executor.vmos_executor import VmosExecutor, submit_errors

PAD = "1700000000000_abc123"


class FakeClient:
    def __init__(self, submit=None, statuses=((3,),)):
        self.submit = submit or {"code": 200, "data": [{"padCode": PAD, "taskId": 11, "vmStatus": 1}]}
        self.statuses = list(statuses)
        self.calls = []

    def simulate_click(self, pads, x, y, width, height):
        self.calls.append(("click", pads, x, y, width, height))
        return self.submit

    def simulate_touch(self, pads, positions, width, height, point_count):
        self.calls.append(("touch", pads, positions, width, height))
        return self.submit

    def query_task_detail(self, ids):
        self.calls.append(("detail", ids))
        s = self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]
        return {"code": 200, "data": [{"taskId": i, "taskStatus": st} for i, st in zip(ids, s)]}


def make(client, **kw):
    return VmosExecutor(client, sleep=lambda s: None, rng=random.Random(1), **kw)


def inside(rect, x, y):
    rx, ry, w, h = rect
    return rx <= x < rx + w and ry <= y < ry + h


def test_single_button_click_inside_rect():
    for kind in (FOLD, CHECK_CALL):
        client = FakeClient()
        r = make(client).execute(PAD, ClickPlan(kind))
        assert r.ok and r.task_ids == (11,)
        _, pads, x, y, w, h = client.calls[0]
        assert pads == [PAD] and (w, h) == (720, 1280) and inside(ACTION_RECTS[kind], x, y)


def test_raise_taps_entry_digits_confirm():
    client = FakeClient()
    assert make(client).execute(PAD, ClickPlan(RAISE, "12")).ok
    positions = client.calls[0][2]
    downs = [(p["x"], p["y"]) for p in positions if p["actionType"] == 0]
    rects = [ACTION_RECTS["raise_entry"], KEYBOARD_RECTS["1"], KEYBOARD_RECTS["2"], ACTION_RECTS["raise_confirm"]]
    assert len(downs) == 4 and all(inside(r, *p) for r, p in zip(rects, downs))
    assert len(positions) == 8 and positions[-1]["nextPositionWaitTime"] == 0


def test_allin_uses_keyboard():
    client = FakeClient()
    assert make(client).execute(PAD, ClickPlan(ALL_IN, "60")).ok
    downs = [(p["x"], p["y"]) for p in client.calls[0][2] if p["actionType"] == 0]
    rects = [ACTION_RECTS["raise_entry"], KEYBOARD_RECTS["6"], KEYBOARD_RECTS["0"], ACTION_RECTS["raise_confirm"]]
    assert client.calls[0][0] == "touch" and all(inside(r, *p) for r, p in zip(rects, downs))


def test_waits_until_task_done():
    client = FakeClient(statuses=[(1,), (2,), (3,)])
    r = make(client).execute(PAD, ClickPlan(FOLD))
    assert r.ok and len([c for c in client.calls if c[0] == "detail"]) == 3


def test_task_failed_or_never_done():
    assert not make(FakeClient(statuses=[(-1,)])).execute(PAD, ClickPlan(FOLD)).ok
    r = make(FakeClient(statuses=[(1,)]), max_polls=3).execute(PAD, ClickPlan(FOLD))
    assert not r.ok and "3 次" in r.detail


def test_submit_error_is_not_polled():
    client = FakeClient(submit={"code": 1218, "msg": "请勿频繁操作"})
    r = make(client).execute(PAD, ClickPlan(FOLD))
    assert not r.ok and "1218" in r.detail
    assert [c[0] for c in client.calls] == ["click"]


def test_submit_errors_per_pad():
    assert submit_errors({"code": 200, "data": [{"taskId": 1, "vmStatus": 1}]}) == []
    assert submit_errors({"code": 200, "data": [{"errMsg": "离线", "vmStatus": 0}]})


def test_invalid_raise_amount_is_reported():
    r = make(FakeClient()).execute(PAD, ClickPlan(RAISE, ""))
    assert not r.ok and "加注金额无效" in r.detail


def test_tap_one_button_uses_click():
    client = FakeClient()
    r = make(client).tap(PAD, ["i_back"])
    assert r.ok and r.task_ids == (11,)
    kind, pads, x, y, w, h = client.calls[0]
    assert kind == "click" and pads == [PAD] and inside(ACTION_RECTS["i_back"], x, y)


def test_tap_two_buttons_uses_touch_in_order():
    client = FakeClient()
    assert make(client).tap(PAD, ["boxing_entry", "boxing_confirm"]).ok
    kind, _, positions, _, _ = client.calls[0]
    downs = [(p["x"], p["y"]) for p in positions if p["actionType"] == 0]
    assert kind == "touch" and len(downs) == 2
    assert inside(ACTION_RECTS["boxing_entry"], *downs[0]) and inside(ACTION_RECTS["boxing_confirm"], *downs[1])


def test_tap_submit_error_is_reported():
    def boom(*a, **k):
        raise RuntimeError("网络断开")
    client = FakeClient()
    client.simulate_click = boom
    r = make(client).tap(PAD, ["deal_card"])
    assert not r.ok and "网络断开" in r.detail
