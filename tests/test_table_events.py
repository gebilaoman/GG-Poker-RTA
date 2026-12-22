"""牌桌弹窗和按钮：区域事件触发的点击。"""

import asyncio
from types import SimpleNamespace

from capture.table_events import handle_region_events


def run(details, closing=False, negotiation=(False, False), switches=None):
    state = SimpleNamespace(trace_id="t1", is_closing_mode=closing, is_capturing=True)
    taps, sleeps = [], []
    switches = [] if switches is None else switches

    async def start_table_switch():
        switches.append(1)

    async def tap(names, label):
        taps.append(tuple(names))
        return True

    async def sleep(s):
        sleeps.append(s)

    handled = asyncio.run(handle_region_events(details, state, tap, lambda: negotiation, start_table_switch, sleep))
    return handled, taps, sleeps, state


def test_no_events_means_normal_frame():
    assert run({})[:3] == (False, [], [])
    handled, taps, _, _ = run({"pot": object(), "cards": object()})
    assert not handled and taps == []


def test_i_back_clicks_back_or_leaves_in_closing_mode():
    handled, taps, _, state = run({"i_back": object()})
    assert handled and taps == [("i_back",)] and state.is_capturing
    handled, taps, _, state = run({"i_back": object()}, closing=True)
    assert handled and taps == [("i_back_leave",)] and not state.is_capturing


def test_deal_card_waits_then_clicks_but_not_in_closing_mode():
    handled, taps, sleeps, _ = run({"deal_card": object()})
    assert handled and taps == [("deal_card",)] and sleeps == [2.1]
    handled, taps, sleeps, _ = run({"deal_card": object()}, closing=True)
    assert handled and taps == [] and sleeps == []


def test_negotiation_picks_button():
    assert run({"negociation": 1}, negotiation=(True, True))[1] == [("hero_agree_negotiation",)]
    assert run({"negociation": 1}, negotiation=(False, True))[1] == [("hero_negotiation_choice_two_hands",)]
    assert run({"negociation": 1}, negotiation=(False, False))[1] == [("hero_agree_negotiation",)]


def test_other_popups():
    assert run({"insurance": 1})[1] == [("insurance_reject",)]
    assert run({"gg_care": 1})[1] == [("gg_care_close",)]
    assert run({"emoji": 1})[1] == [("boxing_entry", "boxing_confirm")]


def test_several_events_in_one_frame_all_handled():
    handled, taps, _, _ = run({"emoji": 1, "pot": 1, "i_back": 1})
    assert handled and taps == [("boxing_entry", "boxing_confirm"), ("i_back",)]


def test_straddle_starts_table_switch():
    switches = []
    handled, taps, _, _ = run({"straddle": 1}, switches=switches)
    assert handled and taps == [] and switches == [1]


def test_straddle_not_handled_when_switch_disabled():
    state = SimpleNamespace(trace_id="t1", is_closing_mode=False, is_capturing=True)

    async def tap(names, label):
        return True

    assert asyncio.run(handle_region_events({"straddle": 1}, state, tap, lambda: (False, False), None)) is False
