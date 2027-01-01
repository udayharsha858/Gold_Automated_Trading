"""The payout plan (no day above the best day so far, stop at the goal) and closing every trade on its own day."""
import numpy as np
import pandas as pd
import pytest

from goldbot import one_trade
from goldbot.levels_filter import lines
from goldbot.luxlayout import features
from test_confluence import BARS, M
from test_mt5 import SCALP, build, pytestmark  # noqa: F401
from test_mt5_one_trade import NAMES, OPEN, same
from test_mt5_scalp import minutes_file, run  # noqa: F401

FULL = {**OPEN, "InpAgainst": "AGAINST_FULL", "InpUseDi": "false"}
NOW = 1e7


@pytest.mark.parametrize("bot", (1, 2))
@pytest.mark.parametrize("below", (0, 20_000))
def test_payout_plan(minutes_file, tmp_path, bot, below):
    start = NOW + 20_000
    more = {"InpStartBalance": str(start), "InpConsistencyWay": "CONSISTENCY_BEST_DAY", "InpConsistency": "60", "InpPayoutLeast": "150", "InpCapBelow": str(below), "InpPayoutDays": "3"}
    exe = build(tmp_path, SCALP[bot], **({**FULL, "InpSameDay": "true"} if bot == 2 else OPEN), **more)
    code, x, log = run(exe, minutes_file, 1, 0, names=NAMES, NOTES="1", SHOW="1", WHY="1", **({"M15": "1"} if bot == 2 else {}))
    reached = "PAYOUT GOAL REACHED" in log
    assert code == 0 and (reached or bot == 2)                                        # the SL1 bot loses on these made-up prices
    balance, days, entered, limited = NOW, {}, set(), 0
    room = 0.0006 * NOW                                                              # the day counts as done half a tenth of a percent early
    for row in x.itertuples():
        day = (row.time - 3600) // 86400
        best, today = max(days.values(), default=0.0), days.get(day, 0.0)
        if row.exit == 0:
            assert not (len(entered) >= 3 and balance >= start + max(150, best / 0.6))      # nothing is opened once the goal is reached
            if balance >= start and best > 0:
                assert today < best
            entered.add(day)
            opened = balance
        else:
            balance += row.pnl
            days[day] = today + row.pnl
            if opened >= start and best > 0:
                assert days[day] <= best + room
                limited += abs(days[day] - best) < 50
            elif below:
                assert days[day] <= below + room
    best = max(days.values())
    assert not reached or len(entered) >= 3 and balance >= start + max(150, best / 0.6) and best <= 0.6 * (balance - start)


def test_a_payout_starts_the_count_again(minutes_file, tmp_path):
    exe = build(tmp_path, SCALP[1], **OPEN, InpConsistencyWay="CONSISTENCY_BEST_DAY", InpConsistency="60", InpPayoutDays="3")
    plain = run(exe, minutes_file, names=NAMES, NOTES="1")[1]
    paid = run(exe, minutes_file, names=NAMES, NOTES="1", PAYOUT="1")[1]             # the simulator takes the profit out a week after the last trade
    assert len(paid) > len(plain)


def test_settings_that_cannot_work(minutes_file, tmp_path):
    exe = build(tmp_path, SCALP[2], InpConsistencyWay="CONSISTENCY_BEST_DAY")
    assert run(exe, minutes_file, M15="1")[0] == 2


def test_sl1_closes_on_the_same_day(minutes_file, tmp_path):
    exe = build(tmp_path, SCALP[2], **{k: v for k, v in FULL.items() if k != "InpUseDi"}, InpSameDay="true")
    deals = run(exe, minutes_file, names=NAMES, NOTES="1", M15="1")[1]
    minute = deals.time % 86400 // 60
    ins, outs = deals[deals.exit == 0].reset_index(), deals[deals.exit == 1].reset_index()
    n = len(outs)
    assert not ((minute[deals.exit == 0] >= 1410) | (minute[deals.exit == 0] < 60)).any()
    late = (outs.time - 3600) // 86400 != (ins.time[:n] - 3600) // 86400
    closed = [not ((M["t"] % 86400 >= 84600) & (M["t"] > a) & (M["t"] < a + 86400)).any() for a in ins.time[:n][late]]
    assert all(closed) and late.sum() < 10                                           # only when there were no prices at the end of that day
    minute = M["t"] % 86400 // 60
    shut = (minute >= 1410) | (minute < 60)
    d15 = lines(features(BARS, 900), level=25)
    alone = features(BARS, 300).assign(dip=0)                                        # no Trend trades beside it
    py = one_trade.together(M, alone, d15, rule=False, pause=shut, remove=True, flat=shut)[1]
    assert same(py, deals, "sl1:")[0] > 0.9 and (py.why == "closed early").sum() > 3


@pytest.mark.parametrize("bot", (1, 2))
def test_risk_above_the_starting_balance(minutes_file, tmp_path, bot):
    """Twice the risk from the starting balance on, and an emergency stop that never risks more than InpWideMost."""
    exe = build(tmp_path, SCALP[bot], **(FULL if bot == 2 else OPEN), InpStartBalance=str(NOW), InpRiskPercent="0.25", InpRiskAbove="0.5", InpFirstStop="STOP_WIDE", InpWideStop="2.5",
                InpWideMost="0.9", InpHoldSeconds="65", InpExtraCost="0")
    x = run(exe, minutes_file, 1, 0, names=[*NAMES, "sl"], NOTES="1", STOPS="1", **({"M15": "1"} if bot == 2 else {}))[1]
    balance, risks = NOW, {True: [], False: []}
    for row in x.itertuples():
        if row.exit == 1:
            balance += row.pnl
        elif row.sl > 0:
            risks[balance >= NOW].append(abs(row.price - row.sl) * row.lots * 100 / (NOW if balance >= NOW else balance) * 100)
    high, low = np.median(risks[True]), np.median(risks[False])
    assert max(risks[True] + risks[False]) < 0.95 and abs(max(risks[True]) - 0.9) < 0.01 and min(high, 0.9) > 0.8 and 0.5 < low < 0.63
