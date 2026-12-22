"""盲抓换桌状态机。"""

import asyncio

from PIL import Image

from capture.table_switch import TableSwitchTask, is_blue

PAD = "1700000000000_abc123"
GREY = Image.new("RGB", (720, 1280), (60, 60, 60))
BLUE = Image.new("RGB", (720, 1280), (20, 60, 220))


class FakeClient:
    def __init__(self):
        self.calls = []

    def simulate_click(self, pads, x, y, w, h, retry):
        self.calls.append(("click", x, y))

    def simulate_swipe(self, pads, direction):
        self.calls.append(("swipe", direction))


class World:
    """画面和时间都由测试控制。"""

    def __init__(self):
        self.now = 1000.0
        self.deal = False
        self.menu = False
        self.client = FakeClient()

    async def nosleep(self, s):
        pass

    def task(self):
        return TableSwitchTask("t1", PAD, self.client, deal_shown=lambda img: self.deal,
                               menu_shown=lambda img: self.menu, clock=lambda: self.now, sleep=self.nosleep)


def step(task, world, img=GREY, dt=2.0):
    world.now += dt
    return asyncio.run(task.process_frame(img))


def test_is_blue():
    assert is_blue(BLUE) and not is_blue(GREY)


def test_full_switch_flow():
    w = World()
    t = w.task()
    assert step(t, w) and w.client.calls == [("click", 260, 61)]  # 离桌
    assert step(t, w) is False and t.state == "WAIT_FOR_END_OF_HAND"  # 这手没打完，照常打牌
    w.deal = True
    assert step(t, w) and t.state == "OPEN_TOOLBAR"
    w.deal = False
    assert step(t, w) and w.client.calls[-1] == ("click", 630, 71)
    w.menu = True
    assert step(t, w) and t.state == "CLICK_SWITCH_TABLE"
    assert step(t, w) and w.client.calls[-1] == ("click", 356, 1206) and t.state == "VERIFY_SWITCH_BLUE"
    assert step(t, w, BLUE) and t.state == "SWIPE_DOWN"
    assert step(t, w) and w.client.calls[-3:] == [("swipe", "TOP_TO_BOTTOM")] * 3
    w.deal = True
    assert step(t, w, dt=3.5) and t.state == "WAIT_NEW_TABLE_DEAL"  # 第一次看到发牌按钮
    assert step(t, w, dt=0.6) and t.state == "FINISHED" and w.client.calls[-1] == ("click", 501, 1211)
    assert t.finish_time == w.now
    assert step(t, w) is False


def test_menu_not_opened_retries_toolbar():
    w = World()
    t = w.task()
    t.state, t.wait_start_time = "WAIT_FOR_SWITCH_MENU", w.now
    w.deal = True
    assert step(t, w, dt=6) and t.state == "OPEN_TOOLBAR"


def test_no_menu_text_after_15s_clicks_anyway():
    w = World()
    t = w.task()
    t.state, t.wait_start_time = "WAIT_FOR_SWITCH_MENU", w.now
    assert step(t, w, dt=16) and t.state == "CLICK_SWITCH_TABLE"


def test_already_blue_skips_click():
    w = World()
    t = w.task()
    t.state = "CLICK_SWITCH_TABLE"
    assert step(t, w, BLUE) and t.state == "SWIPE_DOWN" and w.client.calls == []


def test_new_table_without_deal_button_fails_after_30s():
    w = World()
    t = w.task()
    t.state, t.wait_start_time = "WAIT_NEW_TABLE_DEAL", w.now
    assert step(t, w, dt=31) and t.state == "FAILED" and t.finish_time == w.now


def test_hand_never_ends_forces_switch_after_180s():
    w = World()
    t = w.task()
    step(t, w)
    assert step(t, w, dt=181) and t.state == "OPEN_TOOLBAR"


def test_client_error_fails_task():
    w = World()
    t = w.task()

    def boom(*a):
        raise RuntimeError("网络断开")
    w.client.simulate_click = boom
    assert step(t, w) is False and t.state == "FAILED"
